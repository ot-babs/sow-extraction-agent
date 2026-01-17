"""
Knowledge Base Driven Pydantic Models.

This module dynamically generates Pydantic models from the knowledge base
(sow_requirements.json) ensuring that the models are always in sync with
the source of truth.

Key Features:
- Models are generated at runtime from the knowledge base
- Required fields are automatically determined from KB
- Validation is driven by KB specifications
- No manual synchronization needed between KB and models
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, Union
from pydantic import BaseModel, Field, create_model
from decimal import Decimal


# =============================================================================
# Knowledge Base Loader
# =============================================================================

class KnowledgeBase:
    """
    Singleton loader for the SOW requirements knowledge base.
    
    Provides centralized access to field requirements, descriptions,
    and examples for all 11 SOW types.
    """
    
    _instance: Optional["KnowledgeBase"] = None
    _data: Optional[Dict[str, Any]] = None
    
    def __new__(cls) -> "KnowledgeBase":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._data is None:
            self._load_knowledge_base()
    
    def _load_knowledge_base(self) -> None:
        """Load the knowledge base from JSON file."""
        kb_path = Path(__file__).parent.parent / "knowledge_base" / "sow_requirements.json"
        
        if not kb_path.exists():
            raise FileNotFoundError(f"Knowledge base not found at {kb_path}")
        
        with open(kb_path, "r", encoding="utf-8") as f:
            self._data = json.load(f)
    
    @property
    def sow_types(self) -> Dict[str, Any]:
        """Get all SOW type definitions."""
        return self._data.get("source_of_wealth_types", {})
    
    def get_sow_type(self, sow_type: str) -> Dict[str, Any]:
        """
        Get definition for a specific SOW type.
        
        Args:
            sow_type: The SOW type key (e.g., 'employment_income')
            
        Returns:
            Dict with display_name, description, required_fields
        """
        return self.sow_types.get(sow_type, {})
    
    def get_required_fields(self, sow_type: str) -> Dict[str, Dict[str, Any]]:
        """
        Get required fields for a SOW type.
        
        Args:
            sow_type: The SOW type key
            
        Returns:
            Dict mapping field_name -> {description, examples}
        """
        type_def = self.get_sow_type(sow_type)
        return type_def.get("required_fields", {})
    
    def get_field_names(self, sow_type: str) -> List[str]:
        """Get list of required field names for a SOW type."""
        return list(self.get_required_fields(sow_type).keys())
    
    def get_display_name(self, sow_type: str) -> str:
        """Get the human-readable display name for a SOW type."""
        type_def = self.get_sow_type(sow_type)
        return type_def.get("display_name", sow_type.replace("_", " ").title())
    
    def get_description(self, sow_type: str) -> str:
        """Get the description for a SOW type."""
        type_def = self.get_sow_type(sow_type)
        return type_def.get("description", "")
    
    def get_all_sow_types(self) -> List[str]:
        """Get list of all SOW type keys."""
        return list(self.sow_types.keys())
    
    def get_field_description(self, sow_type: str, field_name: str) -> str:
        """Get the description for a specific field."""
        fields = self.get_required_fields(sow_type)
        field_def = fields.get(field_name, {})
        return field_def.get("description", "")
    
    def get_field_examples(self, sow_type: str, field_name: str) -> List[str]:
        """Get examples for a specific field."""
        fields = self.get_required_fields(sow_type)
        field_def = fields.get(field_name, {})
        return field_def.get("examples", [])
    
    def format_fields_for_prompt(self, sow_type: str) -> str:
        """
        Format required fields for LLM prompt injection.
        
        Returns a formatted string describing all required fields
        with their descriptions and examples.
        """
        fields = self.get_required_fields(sow_type)
        display_name = self.get_display_name(sow_type)
        description = self.get_description(sow_type)
        
        lines = [
            f"## {display_name}",
            f"{description}",
            "",
            "### Required Fields (from Knowledge Base):",
        ]
        
        for field_name, field_def in fields.items():
            desc = field_def.get("description", "No description")
            examples = field_def.get("examples", [])
            
            lines.append(f"- **{field_name}**: {desc}")
            if examples:
                examples_str = ", ".join([f'"{ex}"' for ex in examples[:3]])
                lines.append(f"  Examples: {examples_str}")
        
        return "\n".join(lines)
    
    def to_json_schema(self, sow_type: str) -> Dict[str, Any]:
        """
        Generate a JSON schema for the required fields of a SOW type.
        
        This can be used for structured output with LLMs.
        """
        fields = self.get_required_fields(sow_type)
        
        properties = {}
        for field_name, field_def in fields.items():
            properties[field_name] = {
                "type": "string",
                "description": field_def.get("description", ""),
            }
        
        return {
            "type": "object",
            "properties": properties,
            "required": list(fields.keys()),
        }


# =============================================================================
# Dynamic Pydantic Model Factory
# =============================================================================

class SOWModelFactory:
    """
    Factory for creating Pydantic models dynamically from the knowledge base.
    
    Models are created on-demand and cached for performance.
    """
    
    _models: Dict[str, Type[BaseModel]] = {}
    _kb: Optional[KnowledgeBase] = None
    
    @classmethod
    def _get_kb(cls) -> KnowledgeBase:
        """Get or create the knowledge base instance."""
        if cls._kb is None:
            cls._kb = KnowledgeBase()
        return cls._kb
    
    @classmethod
    def create_model(cls, sow_type: str) -> Type[BaseModel]:
        """
        Create a Pydantic model for a SOW type.
        
        The model is dynamically generated from the knowledge base,
        ensuring all required fields are included.
        
        Args:
            sow_type: The SOW type key (e.g., 'employment_income')
            
        Returns:
            A Pydantic model class with all required fields
        """
        # Return cached model if available
        if sow_type in cls._models:
            return cls._models[sow_type]
        
        kb = cls._get_kb()
        fields = kb.get_required_fields(sow_type)
        display_name = kb.get_display_name(sow_type)
        
        if not fields:
            raise ValueError(f"Unknown SOW type: {sow_type}")
        
        # Build field definitions for create_model
        field_definitions = {}
        
        for field_name, field_def in fields.items():
            description = field_def.get("description", "")
            # All fields are optional (nullable) since they may not be in narrative
            field_definitions[field_name] = (
                Optional[str],
                Field(default=None, description=description)
            )
        
        # Create the model class dynamically
        model_name = f"{sow_type.title().replace('_', '')}Model"
        
        model = create_model(
            model_name,
            __doc__=f"Dynamically generated model for {display_name} from knowledge base.",
            **field_definitions
        )
        
        # Add helper methods
        model.sow_type = sow_type
        model.display_name = display_name
        model.required_field_names = classmethod(lambda cls: list(fields.keys()))
        
        # Cache and return
        cls._models[sow_type] = model
        return model
    
    @classmethod
    def get_all_models(cls) -> Dict[str, Type[BaseModel]]:
        """Get all SOW type models."""
        kb = cls._get_kb()
        for sow_type in kb.get_all_sow_types():
            cls.create_model(sow_type)
        return cls._models
    
    @classmethod
    def validate_extraction(
        cls,
        sow_type: str,
        extracted_fields: Dict[str, Any]
    ) -> tuple[bool, Dict[str, Any], List[Dict[str, str]]]:
        """
        Validate extracted fields against the knowledge base schema.
        
        Args:
            sow_type: The SOW type
            extracted_fields: Dict of extracted field values
            
        Returns:
            Tuple of (is_valid, validated_fields, missing_fields)
        """
        kb = cls._get_kb()
        required = kb.get_required_fields(sow_type)
        
        validated = {}
        missing = []
        
        for field_name, field_def in required.items():
            value = extracted_fields.get(field_name)
            
            if value is None or value == "" or value == "null":
                missing.append({
                    "field_name": field_name,
                    "description": field_def.get("description", ""),
                    "reason": "Not found in narrative"
                })
                validated[field_name] = None
            else:
                validated[field_name] = value
        
        is_valid = len(missing) == 0
        return is_valid, validated, missing
    
    @classmethod
    def calculate_completeness(
        cls,
        sow_type: str,
        extracted_fields: Dict[str, Any]
    ) -> float:
        """
        Calculate completeness score for extracted fields.
        
        Args:
            sow_type: The SOW type
            extracted_fields: Dict of extracted field values
            
        Returns:
            Completeness score from 0.0 to 1.0
        """
        kb = cls._get_kb()
        required = kb.get_field_names(sow_type)
        
        if not required:
            return 0.0
        
        present = 0
        for field_name in required:
            value = extracted_fields.get(field_name)
            if value is not None and value != "" and value != "null":
                present += 1
        
        return present / len(required)


# =============================================================================
# Extraction Result Model (KB-Driven)
# =============================================================================

class ExtractedSource(BaseModel):
    """
    A single extracted source of wealth with KB-validated fields.
    """
    source_type: str = Field(description="SOW type from knowledge base")
    source_id: str = Field(description="Unique identifier (e.g., SOW_001)")
    description: str = Field(description="Brief description of this source")
    
    # Dynamically extracted fields (keys from KB)
    extracted_fields: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extracted field values keyed by field name from KB"
    )
    
    # Missing fields from KB requirements
    missing_fields: List[Dict[str, str]] = Field(
        default_factory=list,
        description="List of missing required fields"
    )
    
    # Completeness score
    completeness_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Percentage of required KB fields present"
    )
    
    # Agent reasoning
    reasoning: List[str] = Field(
        default_factory=list,
        description="Agent's chain-of-thought reasoning steps"
    )
    
    # Confidence per field
    field_confidences: Dict[str, float] = Field(
        default_factory=dict,
        description="Confidence score (0-1) for each extracted field"
    )
    
    # Origin chain for inheritance/gift
    origin_chain: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Traced origin chain for gifts/inheritance"
    )
    
    @classmethod
    def from_kb_extraction(
        cls,
        sow_type: str,
        source_id: str,
        raw_extraction: Dict[str, Any],
        reasoning: List[str] = None
    ) -> "ExtractedSource":
        """
        Create an ExtractedSource by validating against KB.
        
        Args:
            sow_type: The SOW type
            source_id: Unique ID for this source
            raw_extraction: Raw LLM response containing extracted_fields, etc.
            reasoning: Agent's reasoning steps
            
        Returns:
            Validated ExtractedSource instance
        """
        # Extract the nested extracted_fields from LLM response
        # The LLM returns: {"extracted_fields": {...}, "confidence_scores": {...}, ...}
        extracted_fields_dict = raw_extraction.get("extracted_fields", {})
        
        # If raw_extraction doesn't have "extracted_fields" key, assume it IS the fields
        if not extracted_fields_dict and raw_extraction:
            # Check if raw_extraction looks like field data (has known field names)
            kb = KnowledgeBase()
            known_fields = kb.get_field_names(sow_type)
            if any(k in raw_extraction for k in known_fields):
                extracted_fields_dict = raw_extraction
        
        is_valid, validated_fields, missing = SOWModelFactory.validate_extraction(
            sow_type, extracted_fields_dict
        )
        
        completeness = SOWModelFactory.calculate_completeness(
            sow_type, validated_fields
        )
        
        # Get description from extraction or generate
        description = raw_extraction.get(
            "description",
            f"{KnowledgeBase().get_display_name(sow_type)} source"
        )
        
        # Get confidence scores if provided
        confidences = raw_extraction.get("confidence_scores", {})
        
        # Get origin chain if provided
        origin_chain = raw_extraction.get("origin_chain") or raw_extraction.get("origin_trace")
        
        return cls(
            source_type=sow_type,
            source_id=source_id,
            description=description,
            extracted_fields=validated_fields,
            missing_fields=missing,
            completeness_score=completeness,
            reasoning=reasoning or [],
            field_confidences=confidences,
            origin_chain=origin_chain
        )


class AgentExtractionResult(BaseModel):
    """
    Complete extraction result from the agentic system.
    """
    case_id: str = Field(description="Case identifier")
    
    case_name: Optional[str] = Field(
        default=None,
        description="Human-readable case name/description"
    )
    
    complexity: Optional[str] = Field(
        default=None,
        description="Case complexity level (simple, medium, complex, edge)"
    )
    
    account_holder: Dict[str, Any] = Field(
        default_factory=lambda: {"name": "Unknown", "type": "individual"},
        description="Account holder information"
    )
    
    total_stated_net_worth: Optional[float] = Field(
        default=None,
        description="Total stated net worth from narrative"
    )
    
    currency: str = Field(
        default="GBP",
        description="Currency for monetary values"
    )
    
    sources: List[ExtractedSource] = Field(
        default_factory=list,
        description="All extracted sources of wealth"
    )
    
    overall_completeness: float = Field(
        default=0.0,
        description="Average completeness across all sources"
    )
    
    follow_up_questions: List[str] = Field(
        default_factory=list,
        description="Recommended follow-up questions"
    )
    
    agent_reasoning_summary: List[str] = Field(
        default_factory=list,
        description="High-level summary of agent's reasoning"
    )
    
    def calculate_summary(self) -> Dict[str, Any]:
        """Calculate summary statistics."""
        total = len(self.sources)
        complete = sum(1 for s in self.sources if s.completeness_score == 1.0)
        incomplete = total - complete
        
        avg_completeness = (
            sum(s.completeness_score for s in self.sources) / total
            if total > 0 else 0.0
        )
        
        self.overall_completeness = avg_completeness
        
        return {
            "total_sources": total,
            "complete_sources": complete,
            "incomplete_sources": incomplete,
            "overall_completeness": avg_completeness
        }
    
    def to_output_json(self) -> Dict[str, Any]:
        """Convert to the expected output JSON format from README."""
        summary = self.calculate_summary()
        
        # Build metadata with optional fields
        metadata: Dict[str, Any] = {
            "case_id": self.case_id,
        }
        
        # Add case_name and complexity if available
        if self.case_name:
            metadata["case_name"] = self.case_name
        if self.complexity:
            metadata["complexity"] = self.complexity
            
        # Add remaining required fields
        metadata["account_holder"] = self.account_holder
        metadata["total_stated_net_worth"] = self.total_stated_net_worth
        metadata["currency"] = self.currency
        
        return {
            "metadata": metadata,
            "sources_of_wealth": [
                {
                    "source_type": s.source_type,
                    "source_id": s.source_id,
                    "description": s.description,
                    "extracted_fields": s.extracted_fields,
                    "missing_fields": [
                        {"field_name": mf["field_name"], "reason": mf.get("reason", "Not stated")}
                        for mf in s.missing_fields
                    ],
                    "completeness_score": s.completeness_score,
                }
                for s in self.sources
            ],
            "summary": {
                "total_sources_identified": summary["total_sources"],
                "fully_complete_sources": summary["complete_sources"],
                "sources_with_missing_fields": summary["incomplete_sources"],
                "overall_completeness_score": summary["overall_completeness"],
            },
            "recommended_follow_up_questions": self.follow_up_questions,
        }


# =============================================================================
# Convenience Functions
# =============================================================================

def get_kb() -> KnowledgeBase:
    """Get the knowledge base singleton instance."""
    return KnowledgeBase()


def get_required_fields_from_kb(sow_type: str) -> List[str]:
    """Get required field names for a SOW type from KB."""
    return get_kb().get_field_names(sow_type)


def get_field_requirements_from_kb(sow_type: str) -> str:
    """Get formatted field requirements for LLM prompts."""
    return get_kb().format_fields_for_prompt(sow_type)


def validate_against_kb(
    sow_type: str,
    extracted_fields: Dict[str, Any]
) -> tuple[bool, List[Dict[str, str]]]:
    """
    Validate extracted fields against KB requirements.
    
    Returns:
        Tuple of (is_complete, missing_fields)
    """
    is_valid, _, missing = SOWModelFactory.validate_extraction(sow_type, extracted_fields)
    return is_valid, missing
