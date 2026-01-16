"""
Extraction Orchestrator.

The main coordinator that:
1. Analyzes narrative to identify sources
2. Spawns parallel agents for each source type
3. Aggregates results
4. Handles follow-up and re-extraction decisions
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import get_settings
from models import AgenticExtractionOutput, SourceOfWealth, MissingField, ConfidenceLevel
from agents.state import ExtractionState, AgentState
from agents.sow_agents import AGENT_REGISTRY, get_agent_for_type
from agents.base_agent import ExtractionResult

logger = logging.getLogger(__name__)


class ExtractionOrchestrator:
    """
    Main orchestrator for parallel SOW extraction.
    
    Workflow:
    1. Analyze narrative → Identify potential sources
    2. Spawn parallel agents → One per identified source
    3. Collect results → Aggregate into final output
    4. Decision making → Re-extract or generate follow-ups as needed
    
    Example:
        orchestrator = ExtractionOrchestrator()
        result = orchestrator.extract("John works at ACME Corp earning $150k...")
    """
    
    def __init__(
        self,
        max_workers: int = 5,
        confidence_threshold: float = 0.7,
        completeness_threshold: float = 0.8,
    ):
        """
        Initialize the orchestrator.
        
        Args:
            max_workers: Maximum parallel agent executions
            confidence_threshold: Minimum confidence before re-extraction
            completeness_threshold: Minimum completeness before follow-up
        """
        settings = get_settings()
        
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0.1,
            api_key=settings.openai_api_key,
        )
        
        self.max_workers = max_workers
        self.confidence_threshold = confidence_threshold
        self.completeness_threshold = completeness_threshold
        
        logger.info(
            f"Initialized ExtractionOrchestrator "
            f"(max_workers={max_workers}, confidence_threshold={confidence_threshold})"
        )
    
    def extract(
        self,
        narrative: str,
        case_id: Optional[str] = None,
    ) -> AgenticExtractionOutput:
        """
        Main extraction entry point.
        
        Args:
            narrative: The narrative text to extract from
            case_id: Optional case identifier
            
        Returns:
            Complete AgenticExtractionOutput with all identified sources
        """
        start_time = datetime.now()
        case_id = case_id or f"CASE_{start_time.strftime('%Y%m%d_%H%M%S')}"
        
        logger.info(f"Starting extraction for case {case_id}")
        
        # Step 1: Identify sources in the narrative
        identified_sources = self._identify_sources(narrative)
        logger.info(f"Identified {len(identified_sources)} potential sources")
        
        if not identified_sources:
            return AgenticExtractionOutput(
                case_id=case_id,
                sources=[],
                overall_confidence=ConfidenceLevel.LOW.value,
                missing_fields=[MissingField(
                    field_name="sources",
                    source_id="NARRATIVE",
                    reason="No sources of wealth identified in narrative",
                )],
                extraction_notes=["No sources identified"],
            )
        
        # Step 2: Extract each source in parallel
        extraction_results = self._extract_parallel(narrative, identified_sources)
        
        # Step 3: Convert results to SourceOfWealth objects
        sources = []
        all_missing_fields = []
        all_followup_questions = []
        
        for i, result in enumerate(extraction_results):
            source_id = f"SOW_{i+1:03d}"
            
            # Create SourceOfWealth from ExtractionResult
            source = self._result_to_source(result, source_id)
            sources.append(source)
            
            # Collect missing fields
            for field in result.missing_fields:
                all_missing_fields.append(MissingField(
                    field_name=field.get("field_name", "unknown"),
                    source_id=source_id,
                    reason=field.get("reason", "Not found in narrative"),
                ))
            
            # Collect follow-up questions
            all_followup_questions.extend(result.followup_questions)
        
        # Step 4: Calculate overall confidence
        overall_confidence = self._calculate_overall_confidence(extraction_results)
        
        # Build final output
        output = AgenticExtractionOutput(
            case_id=case_id,
            sources=sources,
            overall_confidence=overall_confidence.value,
            missing_fields=all_missing_fields,
            extraction_notes=[
                f"Extracted {len(sources)} sources in {(datetime.now() - start_time).total_seconds():.2f}s",
                f"Used parallel extraction with {self.max_workers} workers",
            ],
        )
        
        # Add follow-up questions to notes if any
        if all_followup_questions:
            output.extraction_notes.append(
                f"Generated {len(all_followup_questions)} follow-up questions"
            )
        
        logger.info(
            f"Completed extraction: {len(sources)} sources, "
            f"confidence={overall_confidence.value}"
        )
        
        return output
    
    def _identify_sources(self, narrative: str) -> list[dict[str, str]]:
        """
        Analyze narrative to identify potential sources of wealth.
        
        Returns list of dicts with:
        - type: SOW type
        - description: Brief description
        - segment: Relevant narrative segment
        """
        prompt = ChatPromptTemplate.from_template("""You are a compliance analyst identifying sources of wealth.

