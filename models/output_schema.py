"""
Output Schema Models.

This module defines Pydantic models for the extraction output JSON structure
as specified in the README and demonstrated in expected_output.json files.

The output schema includes:
- Metadata: Case information and account holder details
- SourceOfWealth: Individual extracted sources with fields and completeness
- Summary: Aggregated statistics across all sources
- ExtractionOutput: The complete output structure
"""

from decimal import Decimal
from enum import Enum
from typing import Any, Optional, Union

from pydantic import BaseModel, Field, computed_field

from models.sow_types import SOWType


class AccountHolderType(str, Enum):
    """Type of account holder."""
    
    INDIVIDUAL = "individual"
    JOINT = "joint"


class Complexity(str, Enum):
    """Case complexity level."""
    
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"
    EDGE_CASE = "edge_case"


class HolderInfo(BaseModel):
    """Information about a single account holder (for joint accounts)."""
    
    name: str = Field(description="Name of the account holder")
    role: Optional[str] = Field(
        default=None,
        description="Role in the account (e.g., primary, secondary)"
    )


class AccountHolder(BaseModel):
    """Account holder information."""
    
    name: str = Field(description="Name of the account holder(s)")
    type: AccountHolderType = Field(
        default=AccountHolderType.INDIVIDUAL,
        description="Whether individual or joint account"
    )
    holders: Optional[list[HolderInfo]] = Field(
        default=None,
        description="List of holders for joint accounts"
    )


class Metadata(BaseModel):
    """
    Metadata for the extraction output.
    
    Contains case identification and account holder information.
    """
    
    case_id: str = Field(description="Unique identifier for the case")
    case_name: Optional[str] = Field(
        default=None,
        description="Descriptive name of the case"
    )
    complexity: Optional[Complexity] = Field(
        default=None,
        description="Complexity level of the case"
    )
    account_holder: AccountHolder = Field(
        description="Account holder information"
    )
    total_stated_net_worth: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Total stated net worth"
    )
    currency: str = Field(
        default="GBP",
        description="Currency for monetary values"
    )


class MissingField(BaseModel):
    """
    Information about a missing required field.
    
    Used to track which fields are missing and why.
    """
    
    field_name: str = Field(description="Name of the missing field")
    reason: str = Field(description="Reason why the field is missing")
    partially_answered: Optional[bool] = Field(
        default=None,
        description="Whether the field has partial information"
    )


class SourceOfWealth(BaseModel):
    """
    A single extracted Source of Wealth.
    
    Contains the extracted fields, missing fields, and completeness score
    for one source of wealth identified in the narrative.
    """
    
    source_type: str = Field(
        description="Type of SOW (one of 11 types from SOWType enum)"
    )
    source_id: str = Field(
        description="Unique identifier for this source (e.g., SOW_001)"
    )
    description: str = Field(
        description="Brief description of this source"
    )
    attributed_to: Optional[str] = Field(
        default=None,
        description="Person this source is attributed to (for joint accounts)"
    )
    extracted_fields: dict[str, Any] = Field(
        default_factory=dict,
        description="All extracted field values for this SOW type"
    )
    missing_fields: list[MissingField] = Field(
        default_factory=list,
        description="List of missing required fields"
    )
    completeness_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Completeness score from 0.0 to 1.0"
    )
    notes: Optional[str] = Field(
        default=None,
        description="Additional notes or observations"
    )
    
    # Fields for source chain tracking (inheritance, gift)
    source_chain_analysis: Optional[dict[str, Any]] = Field(
        default=None,
        description="Analysis of the source chain for gifts/inheritance"
    )
    donor_wealth_chain: Optional[list[dict[str, Any]]] = Field(
        default=None,
        description="Chain of wealth sources for donors"
    )
    
    # Compliance flags
    compliance_flags: Optional[list[str]] = Field(
        default=None,
        description="Any compliance concerns or flags"
    )
    compliance_risk_flags: Optional[list[str]] = Field(
        default=None,
        description="Risk flags for compliance review"
    )
    
    # Agentic extraction fields
    confidence: Optional[str] = Field(
        default=None,
        description="Confidence level for this extraction (HIGH, MEDIUM, LOW)"
    )
    origin_chain: Optional[list[dict[str, Any]]] = Field(
        default=None,
        description="Chain of origin tracing for inheritance/gift sources"
    )


