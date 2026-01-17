"""
Agent Tools.

These are the tools available to agents for decision-making:
- resolve_chain: Trace the origin of funds through inheritance/gift chains
- generate_follow_up_questions: Generate clarifying questions for missing info
- re_extract_with_focus: Re-extract with focus on specific fields
"""

import logging
from typing import Any, Optional

from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import get_settings

logger = logging.getLogger(__name__)


# =============================================================================
# Chain Resolver Tool
# =============================================================================

@tool
def resolve_chain(
    source_description: str,
    source_type: str,
    narrative: str,
) -> dict[str, Any]:
    """
    Trace the origin of funds through inheritance/gift chains.
    
    Use this tool when you identify an inheritance, gift, or any source
    that may have a prior origin (e.g., inherited business, gifted property).
    
    Args:
        source_description: Brief description of the source to trace
        source_type: Type of source (inheritance, gift, etc.)
        narrative: The full narrative text to search for chain information
        
    Returns:
        Chain analysis with origin trace and terminal source
    """
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_model,
        temperature=0.1,
        api_key=settings.openai_api_key,
    )
    
    prompt = ChatPromptTemplate.from_template("""You are a compliance analyst tracing the origin of funds.

## TASK
Trace the chain of ownership/origin for this source of wealth BACKWARD until you reach a "terminal" source.
A terminal source is one that cannot be traced further (e.g., employment earnings, business founding, lottery win).

## SOURCE TO TRACE
Type: {source_type}
Description: {source_description}

## FULL NARRATIVE
{narrative}

## INSTRUCTIONS
1. Start with the immediate source
2. Ask: "Where did THIS come from?"
3. Keep tracing until you reach a terminal source
4. Identify any gaps in the chain

## OUTPUT FORMAT (JSON)
```json
{{
  "chain": [
    {{
      "level": 1,
      "holder": "Current/recent holder",
      "source_type": "Type at this level",
      "description": "How they obtained it",
      "date": "When (if known)"
    }},
    {{
      "level": 2,
      "holder": "Previous holder",
      "source_type": "Type at this level",
      "description": "How they obtained it",
      "date": "When (if known)"
    }}
  ],
  "terminal_source": {{
    "type": "The ultimate origin type",
    "description": "Description of terminal source",
    "holder": "Original wealth creator"
  }},
  "chain_complete": true/false,
  "gaps_identified": ["List of missing information in the chain"],
  "confidence": 0.0 to 1.0
}}
```""")
    
    chain = prompt | llm
    response = chain.invoke({
        "source_type": source_type,
        "source_description": source_description,
        "narrative": narrative,
    })
    
    # Parse response
    import json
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
        logger.error(f"Chain resolver parse error: {e}")
        return {
            "chain": [],
            "terminal_source": None,
            "chain_complete": False,
            "gaps_identified": [f"Parse error: {str(e)}"],
            "confidence": 0.0,
        }


# =============================================================================
# Follow-up Question Generator Tool
# =============================================================================

@tool
def generate_followup_questions(
    source_type: str,
    missing_fields: list[str],
    low_confidence_fields: list[str],
    context: str,
) -> list[str]:
    """
    Generate intelligent follow-up questions for missing or unclear information.
    
    Use this tool when extraction is incomplete or confidence is low.
    
    Args:
        source_type: Type of SOW being extracted
        missing_fields: List of field names that are missing
        low_confidence_fields: List of fields with low confidence
        context: Brief context about what was extracted
        
    Returns:
        List of targeted follow-up questions
    """
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_model,
        temperature=0.3,  # Slightly higher for creative questions
        api_key=settings.openai_api_key,
    )
    
    prompt = ChatPromptTemplate.from_template("""You are a compliance analyst preparing follow-up questions.

## CONTEXT
Source Type: {source_type}
What we extracted: {context}

## MISSING FIELDS
{missing_fields}

## LOW CONFIDENCE FIELDS
{low_confidence_fields}

## TASK
Generate 2-5 clear, specific follow-up questions that would help complete the extraction.
Questions should be:
- Direct and easy to understand
- Specific enough to get useful answers
- Prioritized by importance for compliance

## OUTPUT FORMAT (JSON)
```json
{{
  "questions": [
    "Question 1 (most important)",
    "Question 2",
    "Question 3"
  ]
}}
```""")
    
    chain = prompt | llm
    response = chain.invoke({
        "source_type": source_type,
        "missing_fields": ", ".join(missing_fields) if missing_fields else "None",
        "low_confidence_fields": ", ".join(low_confidence_fields) if low_confidence_fields else "None",
        "context": context,
    })
    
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
        return data.get("questions", [])
    except Exception as e:
        logger.error(f"Follow-up generator parse error: {e}")
        # Fallback to generic questions
        return [
            f"Can you provide more details about the {source_type.replace('_', ' ')}?",
            "What is the approximate amount or value involved?",
            "When did this occur?",
        ]


# =============================================================================
# Re-extraction Tool
# =============================================================================

@tool
def re_extract_with_focus(
    narrative: str,
    source_type: str,
    focus_fields: list[str],
    previous_extraction: dict[str, Any],
) -> dict[str, Any]:
    """
    Re-extract specific fields with a focused prompt for better accuracy.
    
    Use this tool when initial extraction has low confidence for specific fields.
    
    Args:
        narrative: The narrative text
        source_type: Type of SOW being extracted
        focus_fields: Fields to focus on in re-extraction
        previous_extraction: What was previously extracted
        
    Returns:
        Improved extraction for the focus fields
    """
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_model,
        temperature=0.0,  # Lower temperature for more precise extraction
        api_key=settings.openai_api_key,
    )
    
    prompt = ChatPromptTemplate.from_template("""You are a compliance analyst performing a FOCUSED re-extraction.

## CONTEXT
Previous extraction attempt found these fields with LOW CONFIDENCE.
Your task is to carefully re-read the narrative and extract ONLY these specific fields.

## SOURCE TYPE
{source_type}

## FIELDS TO FOCUS ON
{focus_fields}

## PREVIOUS EXTRACTION (for context)
{previous_extraction}

## NARRATIVE
{narrative}

## INSTRUCTIONS
1. Read the narrative carefully, word by word
2. For each focus field, find ALL possible mentions
3. Use exact quotes where possible
4. If truly not present, mark as null with explanation

## OUTPUT FORMAT (JSON)
```json
{{
  "focused_extraction": {{
    "field_name": {{
      "value": "extracted value or null",
      "evidence": "exact quote from narrative",
      "confidence": 0.0 to 1.0,
      "notes": "any clarifying notes"
    }}
  }},
  "still_missing": ["fields that are truly not in the narrative"],
  "overall_improvement": "summary of what was improved"
}}
```""")
    
    chain = prompt | llm
    response = chain.invoke({
        "source_type": source_type,
        "focus_fields": ", ".join(focus_fields),
        "previous_extraction": str(previous_extraction),
        "narrative": narrative,
    })
    
    import json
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
        logger.error(f"Re-extraction parse error: {e}")
        return {
            "focused_extraction": {},
            "still_missing": focus_fields,
            "overall_improvement": f"Re-extraction failed: {str(e)}",
        }


# =============================================================================
# Tools List for Agent Binding
# =============================================================================

EXTRACTION_TOOLS = [
    resolve_chain,
    generate_followup_questions,
    re_extract_with_focus,
]
