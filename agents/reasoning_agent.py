"""
Knowledge Base Driven SOW Extraction Agent.

This module implements a reasoning agent that extracts Source of Wealth
information using the knowledge base as its source of truth.

Key Features:
- Uses knowledge base for all field requirements
- Chain-of-thought reasoning with visible thinking steps
- Validates all extractions against KB schema
- Generates follow-up questions for missing fields
"""

import json
import logging
import re
from typing import Any, Callable, Dict, List, Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import get_settings
from models.kb_models import (
    KnowledgeBase,
    ExtractedSource,
    AgentExtractionResult,
    SOWModelFactory,
    get_kb,
)

logger = logging.getLogger(__name__)


class SOWReasoningAgent:
    """
    An agentic SOW extractor that reasons through narratives using
    the knowledge base as its source of truth.
    
    The agent:
    1. Analyzes the narrative to identify all potential SOW types
    2. For each identified source, extracts fields based on KB requirements
    3. Shows its reasoning/thinking process
    4. Validates against KB and identifies missing fields
    5. Generates follow-up questions for incomplete information
    """
    
    def __init__(
        self,
        model: Optional[str] = None,
        temperature: float = 0.1,
    ):
        """
        Initialize the reasoning agent.
        
        Args:
            model: OpenAI model name (defaults to settings)
            temperature: LLM temperature for responses
        """
        settings = get_settings()
        
        self.llm = ChatOpenAI(
            model=model or settings.openai_model,
            temperature=temperature,
            api_key=settings.openai_api_key,
        )
        
        self.kb = get_kb()
        
        logger.info(f"SOWReasoningAgent initialized with model {model or settings.openai_model}")
    
    def extract(
        self,
        narrative: str,
        case_id: str = "UNKNOWN",
        on_step: Optional[Callable[[str], None]] = None
    ) -> AgentExtractionResult:
        """
        Extract all sources of wealth from a narrative.
        
        Args:
            narrative: The client's SOW narrative text
            case_id: Identifier for this case
            on_step: Optional callback function called with each reasoning step
            
        Returns:
            AgentExtractionResult with all extracted sources and reasoning
        """
        logger.info(f"Starting extraction for case {case_id}")
        
        reasoning_steps = []
        
        def add_step(step: str):
            """Add a reasoning step and notify callback."""
            reasoning_steps.append(step)
            if on_step:
                on_step(step)
        
        # Step 1: Extract metadata (account holder, net worth, currency, case_name, complexity)
        add_step("Step 1: Extracting metadata...")
        metadata = self._extract_metadata(narrative)
        account_holder = metadata.get("account_holder", {"name": "Unknown", "type": "individual"})
        total_net_worth = metadata.get("total_stated_net_worth")
        currency = metadata.get("currency", "GBP")
        case_name = metadata.get("case_name")
        complexity = metadata.get("complexity")
        add_step(f"  → Account holder: {account_holder.get('name', 'Unknown')}")
        if total_net_worth:
            add_step(f"  → Stated net worth: {currency} {total_net_worth:,}")
        
        # Step 2: Identify all sources of wealth in the narrative
        add_step("Step 2: Scanning narrative for sources of wealth...")
        identified_sources = self._identify_sources(narrative)
        add_step(f"  → Identified {len(identified_sources)} potential sources")
        
        for src in identified_sources:
            add_step(f"    • {src['type']}: {src.get('description', 'No description')}")
        
        # Step 3: Extract each source using KB requirements
        add_step("Step 3: Extracting fields for each source using Knowledge Base requirements...")
        
        extracted_sources = []
        all_follow_up_questions = []
        
        for i, source_info in enumerate(identified_sources):
            source_id = f"SOW_{i+1:03d}"
            sow_type = source_info.get("type", "")
            
            if sow_type not in self.kb.get_all_sow_types():
                add_step(f"  [Warning] Unknown SOW type '{sow_type}', skipping")
                continue
            
            add_step(f"  Extracting {source_id} ({sow_type})...")
            
            # Extract this source with reasoning
            source_result, source_reasoning = self._extract_source(
                narrative=narrative,
                sow_type=sow_type,
                source_id=source_id,
                context=source_info.get("segment", "")
            )
            
            for r in source_reasoning:
                add_step(f"    {r}")
            
            extracted_sources.append(source_result)
            
            # Generate follow-up questions for missing fields
            if source_result.missing_fields:
                questions = self._generate_follow_up_questions(
                    sow_type=sow_type,
                    missing_fields=source_result.missing_fields
                )
                all_follow_up_questions.extend(questions)
        
        # Step 4: Compile final result
        add_step("Step 4: Compiling extraction results...")
        
        result = AgentExtractionResult(
            case_id=case_id,
            case_name=case_name,
            complexity=complexity,
            account_holder=account_holder,
            total_stated_net_worth=total_net_worth,
            currency=currency,
            sources=extracted_sources,
            follow_up_questions=all_follow_up_questions,
            agent_reasoning_summary=reasoning_steps
        )
        
        # Calculate summary
        summary = result.calculate_summary()
        add_step(
            f"  → Complete: {summary['total_sources']} sources, "
            f"{summary['overall_completeness']:.0%} overall completeness"
        )
        
        logger.info(f"Extraction complete: {summary}")
        
        return result
    
    def _extract_metadata(self, narrative: str) -> Dict[str, Any]:
        """Extract account holder and metadata information from narrative."""
        prompt = ChatPromptTemplate.from_template("""You are a compliance analyst. Extract metadata from this Source of Wealth narrative.

## NARRATIVE
{narrative}

## TASK
Extract the following information:
1. Account holder name and type (individual or joint)
2. Total stated net worth or wealth amount
3. Currency (default to GBP if UK-based)
4. A brief descriptive case name summarizing the key sources
5. Complexity level based on the sources

## HOW TO DETERMINE NET WORTH
Look for ANY of these indicators (in priority order):
1. Explicit statements like "my total wealth is £X" or "accumulated wealth of £X"
2. Deposit amounts mentioned (e.g., "deposit of £1,450,000 into my account")
3. Net proceeds from a major transaction (e.g., "received net proceeds of £1,450,000")
4. Sum of major asset values if clearly stated

The goal is to capture the TOTAL VALUE being declared or deposited.

## COMPLEXITY LEVELS
- "simple": 1-2 straightforward sources (e.g., just employment, or employment + property sale)
- "medium": 2-3 sources with some complexity (e.g., inheritance with partial info, business + dividends)
- "complex": 4+ sources or nested chains (e.g., inherited business generating dividends)
- "edge": Unusual scenarios, vague narratives, or complex chains (e.g., divorce → property → sale)

## OUTPUT (JSON only)
```json
{{
  "account_holder": {{
    "name": "Full name of the account holder(s)",
    "type": "individual or joint"
  }},
  "total_stated_net_worth": null or number (e.g., 1800000 for £1.8M),
  "currency": "GBP or other currency code",
  "case_name": "Brief descriptive name (e.g., 'Employment + Property Sale', 'HNW Multiple Sources')",
  "complexity": "simple, medium, complex, or edge"
}}
```

IMPORTANT:
- For net worth, extract as a NUMBER without currency symbols (e.g., 1450000 not "£1,450,000")
- If stated as "£1.8 million", convert to 1800000
- If stated as "£1,450,000", convert to 1450000
- If no amount can be determined, use null
- case_name should be short and descriptive (2-5 words)""")
        
        chain = prompt | self.llm
        response = chain.invoke({"narrative": narrative})
        
        try:
            content = response.content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
            else:
                json_str = content
            
            return json.loads(json_str)
        except Exception as e:
            logger.warning(f"Failed to parse metadata: {e}")
        
        return {
            "account_holder": {"name": "Unknown", "type": "individual"},
            "total_stated_net_worth": None,
            "currency": "GBP",
            "case_name": None,
            "complexity": None
        }
    
    def _identify_sources(self, narrative: str) -> List[Dict[str, str]]:
        """Identify all sources of wealth mentioned in the narrative."""
        # Get available types from KB
        available_types = self.kb.get_all_sow_types()
        types_description = "\n".join([
            f"- {t}: {self.kb.get_description(t)}"
            for t in available_types
        ])
        
        prompt = ChatPromptTemplate.from_template("""You are a compliance analyst identifying sources of wealth for KYC/AML purposes.

## NARRATIVE
{narrative}

## AVAILABLE SOW TYPES (from Knowledge Base)
{types_description}

## TASK
Identify ALL sources of wealth mentioned in this narrative. Be thorough but ACCURATE!

CRITICAL RULES:
1. **MULTIPLE INSTANCES**: The same source type can appear multiple times!
   - If someone had 2 jobs (current + previous), that's 2 separate employment_income sources
   - If someone sold 2 properties, that's 2 separate sale_of_property sources
   - Each employer, each property, each business = separate source entry

2. **HISTORICAL SOURCES**: Include both current AND past sources
   - Previous employers (even if no longer working there)
   - Properties that were sold years ago
   - Businesses that were sold or closed

3. **WHAT IS NOT A SEPARATE SOURCE** (IMPORTANT - avoid false positives!):
   - "Savings from employment" is NOT business_income - it's just accumulated employment_income
   - "Invested my salary" is NOT a separate source - the original source is employment
   - "Built wealth through career" is employment_income, not business_income
   - "Prudent investment of savings" is NOT sale_of_asset unless they actually SOLD investments
   - General statements about accumulated wealth are NOT new sources
   
4. **BUSINESS INCOME requires**: Actual business ownership with income drawn from the business
   - Must have a specific business name
   - Must have ownership stake
   - "Working in financial services" is employment, NOT business income

## OUTPUT (JSON only)
Return EACH distinct source as a separate entry, even if same type:
```json
{{
  "sources": [
    {{
      "type": "sow_type_key from list above",
      "description": "brief description of this specific source",
      "segment": "relevant quote from narrative"
    }}
  ]
}}
```""")
        
        chain = prompt | self.llm
        response = chain.invoke({
            "narrative": narrative,
            "types_description": types_description
        })
        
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
    
    def _extract_source(
        self,
        narrative: str,
        sow_type: str,
        source_id: str,
        context: str = ""
    ) -> tuple[ExtractedSource, List[str]]:
        """
        Extract a single source of wealth using KB requirements.
        
        Returns the extracted source and reasoning steps.
        """
        reasoning = []
        
        # Get field requirements from KB
        field_requirements = self.kb.format_fields_for_prompt(sow_type)
        field_names = self.kb.get_field_names(sow_type)
        
        reasoning.append(f"Loading {len(field_names)} required fields from Knowledge Base")
        
        prompt = ChatPromptTemplate.from_template("""You are a compliance analyst extracting Source of Wealth information.

## FULL NARRATIVE
{narrative}

## SOURCE TYPE: {sow_type}
{field_requirements}

## SPECIFIC SOURCE TO EXTRACT
Focus ONLY on this specific source instance:
"{context}"

## YOUR TASK
Extract information for THIS SPECIFIC SOURCE ONLY. You MUST:
1. Think through each required field step by step
2. Extract ONLY information that is EXPLICITLY stated in the narrative
3. NEVER invent or hallucinate information
4. If a field is not mentioned, set it to null
5. Focus ONLY on the specific source mentioned in the context above
6. Do NOT merge information from different sources (e.g., different employers)

## OUTPUT FORMAT (JSON only)
```json
{{
  "reasoning_chain": [
    "Step 1: Looking for [field]... Found: [what you found or 'not stated']",
    "Step 2: ..."
  ],
  "description": "Brief description of THIS SPECIFIC source (e.g., 'Current employment at XYZ Ltd' or 'Previous employment at ABC Corp')",
  "extracted_fields": {{
    "field_name": "extracted value or null if not found"
  }},
  "confidence_scores": {{
    "field_name": 0.0 to 1.0
  }},
  "origin_chain": [
    {{"level": 1, "source": "description", "origin": "how it was obtained"}}
  ]
}}
```

IMPORTANT: 
- Include ALL required fields: {field_names}
- For each field, either extract the value or set to null
- Extract ONLY for the specific source in the context, not all sources of this type""")
        
        chain = prompt | self.llm
        response = chain.invoke({
            "narrative": narrative,
            "sow_type": sow_type,
            "field_requirements": field_requirements,
            "context": context,
            "field_names": ", ".join(field_names)
        })
        
        # Parse response
        try:
            content = response.content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
            else:
                json_str = content
            
            raw_extraction = json.loads(json_str)
            
            # Add reasoning from LLM
            llm_reasoning = raw_extraction.get("reasoning_chain", [])
            reasoning.extend(llm_reasoning[:5])  # Limit to 5 steps
            
        except Exception as e:
            logger.error(f"Failed to parse extraction: {e}")
            raw_extraction = {}
            reasoning.append(f"[Error] Parse error: {e}")
        
        # Validate against KB
        extracted_source = ExtractedSource.from_kb_extraction(
            sow_type=sow_type,
            source_id=source_id,
            raw_extraction=raw_extraction,
            reasoning=reasoning
        )
        
        # Add validation reasoning
        if extracted_source.missing_fields:
            missing_names = [mf["field_name"] for mf in extracted_source.missing_fields]
            reasoning.append(f"[Warning] Missing {len(missing_names)} fields: {', '.join(missing_names[:3])}...")
        else:
            reasoning.append("✓ All required fields extracted")
        
        reasoning.append(f"Completeness: {extracted_source.completeness_score:.0%}")
        
        return extracted_source, reasoning
    
    def _generate_follow_up_questions(
        self,
        sow_type: str,
        missing_fields: List[Dict[str, str]]
    ) -> List[str]:
        """Generate follow-up questions for missing fields."""
        questions = []
        display_name = self.kb.get_display_name(sow_type)
        
        for mf in missing_fields[:5]:  # Limit to 5 questions per source
            field_name = mf["field_name"]
            description = mf.get("description", "")
            
            # Get examples from KB
            examples = self.kb.get_field_examples(sow_type, field_name)
            
            if examples:
                example_hint = f" (e.g., {examples[0]})"
            else:
                example_hint = ""
            
            question = (
                f"Regarding your {display_name}: "
                f"Could you please provide {field_name.replace('_', ' ')}"
                f"{example_hint}?"
            )
            questions.append(question)
        
        return questions


# Singleton instance
_agent_instance: Optional[SOWReasoningAgent] = None


def get_reasoning_agent() -> SOWReasoningAgent:
    """Get or create the reasoning agent singleton."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = SOWReasoningAgent()
    return _agent_instance


def extract_sow(narrative: str, case_id: str = "UNKNOWN") -> AgentExtractionResult:
    """
    Convenience function to extract SOW from narrative.
    
    Args:
        narrative: The client's narrative text
        case_id: Case identifier
        
    Returns:
        AgentExtractionResult with all extracted sources
    """
    agent = get_reasoning_agent()
    return agent.extract(narrative, case_id)