class Summary(BaseModel):
    """
    Summary statistics for the extraction.
    
    Provides aggregated metrics across all identified sources.
    """
    
    total_sources_identified: int = Field(
        default=0,
        ge=0,
        description="Total number of SOW sources identified"
    )
    fully_complete_sources: int = Field(
        default=0,
        ge=0,
        description="Number of sources with 100% completeness"
    )
    sources_with_missing_fields: int = Field(
        default=0,
        ge=0,
        description="Number of sources with missing fields"
    )
    overall_completeness_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Average completeness across all sources"
    )
    notes: Optional[str] = Field(
        default=None,
        description="Summary observations"
    )


class ExtractionOutput(BaseModel):
    """
    Complete extraction output structure.
    
    This is the main output model that combines all extraction results
    into the final JSON structure.
    
    Example structure:
    ```json
    {
        "metadata": {...},
        "sources_of_wealth": [...],
        "summary": {...},
        "recommended_follow_up_questions": [...]
    }
    ```
    """
    
    metadata: Metadata = Field(description="Case and account holder metadata")
    sources_of_wealth: list[SourceOfWealth] = Field(
        default_factory=list,
        description="List of extracted SOW sources"
    )
    summary: Summary = Field(
        default_factory=Summary,
        description="Summary statistics"
    )
    recommended_follow_up_questions: Optional[list[str]] = Field(
        default=None,
        description="Suggested follow-up questions for missing information"
    )
    
    def calculate_summary(self) -> None:
        """
        Calculate and update summary statistics based on sources_of_wealth.
        
        Updates:
        - total_sources_identified
        - fully_complete_sources
        - sources_with_missing_fields
        - overall_completeness_score
        """
        if not self.sources_of_wealth:
            self.summary = Summary()
            return
        
        total = len(self.sources_of_wealth)
        fully_complete = sum(
            1 for s in self.sources_of_wealth 
            if s.completeness_score == 1.0
        )
        with_missing = sum(
            1 for s in self.sources_of_wealth 
            if s.missing_fields
        )
        avg_completeness = sum(
            s.completeness_score for s in self.sources_of_wealth
        ) / total
        
        self.summary = Summary(
            total_sources_identified=total,
            fully_complete_sources=fully_complete,
            sources_with_missing_fields=with_missing,
            overall_completeness_score=round(avg_completeness, 2),
        )
    
    def to_json_dict(self) -> dict[str, Any]:
        """
        Convert to JSON-serializable dictionary.
        
        Handles Decimal conversion and removes None values.
        """
        return self.model_dump(
            mode="json",
            exclude_none=True,
        )


# =============================================================================
# Agentic Extraction Output (for parallel agent extraction)
# =============================================================================

class AgenticExtractionOutput(BaseModel):
    """
    Output model for agentic (parallel agent) extraction.
    
    This is a simplified output format used by the ExtractionOrchestrator
    when using parallel SOW agents with chain-of-thought reasoning.
    """
    
    case_id: str = Field(description="Case identifier")
    sources: list[SourceOfWealth] = Field(
        default_factory=list,
        description="List of extracted sources"
    )
    overall_confidence: str = Field(
        default="LOW",
        description="Overall confidence level (HIGH, MEDIUM, LOW)"
    )
    missing_fields: list[MissingField] = Field(
        default_factory=list,
        description="All missing fields across sources"
    )
    extraction_notes: list[str] = Field(
        default_factory=list,
        description="Notes from the extraction process"
    )
    
    def to_json_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return self.model_dump(mode="json", exclude_none=True)
