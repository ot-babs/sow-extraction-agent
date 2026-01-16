"""
Models Package - Pydantic schemas for Source of Wealth extraction.

This package contains all data models used throughout the SOW extraction system:
- sow_types: Pydantic models for all 11 Source of Wealth types
- output_schema: Output JSON schema models for extraction results
- confidence: Confidence scoring models for per-field confidence
- kb_models: Knowledge Base driven dynamic models (NEW - source of truth)
"""

from models.kb_models import (
    KnowledgeBase,
    SOWModelFactory,
    ExtractedSource,
    AgentExtractionResult,
    get_kb,
    get_required_fields_from_kb,
    get_field_requirements_from_kb,
    validate_against_kb,
)
from models.sow_types import (
    EmploymentIncome,
    BusinessIncome,
    BusinessDividends,
    SaleOfBusiness,
    SaleOfAsset,
    SaleOfProperty,
    Inheritance,
    Gift,
    DivorceSettlement,
    LotteryWinnings,
    InsurancePayout,
    SOWType,
    get_sow_model,
    get_required_fields,
)
from models.output_schema import (
    AccountHolder,
    Metadata,
    MissingField,
    SourceOfWealth,
    Summary,
    ExtractionOutput,
    AgenticExtractionOutput,
    Complexity,
    AccountHolderType,
)
from models.confidence import (
    ConfidenceLevel,
    FieldConfidence,
    SourceConfidence,
)

__all__ = [
    # KB Models (Source of Truth)
    "KnowledgeBase",
    "SOWModelFactory",
    "ExtractedSource",
    "AgentExtractionResult",
    "get_kb",
    "get_required_fields_from_kb",
    "get_field_requirements_from_kb",
    "validate_against_kb",
    # SOW Types
    "EmploymentIncome",
    "BusinessIncome",
    "BusinessDividends",
    "SaleOfBusiness",
    "SaleOfAsset",
    "SaleOfProperty",
    "Inheritance",
    "Gift",
    "DivorceSettlement",
    "LotteryWinnings",
    "InsurancePayout",
    "SOWType",
    "get_required_fields",
    "get_sow_model",
    # Output Schema
    "AccountHolder",
    "Metadata",
    "MissingField",
    "SourceOfWealth",
    "Summary",
    "ExtractionOutput",
    "AgenticExtractionOutput",
    "Complexity",
    "AccountHolderType",
    # Confidence
    "ConfidenceLevel",
    "FieldConfidence",
    "SourceConfidence",
]
