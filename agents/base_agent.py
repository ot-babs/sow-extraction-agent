"""
Base SOW Agent.

Provides the foundation for all SOW type-specific agents.
Each agent specializes in extracting one type of source of wealth.

Uses Pydantic for STRICT validation of LLM outputs - we don't just
trust the LLM to return correct JSON structure.
"""

import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, field_validator, model_validator

from config import get_settings
from models import SourceOfWealth, MissingField
from models.sow_types import SOWType, get_required_fields

logger = logging.getLogger(__name__)


# =============================================================================
# Pydantic Models for LLM Response Validation
# =============================================================================

class LLMExtractedField(BaseModel):
    """Validates a single extracted field from LLM."""
    field_name: str
    value: Any
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    
    @field_validator('confidence', mode='before')
    @classmethod
    def clamp_confidence(cls, v):
        """Ensure confidence is between 0 and 1."""
        if v is None:
            return 0.0
        try:
            val = float(v)
            return max(0.0, min(1.0, val))
        except (TypeError, ValueError):
            return 0.0


class LLMMissingField(BaseModel):
    """Validates missing field info from LLM."""
    field_name: str
    reason: str = Field(default="Not provided in narrative")
    
    @field_validator('field_name', mode='before')
    @classmethod
    def normalize_field_name(cls, v):
        """Normalize field names - convert spaces to underscores, lowercase."""
        if isinstance(v, str):
            return v.lower().replace(" ", "_").replace("-", "_")
        return str(v)


class LLMOriginTrace(BaseModel):
    """Validates origin trace entry from LLM."""
    level: int = Field(default=1, ge=1)
    source: str = Field(default="Unknown")
    origin: str = Field(default="Unknown")


class LLMExtractionResponse(BaseModel):
    """
    Pydantic model to VALIDATE and PARSE LLM extraction responses.
    
    This ensures we don't blindly trust LLM output - we validate:
    - Required fields are present
    - Types are correct
    - Values are within bounds
    - Field names are normalized
    """
    description: str = Field(default="No description provided")
    reasoning_chain: list[str] = Field(default_factory=list)
    origin_trace: list[LLMOriginTrace] = Field(default_factory=list)
    extracted_fields: dict[str, Any] = Field(default_factory=dict)
    confidence_scores: dict[str, float] = Field(default_factory=dict)
    missing_fields: list[LLMMissingField] = Field(default_factory=list)
    
    @field_validator('extracted_fields', mode='before')
    @classmethod
    def normalize_extracted_fields(cls, v):
        """Normalize field names in extracted_fields dict."""
        if not isinstance(v, dict):
            return {}
        
        normalized = {}
        for key, value in v.items():
            # Normalize key: lowercase, underscores
            norm_key = key.lower().replace(" ", "_").replace("-", "_")
            # Convert "null" string to None
            if value == "null" or value == "None" or value == "":
                value = None
            normalized[norm_key] = value
        
        return normalized
    
    @field_validator('confidence_scores', mode='before')
    @classmethod
    def normalize_confidence_scores(cls, v):
        """Normalize and validate confidence scores."""
        if not isinstance(v, dict):
            return {}
        
        normalized = {}
        for key, value in v.items():
            norm_key = key.lower().replace(" ", "_").replace("-", "_")
            try:
                score = float(value) if value is not None else 0.0
                normalized[norm_key] = max(0.0, min(1.0, score))
            except (TypeError, ValueError):
                normalized[norm_key] = 0.0
        
        return normalized
    
    @field_validator('missing_fields', mode='before')
    @classmethod
    def parse_missing_fields(cls, v):
        """Parse missing fields - handles various LLM output formats."""
        if not v:
            return []
        
        if isinstance(v, list):
            result = []
            for item in v:
                if isinstance(item, dict):
                    # LLM might use different keys
                    field_name = item.get('field_name') or item.get('field') or item.get('name', 'unknown')
                    reason = item.get('reason') or item.get('why') or 'Not specified'
                    result.append({'field_name': field_name, 'reason': reason})
                elif isinstance(item, str):
                    result.append({'field_name': item, 'reason': 'Not provided'})
            return result
        
        return []
    
    @model_validator(mode='after')
    def ensure_consistency(self):
        """Post-validation: ensure extracted_fields and confidence_scores align."""
        # Add missing confidence scores for extracted fields
        for field_name in self.extracted_fields:
            if field_name not in self.confidence_scores:
                # If field has a value, assume medium confidence
                value = self.extracted_fields[field_name]
                self.confidence_scores[field_name] = 0.5 if value is not None else 0.0
        
        return self


