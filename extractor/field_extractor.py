"""
Field Extractor.

This module provides targeted field extraction with confidence scoring.
It extracts individual fields from narratives and assesses extraction confidence.

Features:
- Per-field extraction with targeted prompts
- Confidence scoring (HIGH/MEDIUM/LOW/UNCERTAIN)
- Evidence citation from source text
- Alternative interpretation tracking
"""

import json
import logging
from typing import Any, Optional

from models.confidence import (
    ConfidenceLevel,
    FieldConfidence,
    SourceConfidence,
)
from models.sow_types import get_required_fields, SOWType
from services import get_llm_client
from config import (
    get_field_prompt,
    get_confidence_prompt,
    get_field_description,
    SYSTEM_PROMPT,
)

logger = logging.getLogger(__name__)


class FieldExtractor:
    """
    Extractor for individual fields with confidence scoring.
    
    Uses targeted prompts to extract specific fields and assess
    how confident the extraction is based on the source text.
    
    Example:
        ```python
        extractor = FieldExtractor()
        confidence = extractor.extract_with_confidence(
            source_type="employment_income",
            extracted_fields={"employer_name": "Acme Corp"},
            narrative="John works at Acme Corp as a Senior Manager..."
        )
        ```
    """
    
    def __init__(self, use_cache: bool = True):
        """
        Initialize the field extractor.
        
        Args:
            use_cache: Whether to use LLM response caching
        """
        self.use_cache = use_cache
        self.llm_client = get_llm_client(use_cache=use_cache)
        
        logger.info(f"FieldExtractor initialized: cache={use_cache}")
    
    def extract_field(
        self,
        field_name: str,
        sow_type: str,
        narrative: str,
    ) -> FieldConfidence:
        """
        Extract a single field with confidence scoring.
        
        Args:
            field_name: Name of the field to extract
            sow_type: Type of SOW
            narrative: Source text
            
        Returns:
            FieldConfidence with extracted value and confidence
        """
        field_description = get_field_description(sow_type, field_name)
        
        prompt = get_field_prompt(
            field_name=field_name,
            text=narrative,
            sow_type=sow_type,
            field_description=field_description,
        )
        
        try:
            response = self.llm_client.chat_json(prompt)
            
            return FieldConfidence(
                field_name=field_name,
                value=response.get("value"),
                confidence_score=response.get("confidence_score", 0.0),
                confidence_level=ConfidenceLevel.from_score(
                    response.get("confidence_score", 0.0)
                ),
                evidence=response.get("evidence"),
                reasoning=response.get("reasoning"),
            )
            
        except Exception as e:
            logger.error(f"Failed to extract field {field_name}: {e}")
            return FieldConfidence(
                field_name=field_name,
                value=None,
                confidence_score=0.0,
                confidence_level=ConfidenceLevel.UNCERTAIN,
                reasoning=f"Extraction failed: {e}",
            )
    
    def extract_with_confidence(
        self,
        source_type: str,
        extracted_fields: dict[str, Any],
        narrative: str,
        source_id: str,
    ) -> dict[str, Any]:
        """
        Score confidence for all extracted fields of a source.
        
        Uses the already-extracted values and assesses confidence
        based on evidence in the narrative.
        
        Args:
            source_type: Type of SOW
            extracted_fields: Dictionary of extracted field values
            narrative: Source narrative text
            source_id: ID of the source
            
        Returns:
            Dictionary with field_confidences and overall_confidence
        """
        prompt = get_confidence_prompt(
            extracted_json=json.dumps(extracted_fields, indent=2),
            text=narrative,
            source_id=source_id,
        )
        
        try:
            response = self.llm_client.chat_json(prompt)
            
            # Parse field confidences
            field_confidences = []
            for fc_data in response.get("field_confidences", []):
                fc = FieldConfidence(
                    field_name=fc_data.get("field_name", ""),
                    value=fc_data.get("value"),
                    confidence_score=fc_data.get("confidence_score", 0.0),
                    confidence_level=ConfidenceLevel.from_score(
                        fc_data.get("confidence_score", 0.0)
                    ),
                    evidence=fc_data.get("evidence"),
                    reasoning=fc_data.get("reasoning"),
                )
                field_confidences.append(fc)
            
            # Calculate overall confidence
            overall = response.get("overall_source_confidence", 0.0)
            if not overall and field_confidences:
                scores = [fc.confidence_score for fc in field_confidences]
                overall = sum(scores) / len(scores) if scores else 0.0
            
            return {
                "source_id": source_id,
                "field_confidences": [fc.model_dump() for fc in field_confidences],
                "overall_confidence": overall,
            }
            
        except Exception as e:
            logger.error(f"Failed to score confidence for {source_id}: {e}")
            return {
                "source_id": source_id,
                "field_confidences": [],
                "overall_confidence": 0.0,
                "error": str(e),
            }
    
    def get_source_confidence(
        self,
        source_type: str,
        extracted_fields: dict[str, Any],
        narrative: str,
        source_id: str,
    ) -> SourceConfidence:
        """
        Get full confidence analysis for a source.
        
        Args:
            source_type: Type of SOW
            extracted_fields: Extracted field values
            narrative: Source text
            source_id: Source identifier
            
        Returns:
            SourceConfidence model with all field confidences
        """
        confidence_data = self.extract_with_confidence(
            source_type=source_type,
            extracted_fields=extracted_fields,
            narrative=narrative,
            source_id=source_id,
        )
        
        # Build FieldConfidence objects
        field_confidences = []
        for fc_dict in confidence_data.get("field_confidences", []):
            fc = FieldConfidence.model_validate(fc_dict)
            field_confidences.append(fc)
        
        source_confidence = SourceConfidence(
            source_id=source_id,
            source_type=source_type,
            field_confidences=field_confidences,
        )
        source_confidence.calculate_overall_confidence()
        
        return source_confidence
    
    def validate_extraction(
        self,
        source_type: str,
        extracted_fields: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Validate that all required fields are present.
        
        Args:
            source_type: Type of SOW
            extracted_fields: Extracted field values
            
        Returns:
            Dictionary with validation results
        """
        required = get_required_fields(source_type)
        
        present = []
        missing = []
        partial = []
        
        for field in required:
            value = extracted_fields.get(field)
            
            if value is None:
                missing.append(field)
            elif isinstance(value, str) and not value.strip():
                missing.append(field)
            elif isinstance(value, str) and len(value) < 3:
                partial.append(field)
            else:
                present.append(field)
        
        total = len(required)
        completeness = len(present) / total if total > 0 else 0.0
        
        return {
            "source_type": source_type,
            "required_fields": required,
            "present_fields": present,
            "missing_fields": missing,
            "partial_fields": partial,
            "completeness_score": round(completeness, 2),
            "is_complete": len(missing) == 0,
        }
