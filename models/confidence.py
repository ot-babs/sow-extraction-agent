"""
Confidence Scoring Models.

This module defines models for per-field confidence scoring,
allowing the system to indicate how confident it is in each
extracted value.

Confidence levels:
- HIGH: Clear, explicit statement in the text
- MEDIUM: Inferred from context or partial information
- LOW: Uncertain, multiple interpretations possible
- UNCERTAIN: Unable to determine with reasonable confidence
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ConfidenceLevel(str, Enum):
    """
    Confidence level for extracted values.
    
    Levels:
    - HIGH (0.8-1.0): Clear, explicit statement in the text
    - MEDIUM (0.5-0.79): Inferred from context or partial information
    - LOW (0.2-0.49): Uncertain, multiple interpretations possible
    - UNCERTAIN (0.0-0.19): Unable to determine with reasonable confidence
    """
    
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNCERTAIN = "uncertain"
    
    @classmethod
    def from_score(cls, score: float) -> "ConfidenceLevel":
        """
        Convert a numeric confidence score to a confidence level.
        
        Args:
            score: Confidence score from 0.0 to 1.0
            
        Returns:
            Corresponding ConfidenceLevel
        """
        if score >= 0.8:
            return cls.HIGH
        elif score >= 0.5:
            return cls.MEDIUM
        elif score >= 0.2:
            return cls.LOW
        else:
            return cls.UNCERTAIN
    
    def to_score_range(self) -> tuple[float, float]:
        """
        Get the score range for this confidence level.
        
        Returns:
            Tuple of (min_score, max_score)
        """
        ranges = {
            ConfidenceLevel.HIGH: (0.8, 1.0),
            ConfidenceLevel.MEDIUM: (0.5, 0.79),
            ConfidenceLevel.LOW: (0.2, 0.49),
            ConfidenceLevel.UNCERTAIN: (0.0, 0.19),
        }
        return ranges[self]


class FieldConfidence(BaseModel):
    """
    Confidence information for a single extracted field.
    
    Tracks:
    - The extracted value
    - Confidence level and score
    - Supporting evidence from the text
    - Alternative interpretations if any
    """
    
    field_name: str = Field(description="Name of the extracted field")
    value: Optional[Any] = Field(
        default=None,
        description="The extracted value (None if not found)"
    )
    confidence_level: ConfidenceLevel = Field(
        default=ConfidenceLevel.UNCERTAIN,
        description="Categorical confidence level"
    )
    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Numeric confidence score from 0.0 to 1.0"
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Text excerpt supporting this extraction"
    )
    reasoning: Optional[str] = Field(
        default=None,
        description="Explanation of how the value was determined"
    )
    alternatives: Optional[list[dict[str, Any]]] = Field(
        default=None,
        description="Alternative interpretations with their confidence"
    )
    
    @classmethod
    def create(
        cls,
        field_name: str,
        value: Optional[Any],
        confidence_score: float,
        evidence: Optional[str] = None,
        reasoning: Optional[str] = None,
    ) -> "FieldConfidence":
        """
        Factory method to create a FieldConfidence with auto-calculated level.
        
        Args:
            field_name: Name of the field
            value: Extracted value
            confidence_score: Numeric confidence (0.0-1.0)
            evidence: Supporting text excerpt
            reasoning: Explanation of extraction
            
        Returns:
            FieldConfidence instance
        """
        return cls(
            field_name=field_name,
            value=value,
            confidence_level=ConfidenceLevel.from_score(confidence_score),
            confidence_score=confidence_score,
            evidence=evidence,
            reasoning=reasoning,
        )
    
    @property
    def is_confident(self) -> bool:
        """Check if the extraction has high or medium confidence."""
        return self.confidence_level in (ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM)
    
    @property
    def is_missing(self) -> bool:
        """Check if the value is missing."""
        return self.value is None


class SourceConfidence(BaseModel):
    """
    Aggregated confidence information for a single Source of Wealth.
    
    Contains per-field confidence scores and overall source confidence.
    """
    
    source_id: str = Field(description="ID of the SOW source")
    source_type: str = Field(description="Type of SOW")
    field_confidences: list[FieldConfidence] = Field(
        default_factory=list,
        description="Confidence for each extracted field"
    )
    overall_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Average confidence across all fields"
    )
    overall_confidence_level: ConfidenceLevel = Field(
        default=ConfidenceLevel.UNCERTAIN,
        description="Overall confidence level"
    )
    extraction_notes: Optional[str] = Field(
        default=None,
        description="Notes about the extraction process"
    )
    
    def calculate_overall_confidence(self) -> None:
        """
        Calculate overall confidence from field confidences.
        
        Updates overall_confidence and overall_confidence_level.
        """
        if not self.field_confidences:
            self.overall_confidence = 0.0
            self.overall_confidence_level = ConfidenceLevel.UNCERTAIN
            return
        
        # Calculate weighted average (non-missing fields weighted more)
        total_score = 0.0
        total_weight = 0.0
        
        for fc in self.field_confidences:
            weight = 1.0 if not fc.is_missing else 0.5
            total_score += fc.confidence_score * weight
            total_weight += weight
        
        if total_weight > 0:
            self.overall_confidence = round(total_score / total_weight, 2)
        else:
            self.overall_confidence = 0.0
        
        self.overall_confidence_level = ConfidenceLevel.from_score(
            self.overall_confidence
        )
    
    def get_high_confidence_fields(self) -> list[FieldConfidence]:
        """Get all fields with high confidence."""
        return [
            fc for fc in self.field_confidences 
            if fc.confidence_level == ConfidenceLevel.HIGH
        ]
    
    def get_low_confidence_fields(self) -> list[FieldConfidence]:
        """Get all fields with low or uncertain confidence."""
        return [
            fc for fc in self.field_confidences 
            if fc.confidence_level in (ConfidenceLevel.LOW, ConfidenceLevel.UNCERTAIN)
        ]
    
    def get_missing_fields(self) -> list[FieldConfidence]:
        """Get all missing fields."""
        return [fc for fc in self.field_confidences if fc.is_missing]


class ExtractionConfidence(BaseModel):
    """
    Complete confidence information for an extraction.
    
    Contains confidence data for all extracted sources.
    """
    
    case_id: str = Field(description="Case identifier")
    source_confidences: list[SourceConfidence] = Field(
        default_factory=list,
        description="Confidence for each extracted source"
    )
    overall_extraction_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Overall confidence for the entire extraction"
    )
    
    def calculate_overall_confidence(self) -> None:
        """Calculate overall extraction confidence from source confidences."""
        if not self.source_confidences:
            self.overall_extraction_confidence = 0.0
            return
        
        total = sum(sc.overall_confidence for sc in self.source_confidences)
        self.overall_extraction_confidence = round(
            total / len(self.source_confidences), 2
        )
    
    def get_confidence_summary(self) -> dict[str, Any]:
        """
        Get a summary of confidence across the extraction.
        
        Returns:
            Dictionary with confidence statistics
        """
        if not self.source_confidences:
            return {
                "total_sources": 0,
                "high_confidence_sources": 0,
                "low_confidence_sources": 0,
                "average_confidence": 0.0,
            }
        
        high_conf = sum(
            1 for sc in self.source_confidences 
            if sc.overall_confidence_level == ConfidenceLevel.HIGH
        )
        low_conf = sum(
            1 for sc in self.source_confidences 
            if sc.overall_confidence_level in (ConfidenceLevel.LOW, ConfidenceLevel.UNCERTAIN)
        )
        
        return {
            "total_sources": len(self.source_confidences),
            "high_confidence_sources": high_conf,
            "low_confidence_sources": low_conf,
            "average_confidence": self.overall_extraction_confidence,
        }
