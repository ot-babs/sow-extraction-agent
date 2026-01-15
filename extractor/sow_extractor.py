"""
SOW Extractor.

This module orchestrates the Source of Wealth extraction process,
coordinating document parsing, LLM extraction, field extraction,
and chain resolution.

Features:
- Main extraction pipeline
- Batch processing support
- Integration with all extraction components
- Result aggregation and validation
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional, Union

from models import (
    ExtractionOutput,
    Metadata,
    SourceOfWealth,
    Summary,
    MissingField,
    AccountHolder,
    Complexity,
)
from models.confidence import ExtractionConfidence, SourceConfidence
from services import get_llm_client
from config import get_extraction_prompt, SYSTEM_PROMPT, get_settings
from extractor.document_parser import DocumentParser
from extractor.field_extractor import FieldExtractor
from extractor.chain_resolver import ChainResolver

logger = logging.getLogger(__name__)


class SOWExtractor:
    """
    Main orchestrator for Source of Wealth extraction.
    
    Coordinates the extraction pipeline:
    1. Parse document
    2. Extract SOW via LLM
    3. Validate and enhance with field extraction
    4. Resolve source chains (inheritance, gifts)
    5. Calculate confidence scores
    
    Example:
        ```python
        extractor = SOWExtractor()
        result = extractor.extract("path/to/narrative.docx")
        ```
    """
    
    def __init__(
        self,
        use_cache: bool = True,
        resolve_chains: bool = True,
        calculate_confidence: bool = True,
    ):
        """
        Initialize the SOW extractor.
        
        Args:
            use_cache: Whether to use LLM response caching
            resolve_chains: Whether to resolve source chains
            calculate_confidence: Whether to calculate per-field confidence
        """
        self.use_cache = use_cache
        self.resolve_chains = resolve_chains
        self.calculate_confidence = calculate_confidence
        
        self.document_parser = DocumentParser()
        self.field_extractor = FieldExtractor() if calculate_confidence else None
        self.chain_resolver = ChainResolver() if resolve_chains else None
        self.llm_client = get_llm_client(use_cache=use_cache)
        
        logger.info(
            f"SOWExtractor initialized: cache={use_cache}, "
            f"chains={resolve_chains}, confidence={calculate_confidence}"
        )
    
    def extract(
        self,
        file_path: Union[str, Path],
        case_id: Optional[str] = None,
    ) -> ExtractionOutput:
        """
        Extract SOW information from a document.
        
        Args:
            file_path: Path to the .docx file
            case_id: Optional case identifier
            
        Returns:
            ExtractionOutput with all extracted information
        """
        path = Path(file_path)
        case_id = case_id or path.stem
        
        logger.info(f"Starting extraction for case: {case_id}")
        
        # Step 1: Parse document
        narrative = self.document_parser.parse(path)
        logger.debug(f"Parsed document: {len(narrative)} chars")
        
        # Step 2: Extract via LLM
        extraction = self._extract_via_llm(narrative, case_id)
        
        # Step 3: Resolve source chains if enabled
        if self.resolve_chains and self.chain_resolver:
            extraction = self._resolve_chains(extraction, narrative)
        
        # Step 4: Calculate confidence if enabled
        if self.calculate_confidence and self.field_extractor:
            extraction = self._add_confidence(extraction, narrative)
        
        # Step 5: Recalculate summary
        extraction.calculate_summary()
        
        logger.info(
            f"Extraction complete: {extraction.summary.total_sources_identified} sources, "
            f"completeness={extraction.summary.overall_completeness_score}"
        )
        
        return extraction
    
    def extract_from_text(
        self,
        narrative: str,
        case_id: str = "unknown",
    ) -> ExtractionOutput:
        """
        Extract SOW from raw text (for testing or uploaded content).
        
        Args:
            narrative: The narrative text
            case_id: Case identifier
            
        Returns:
            ExtractionOutput with extracted information
        """
        logger.info(f"Starting text extraction for case: {case_id}")
        
        # Extract via LLM
        extraction = self._extract_via_llm(narrative, case_id)
        
        # Resolve chains if enabled
        if self.resolve_chains and self.chain_resolver:
            extraction = self._resolve_chains(extraction, narrative)
        
        # Calculate confidence if enabled
        if self.calculate_confidence and self.field_extractor:
            extraction = self._add_confidence(extraction, narrative)
        
        extraction.calculate_summary()
        
        return extraction
    
    def extract_batch(
        self,
        file_paths: list[Union[str, Path]],
        case_ids: Optional[list[str]] = None,
    ) -> list[ExtractionOutput]:
        """
        Extract SOW from multiple documents.
        
        Args:
            file_paths: List of paths to .docx files
            case_ids: Optional list of case identifiers
            
        Returns:
            List of ExtractionOutput results
        """
        results = []
        
        for i, path in enumerate(file_paths):
            case_id = case_ids[i] if case_ids and i < len(case_ids) else None
            
            try:
                result = self.extract(path, case_id)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to extract {path}: {e}")
                # Create error result
                results.append(self._create_error_result(path, str(e)))
        
        return results
    
    def _extract_via_llm(
        self,
        narrative: str,
        case_id: str,
    ) -> ExtractionOutput:
        """
        Perform the main LLM extraction.
        
        Args:
            narrative: The narrative text
            case_id: Case identifier
            
        Returns:
            ExtractionOutput from LLM response
        """
        prompt = get_extraction_prompt(narrative, case_id)
        
        try:
            response = self.llm_client.chat_json(prompt, SYSTEM_PROMPT)
            return self._parse_llm_response(response, case_id)
        except Exception as e:
            logger.error(f"LLM extraction failed: {e}")
            raise
    
    def _parse_llm_response(
        self,
        response: dict[str, Any],
        case_id: str,
    ) -> ExtractionOutput:
        """
        Parse the LLM JSON response into ExtractionOutput.
        
        Args:
            response: JSON response from LLM
            case_id: Case identifier
            
        Returns:
            Validated ExtractionOutput
        """
        try:
            # Parse metadata
            metadata_data = response.get("metadata", {})
            
            # Handle account_holder
            account_holder_data = metadata_data.get("account_holder", {})
            if isinstance(account_holder_data, str):
                account_holder = AccountHolder(name=account_holder_data)
            else:
                account_holder = AccountHolder(
                    name=account_holder_data.get("name", "Unknown"),
                    type=account_holder_data.get("type", "individual"),
                )
            
            metadata = Metadata(
                case_id=metadata_data.get("case_id", case_id),
                case_name=metadata_data.get("case_name"),
                complexity=metadata_data.get("complexity"),
                account_holder=account_holder,
                total_stated_net_worth=metadata_data.get("total_stated_net_worth"),
                currency=metadata_data.get("currency", "GBP"),
            )
            
            # Parse sources of wealth
            sources = []
            for sow_data in response.get("sources_of_wealth", []):
                # Parse missing fields
                missing_fields = []
                for mf in sow_data.get("missing_fields", []):
                    if isinstance(mf, dict):
                        missing_fields.append(MissingField(
                            field_name=mf.get("field_name", ""),
                            reason=mf.get("reason", ""),
                            partially_answered=mf.get("partially_answered"),
                        ))
                
                source = SourceOfWealth(
                    source_type=sow_data.get("source_type", ""),
                    source_id=sow_data.get("source_id", ""),
                    description=sow_data.get("description", ""),
                    attributed_to=sow_data.get("attributed_to"),
                    extracted_fields=sow_data.get("extracted_fields", {}),
                    missing_fields=missing_fields,
                    completeness_score=sow_data.get("completeness_score", 0.0),
                    notes=sow_data.get("notes"),
                    source_chain_analysis=sow_data.get("source_chain_analysis"),
                    donor_wealth_chain=sow_data.get("donor_wealth_chain"),
                    compliance_flags=sow_data.get("compliance_flags"),
                    compliance_risk_flags=sow_data.get("compliance_risk_flags"),
                )
                sources.append(source)
            
            # Parse summary
            summary_data = response.get("summary", {})
            summary = Summary(
                total_sources_identified=summary_data.get("total_sources_identified", len(sources)),
                fully_complete_sources=summary_data.get("fully_complete_sources", 0),
                sources_with_missing_fields=summary_data.get("sources_with_missing_fields", 0),
                overall_completeness_score=summary_data.get("overall_completeness_score", 0.0),
                notes=summary_data.get("notes"),
            )
            
            return ExtractionOutput(
                metadata=metadata,
                sources_of_wealth=sources,
                summary=summary,
                recommended_follow_up_questions=response.get("recommended_follow_up_questions"),
            )
            
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}")
            raise ValueError(f"Invalid LLM response format: {e}")
    
    def _resolve_chains(
        self,
        extraction: ExtractionOutput,
        narrative: str,
    ) -> ExtractionOutput:
        """
        Resolve source chains for inheritance and gift sources.
        
        Args:
            extraction: Initial extraction output
            narrative: Original narrative text
            
        Returns:
            Enhanced extraction with chain analysis
        """
        for source in extraction.sources_of_wealth:
            if source.source_type in ("inheritance", "gift"):
                chain_data = self.chain_resolver.resolve(
                    source=source,
                    narrative=narrative,
                )
                
                if chain_data:
                    source.source_chain_analysis = chain_data.get("chain_analysis")
                    source.donor_wealth_chain = chain_data.get("chain")
                    
                    # Add compliance flags if any
                    if chain_data.get("compliance_flags"):
                        existing_flags = source.compliance_flags or []
                        source.compliance_flags = existing_flags + chain_data["compliance_flags"]
        
        return extraction
    
    def _add_confidence(
        self,
        extraction: ExtractionOutput,
        narrative: str,
    ) -> ExtractionOutput:
        """
        Add per-field confidence scores to extraction.
        
        Args:
            extraction: Extraction output
            narrative: Original narrative text
            
        Returns:
            Extraction with confidence scores added to extracted_fields
        """
        for source in extraction.sources_of_wealth:
            confidence_data = self.field_extractor.extract_with_confidence(
                source_type=source.source_type,
                extracted_fields=source.extracted_fields,
                narrative=narrative,
                source_id=source.source_id,
            )
            
            # Add field_confidences to extracted_fields
            if confidence_data and "field_confidences" in confidence_data:
                source.extracted_fields["_field_confidences"] = confidence_data["field_confidences"]
        
        return extraction
    
    def _create_error_result(
        self,
        file_path: Union[str, Path],
        error_message: str,
    ) -> ExtractionOutput:
        """Create an error result for failed extractions."""
        return ExtractionOutput(
            metadata=Metadata(
                case_id=Path(file_path).stem,
                account_holder=AccountHolder(name="Error"),
                currency="GBP",
            ),
            sources_of_wealth=[],
            summary=Summary(notes=f"Extraction failed: {error_message}"),
            recommended_follow_up_questions=[],
        )


def extract_sow(
    file_path: Union[str, Path],
    case_id: Optional[str] = None,
    use_cache: bool = True,
) -> ExtractionOutput:
    """
    Convenience function to extract SOW from a document.
    
    Args:
        file_path: Path to the .docx file
        case_id: Optional case identifier
        use_cache: Whether to use LLM caching
        
    Returns:
        ExtractionOutput with extracted information
    """
    extractor = SOWExtractor(use_cache=use_cache)
    return extractor.extract(file_path, case_id)