class ExtractionResult(BaseModel):
    """Result from a single source extraction - validated by Pydantic."""
    
    source_type: str
    source_id: str
    description: str
    extracted_fields: dict[str, Any]
    missing_fields: list[dict[str, str]]
    completeness_score: float = Field(default=0.0, ge=0.0, le=1.0)
    confidence_scores: dict[str, float]
    reasoning_chain: list[str]
    origin_trace: Optional[list[dict[str, Any]]] = None
    needs_followup: bool = False
    followup_questions: list[str] = []


class BaseSOWAgent(ABC):
    """
    Base class for SOW type-specific extraction agents.
    
    Each agent:
    1. Uses chain-of-thought reasoning to trace fund origins
    2. Extracts all required fields for its SOW type
    3. Calculates confidence scores per field
    4. Identifies missing information
    5. Generates follow-up questions when needed
    
    Example:
        agent = EmploymentAgent()
        result = agent.extract(narrative_segment, source_id="SOW_001")
    """
    
    def __init__(
        self,
        model: Optional[str] = None,
        temperature: float = 0.1,
    ):
        """Initialize the agent with LLM configuration."""
        settings = get_settings()
        
        self.llm = ChatOpenAI(
            model=model or settings.openai_model,
            temperature=temperature,
            api_key=settings.openai_api_key,
        )
        
        self.source_type = self.get_source_type()
        self.required_fields = get_required_fields(self.source_type)
        
        logger.info(f"Initialized {self.__class__.__name__} for {self.source_type}")
    
    @abstractmethod
    def get_source_type(self) -> str:
        """Return the SOW type this agent handles."""
        pass
    
    @abstractmethod
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        """Return the chain-of-thought extraction prompt for this SOW type."""
        pass
    
    def extract(
        self,
        narrative: str,
        source_id: str,
        context: Optional[dict[str, Any]] = None,
    ) -> ExtractionResult:
        """
        Extract source of wealth information using chain-of-thought reasoning.
        
        Args:
            narrative: The narrative text to extract from
            source_id: Unique identifier for this source (e.g., SOW_001)
            context: Optional additional context
            
        Returns:
            ExtractionResult with extracted data and reasoning chain
        """
        logger.info(f"Extracting {self.source_type} as {source_id}")
        
        # Get the chain-of-thought prompt
        prompt = self.get_extraction_prompt()
        
        # Create the chain
        chain = prompt | self.llm
        
        # Execute extraction with chain-of-thought
        response = chain.invoke({
            "narrative": narrative,
            "source_id": source_id,
            "required_fields": ", ".join(self.required_fields),
            "context": context or {},
        })
        
        # Parse the response
        result = self._parse_response(response.content, source_id)
        
        # Calculate completeness
        result.completeness_score = self._calculate_completeness(result)
        
        # Determine if follow-up is needed
        result.needs_followup = result.completeness_score < 0.7
        if result.needs_followup:
            result.followup_questions = self._generate_followup_questions(result)
        
        return result
    
    def _parse_response(self, content: str, source_id: str) -> ExtractionResult:
        """
        Parse and VALIDATE the LLM response using Pydantic.
        
        We don't blindly trust LLM output - Pydantic validates:
        - JSON structure is correct
        - Field names are normalized (lowercase, underscores)
        - Confidence scores are clamped to [0, 1]
        - Missing fields are properly formatted
        - "null" strings are converted to None
        """
        import json
        
        try:
            # Extract JSON from response (may be wrapped in markdown)
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
            else:
                json_str = content
            
            data = json.loads(json_str.strip())
            
            # ========================================
            # PYDANTIC VALIDATION - Don't trust LLM!
            # ========================================
            logger.info("Validating LLM response with Pydantic...")
            
            # Validate through Pydantic model - this normalizes field names,
            # clamps confidence scores, converts "null" to None, etc.
            validated = LLMExtractionResponse.model_validate(data)
            
            logger.info(f"Validated fields: {list(validated.extracted_fields.keys())}")
            logger.info(f"Field values: {validated.extracted_fields}")
            
            # Convert validated response to ExtractionResult
            return ExtractionResult(
                source_type=self.source_type,
                source_id=source_id,
                description=validated.description,
                extracted_fields=validated.extracted_fields,
                missing_fields=[mf.model_dump() for mf in validated.missing_fields],
                completeness_score=0.0,  # Calculated later
                confidence_scores=validated.confidence_scores,
                reasoning_chain=validated.reasoning_chain,
                origin_trace=[ot.model_dump() for ot in validated.origin_trace] if validated.origin_trace else None,
            )
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.error(f"Raw content (first 500 chars): {content[:500]}")
            return self._create_error_result(source_id, f"Invalid JSON: {e}")
            
        except Exception as e:
            logger.error(f"Pydantic validation error: {e}")
            logger.error(f"Raw content (first 500 chars): {content[:500]}")
            return self._create_error_result(source_id, f"Validation error: {e}")
    
    def _create_error_result(self, source_id: str, error_msg: str) -> ExtractionResult:
        """Create an error ExtractionResult when parsing fails."""
        return ExtractionResult(
            source_type=self.source_type,
            source_id=source_id,
            description="Extraction failed",
            extracted_fields={},
            missing_fields=[{"field_name": f, "reason": error_msg} 
                           for f in self.required_fields],
            completeness_score=0.0,
            confidence_scores={},
            reasoning_chain=[f"Error: {error_msg}"],
        )
    
    def _calculate_completeness(self, result: ExtractionResult) -> float:
        """Calculate completeness score based on required fields."""
        if not self.required_fields:
            return 1.0
        
        filled = 0
        for f in self.required_fields:
            value = result.extracted_fields.get(f)
            if value is not None and value != "" and value != "null":
                filled += 1
                logger.debug(f"Field '{f}' filled: {value}")
            else:
                logger.debug(f"Field '{f}' missing or null")
        
        completeness = filled / len(self.required_fields)
        logger.info(f"Completeness: {filled}/{len(self.required_fields)} = {completeness:.2f}")
        logger.debug(f"Required fields: {self.required_fields}")
        logger.debug(f"Extracted fields keys: {list(result.extracted_fields.keys())}")
        
        return completeness
    
    def _generate_followup_questions(self, result: ExtractionResult) -> list[str]:
        """Generate follow-up questions for missing fields."""
        questions = []
        
        for field in result.missing_fields:
            field_name = field.get("field_name", "")
            questions.append(
                f"What is the {field_name.replace('_', ' ')} for this {self.source_type.replace('_', ' ')}?"
            )
        
        return questions