## NARRATIVE
{narrative}

## TASK
Identify ALL sources of wealth mentioned in this narrative.
For each source, determine its type from the available types.

## AVAILABLE SOURCE TYPES
- employment_income: Salary, wages, bonuses from employment
- business_income: Revenue/profits from business ownership
- business_dividends: Dividend payments from company shares
- sale_of_business: Proceeds from selling a business
- sale_of_asset: Proceeds from selling assets (stocks, art, etc.)
- sale_of_property: Proceeds from real estate sales
- inheritance: Money or assets received from deceased
- gift: Money or assets received as gifts
- divorce_settlement: Assets from divorce proceedings
- lottery_winnings: Lottery or gambling winnings
- insurance_payout: Insurance claim payments

## OUTPUT FORMAT (JSON)
```json
{{
  "sources": [
    {{
      "type": "source_type from list above",
      "description": "brief description of this source",
      "segment": "relevant text from narrative (quoted)"
    }}
  ],
  "analysis_notes": "any observations about the narrative"
}}
```""")
        
        chain = prompt | self.llm
        response = chain.invoke({"narrative": narrative})
        
        import json
        try:
            content = response.content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
            else:
                json_str = content
            data = json.loads(json_str)
            return data.get("sources", [])
        except Exception as e:
            logger.error(f"Failed to identify sources: {e}")
            return []
    
    def _extract_parallel(
        self,
        narrative: str,
        identified_sources: list[dict[str, str]],
    ) -> list[ExtractionResult]:
        """
        Run extraction agents in parallel.
        
        Each identified source gets its own specialized agent.
        """
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all extraction tasks
            future_to_source = {}
            
            for i, source_info in enumerate(identified_sources):
                source_type = source_info.get("type", "")
                source_id = f"SOW_{i+1:03d}"
                
                if source_type not in AGENT_REGISTRY:
                    logger.warning(f"Unknown source type: {source_type}, skipping")
                    continue
                
                # Get the specialized agent
                agent = get_agent_for_type(source_type)
                
                # Submit extraction task
                future = executor.submit(
                    agent.extract,
                    narrative,
                    source_id,
                    {"identified_segment": source_info.get("segment", "")},
                )
                future_to_source[future] = source_info
            
            # Collect results as they complete
            for future in as_completed(future_to_source):
                source_info = future_to_source[future]
                try:
                    result = future.result()
                    results.append(result)
                    logger.info(
                        f"Extracted {source_info.get('type')}: "
                        f"completeness={result.completeness_score:.2f}"
                    )
                except Exception as e:
                    logger.error(f"Extraction failed for {source_info}: {e}")
        
        return results
    
    def _result_to_source(
        self,
        result: ExtractionResult,
        source_id: str,
    ) -> SourceOfWealth:
        """Convert an ExtractionResult to a SourceOfWealth model object."""
        from models.sow_types import SOWType
        from models import MissingField
        
        # Map confidence score to enum
        avg_confidence = sum(result.confidence_scores.values()) / max(len(result.confidence_scores), 1)
        if avg_confidence >= 0.8:
            confidence = ConfidenceLevel.HIGH
        elif avg_confidence >= 0.5:
            confidence = ConfidenceLevel.MEDIUM
        else:
            confidence = ConfidenceLevel.LOW
        
        # Convert missing fields to MissingField objects
        missing_fields = []
        for mf in result.missing_fields:
            if isinstance(mf, dict):
                missing_fields.append(MissingField(
                    field_name=mf.get("field_name", "unknown"),
                    reason=mf.get("reason", "Not specified")
                ))
            else:
                missing_fields.append(mf)
        
        return SourceOfWealth(
            source_id=source_id,
            source_type=result.source_type,
            description=result.description,
            confidence=confidence.value,
            extracted_fields=result.extracted_fields,
            missing_fields=missing_fields,
            origin_chain=result.origin_trace,
            completeness_score=result.completeness_score,
        )
    
    def _calculate_overall_confidence(
        self,
        results: list[ExtractionResult],
    ) -> ConfidenceLevel:
        """Calculate overall extraction confidence."""
        if not results:
            return ConfidenceLevel.LOW
        
        # Average of all completeness scores
        avg_completeness = sum(r.completeness_score for r in results) / len(results)
        
        # Average of all confidence scores
        all_confidences = []
        for r in results:
            all_confidences.extend(r.confidence_scores.values())
        
        avg_confidence = sum(all_confidences) / max(len(all_confidences), 1)
        
        # Combined score
        combined = (avg_completeness + avg_confidence) / 2
        
        if combined >= 0.8:
            return ConfidenceLevel.HIGH
        elif combined >= 0.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
