"""
Base SOW Agent.

Provides the foundation for all SOW type-specific agents.
Each agent specializes in extracting one type of source of wealth.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from config import get_settings
from models import SourceOfWealth, MissingField
from models.sow_types import SOWType, get_required_fields

logger = logging.getLogger(__name__)


class ExtractionResult(BaseModel):
    """Result from a single source extraction."""
    
    source_type: str
    source_id: str
    description: str
    extracted_fields: dict[str, Any]
    missing_fields: list[dict[str, str]]
    completeness_score: float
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
        """Parse the LLM response into ExtractionResult."""
        import json
        
        try:
            # Extract JSON from response (may be wrapped in markdown)
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
            else:
                json_str = content
            
            data = json.loads(json_str)
            
            return ExtractionResult(
                source_type=self.source_type,
                source_id=source_id,
                description=data.get("description", ""),
                extracted_fields=data.get("extracted_fields", {}),
                missing_fields=data.get("missing_fields", []),
                completeness_score=0.0,  # Calculated later
                confidence_scores=data.get("confidence_scores", {}),
                reasoning_chain=data.get("reasoning_chain", []),
                origin_trace=data.get("origin_trace"),
            )
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return ExtractionResult(
                source_type=self.source_type,
                source_id=source_id,
                description="Extraction failed",
                extracted_fields={},
                missing_fields=[{"field_name": f, "reason": "Extraction failed"} 
                               for f in self.required_fields],
                completeness_score=0.0,
                confidence_scores={},
                reasoning_chain=[f"Error: {str(e)}"],
            )
    
    def _calculate_completeness(self, result: ExtractionResult) -> float:
        """Calculate completeness score based on required fields."""
        if not self.required_fields:
            return 1.0
        
        filled = sum(
            1 for f in self.required_fields
            if result.extracted_fields.get(f) is not None
        )
        
        return filled / len(self.required_fields)
    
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