# =============================================================================
# Chain of Thought Prompt Template
# =============================================================================

def get_cot_template(source_type: str, required_fields_text: str, field_names: list[str] = None) -> str:
    """
    Generate a chain-of-thought template for a specific SOW type.
    
    Args:
        source_type: Display name of the source type (e.g., "Employment Income")
        required_fields_text: Formatted text of required fields from knowledge base
        field_names: List of actual field names to use in JSON (optional)
        
    Returns:
        Complete prompt template string with LangChain variables
    """
    # Create the extracted_fields example with actual field names
    if field_names:
        fields_example = ",\n    ".join([f'"{f}": "extracted value or null"' for f in field_names])
        confidence_example = ",\n    ".join([f'"{f}": 0.0' for f in field_names])
    else:
        fields_example = '"field_name": "extracted value or null"'
        confidence_example = '"field_name": 0.0'
    
    return f"""You are an expert compliance analyst extracting {source_type} information.

## YOUR TASK
Extract structured information about this source of wealth using chain-of-thought reasoning.
TRACE THE ORIGIN of the funds BACKWARD before providing the final extraction.

## NARRATIVE
{{narrative}}

## SOURCE ID: {{source_id}}

## REQUIRED FIELDS FOR {source_type}
{required_fields_text}

## CHAIN OF THOUGHT INSTRUCTIONS

**Step 1: Identify the Source**
First, identify and describe this source of wealth in one sentence.

**Step 2: Trace the Origin (CRITICAL)**
Trace the funds backward to understand their origin:
- Where did this money/asset come from?
- If inherited: What was the original source of the deceased's wealth?
- If a gift: What was the donor's source of wealth?
- If business: How was the business acquired/funded?
- Keep tracing until you reach a "primary source" (employment, business founding, etc.)

**Step 3: Extract Each Field**
For each required field listed above:
- Quote the relevant text from the narrative
- Extract the value EXACTLY as stated (do not infer or make up values)
- Rate your confidence (0.0-1.0)
- If a field is not mentioned, set it to null

**Step 4: Identify Gaps**
List any required information that is missing or unclear.

## OUTPUT FORMAT
Respond with JSON only. Use EXACTLY these field names in extracted_fields:
```json
{{{{
  "description": "Brief description of this source",
  "reasoning_chain": [
    "Step 1: [Your identification reasoning]",
    "Step 2: [Your origin tracing reasoning]",
    "Step 3: [Your field extraction reasoning]"
  ],
  "origin_trace": [
    {{{{
      "level": 1,
      "source": "Immediate source description",
      "origin": "How this was obtained"
    }}}}
  ],
  "extracted_fields": {{{{
    {fields_example}
  }}}},
  "confidence_scores": {{{{
    {confidence_example}
  }}}},
  "missing_fields": [
    {{{{
      "field_name": "name of missing field",
      "reason": "why it's missing"
    }}}}
  ]
}}}}
```

IMPORTANT: Use the EXACT field names shown above in extracted_fields and confidence_scores. Do not rename or abbreviate them."""


# Keep old template for backward compatibility (deprecated)
CHAIN_OF_THOUGHT_TEMPLATE = """You are an expert compliance analyst extracting {source_type} information.

## YOUR TASK
Extract structured information about this source of wealth using chain-of-thought reasoning.
TRACE THE ORIGIN of the funds BACKWARD before providing the final extraction.

## NARRATIVE
{narrative}

## SOURCE ID: {source_id}

## REQUIRED FIELDS FOR {source_type}
{required_fields}

## CHAIN OF THOUGHT INSTRUCTIONS

**Step 1: Identify the Source**
First, identify and describe this source of wealth in one sentence.

**Step 2: Trace the Origin (CRITICAL)**
Trace the funds backward to understand their origin:
- Where did this money/asset come from?
- If inherited: What was the original source of the deceased's wealth?
- If a gift: What was the donor's source of wealth?
- If business: How was the business acquired/funded?
- Keep tracing until you reach a "primary source" (employment, business founding, etc.)

**Step 3: Extract Each Field**
For each required field:
- Quote the relevant text from the narrative
- Extract the value
- Rate your confidence (0.0-1.0)
- Note if the field is missing and why

**Step 4: Identify Gaps**
List any required information that is missing or unclear.

## OUTPUT FORMAT
Respond with JSON only:
```json
{{
  "description": "Brief description of this source",
  "reasoning_chain": [
    "Step 1: [Your identification reasoning]",
    "Step 2: [Your origin tracing reasoning]",
    "Step 3: [Your field extraction reasoning]"
  ],
  "origin_trace": [
    {{
      "level": 1,
      "source": "Immediate source description",
      "origin": "How this was obtained"
    }},
    {{
      "level": 2,
      "source": "Prior source (if applicable)",
      "origin": "How the prior source obtained it"
    }}
  ],
  "extracted_fields": {{
    "field_name": "extracted value or null"
  }},
  "confidence_scores": {{
    "field_name": 0.0 to 1.0
  }},
  "missing_fields": [
    {{
      "field_name": "name of missing field",
      "reason": "why it's missing"
    }}
  ]
}}
```"""
