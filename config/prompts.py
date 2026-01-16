"""
LLM Prompt Templates.

This module contains all prompt templates used for GPT-4.1 extraction.
Prompts are designed for:
- Accurate SOW type identification
- Field extraction with confidence scoring
- Source chain resolution (inheritance, gifts)
- Missing field detection

Prompt Engineering Strategy:
1. Clear role definition (compliance analyst)
2. Structured output format (JSON)
3. Explicit field requirements per SOW type loaded from knowledge_base
4. Chain-of-thought reasoning for complex cases
5. Confidence scoring instructions
"""

import json
from pathlib import Path
from typing import Any

# Load SOW requirements from knowledge base
_KNOWLEDGE_BASE_DIR = Path(__file__).parent.parent / "knowledge_base"
_SOW_REQUIREMENTS_PATH = _KNOWLEDGE_BASE_DIR / "sow_requirements.json"

def _load_sow_requirements() -> dict[str, Any]:
    """Load the SOW requirements from the knowledge base."""
    try:
        with open(_SOW_REQUIREMENTS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        # Fallback if file doesn't exist (for testing)
        return {"source_of_wealth_types": {}}

SOW_REQUIREMENTS = _load_sow_requirements()


def get_field_requirements_text(sow_type: str) -> str:
    """
    Generate a formatted text describing required fields for a SOW type.
    
    Args:
        sow_type: The SOW type (e.g., "employment_income")
        
    Returns:
        Formatted text listing all required fields with descriptions and examples
    """
    sow_types = SOW_REQUIREMENTS.get("source_of_wealth_types", {})
    type_info = sow_types.get(sow_type, {})
    
    if not type_info:
        return f"## {sow_type}\nNo field requirements found."
    
    required_fields = type_info.get("required_fields", {})
    display_name = type_info.get("display_name", sow_type)
    description = type_info.get("description", "")
    
    lines = [
        f"### {display_name}",
        f"{description}",
        "",
        "**Required Fields:**",
    ]
    
    for field_name, field_info in required_fields.items():
        field_desc = field_info.get("description", "")
        examples = field_info.get("examples", [])
        
        lines.append(f"- **{field_name}**: {field_desc}")
        if examples:
            examples_str = ", ".join([f'"{ex}"' for ex in examples[:3]])
            lines.append(f"  Examples: {examples_str}")
    
    return "\n".join(lines)


def get_all_field_requirements_text() -> str:
    """
    Generate formatted text for all SOW type field requirements.
    
    Returns:
        Complete field requirements for all 11 SOW types
    """
    sow_types = SOW_REQUIREMENTS.get("source_of_wealth_types", {})
    
    sections = []
    for sow_type in sow_types.keys():
        sections.append(get_field_requirements_text(sow_type))
    
    return "\n\n".join(sections)

# =============================================================================
# System Prompt
# =============================================================================

SYSTEM_PROMPT = """You are an expert compliance analyst specializing in Source of Wealth (SOW) extraction for KYC/AML purposes in wealth management.

Your task is to extract structured information from client narratives about their sources of wealth. You must:

1. IDENTIFY all sources of wealth mentioned in the narrative
2. EXTRACT all available information for each source
3. DETERMINE which required fields are missing
4. CALCULATE completeness scores
5. GENERATE follow-up questions for missing information
6. ASSESS confidence for each extracted field

CRITICAL RULES:
- NEVER hallucinate or invent information not present in the text
- If information is not stated, mark the field as null and add to missing_fields
- Distinguish between "not stated" (missing) and "not applicable" (N/A)
- For dates, extract in the format provided or use ISO format where possible
- For monetary values, extract the number and note the currency separately
- For percentages, extract as a number (e.g., 25 for 25%)

SOURCE OF WEALTH TYPES (11 total):
1. employment_income - Salary/wages from employment
2. business_income - Income from business ownership
3. business_dividends - Dividend payments from shareholdings
4. sale_of_business - Proceeds from selling a business
5. sale_of_asset - Proceeds from selling non-property assets
6. sale_of_property - Proceeds from real estate sales
7. inheritance - Assets received from deceased
8. gift - Assets received as gifts
9. divorce_settlement - Assets from divorce proceedings
10. lottery_winnings - Lottery or gambling winnings
11. insurance_payout - Insurance claim payments

OUTPUT FORMAT: Always respond with valid JSON matching the specified schema."""


# =============================================================================
# Main Extraction Prompt
# =============================================================================

EXTRACTION_PROMPT = """Analyze the following Source of Wealth narrative and extract all structured information.

## NARRATIVE:
{narrative}

## REQUIRED OUTPUT SCHEMA:
```json
{{
  "metadata": {{
    "case_id": "{case_id}",
    "account_holder": {{
      "name": "extracted name",
      "type": "individual or joint"
    }},
    "total_stated_net_worth": null or number,
    "currency": "GBP or detected currency"
  }},
  "sources_of_wealth": [
    {{
      "source_type": "one of 11 SOW types",
      "source_id": "SOW_001, SOW_002, etc.",
      "description": "brief description",
      "attributed_to": "person name (for joint accounts)",
      "extracted_fields": {{
        // All fields for this SOW type
      }},
      "missing_fields": [
        {{
          "field_name": "field that is missing",
          "reason": "why it's missing"
        }}
      ],
      "completeness_score": 0.0 to 1.0,
      "field_confidences": {{
        // Per-field confidence scores (each between 0.0 and 1.0)
      }}
    }}
  ],
  "summary": {{
    "total_sources_identified": number,
    "fully_complete_sources": number,
    "sources_with_missing_fields": number,
    "overall_completeness_score": 0.0 to 1.0 (decimal between 0 and 1, NOT percentage)
  }},
  "recommended_follow_up_questions": [
    "Question to gather missing information"
  ]
}}
```

## REQUIRED FIELDS BY SOW TYPE:

{get_all_field_requirements_text()}

## INSTRUCTIONS:
1. Read the narrative carefully
2. Identify ALL sources of wealth mentioned
3. For each source, extract all available fields
4. Calculate completeness_score as a decimal between 0.0 and 1.0 (e.g., 0.75 for 75% complete, NOT 75 or 3.75 out of 5)
   - Formula: completeness_score = (number_of_filled_fields / total_required_fields)
   - Example: If 6 out of 8 fields are filled, completeness_score = 0.75
5. List missing_fields with reasons
6. Generate specific follow-up questions
7. For inheritance/gift, trace the source chain if mentioned

## KEY CONSIDERATIONS:

### Source Chains (CRITICAL)
Some sources require tracing back the original source of funds:
- **Inheritance**: MUST explain how the deceased accumulated their wealth (check original_source_of_deceased_wealth field)
- **Gift**: MUST explain the donor's source of wealth (check donor_source_of_wealth field)
- **Divorce**: May need to understand former spouse's wealth origin

### Nested Sources
Some sources can generate ongoing income:
- Inherited business → Ongoing dividends
- Divorce settlement → Property purchase → Property sale

### Deduplication
Same entity may appear multiple times:
- Business income (salary) + Business dividends from same company
- Multiple properties in a portfolio

CRITICAL: completeness_score MUST be between 0.0 and 1.0 (decimal format, not percentage or out-of-5 rating)

Respond with ONLY the JSON output, no additional text."""


# =============================================================================
# Field Extraction Prompt (for targeted extraction)
# =============================================================================

FIELD_EXTRACTION_PROMPT = """Extract the value for the field "{field_name}" from the following text.

## TEXT:
{text}

## SOW TYPE: {sow_type}

## FIELD DESCRIPTION:
{field_description}

## INSTRUCTIONS:
1. Find the most relevant information for this field
2. Extract the value exactly as stated (do not infer or guess)
3. Provide a confidence score (0.0-1.0) based on clarity
4. Quote the evidence from the text
5. If not found, return null

## OUTPUT FORMAT:
```json
{{
  "field_name": "{field_name}",
  "value": "extracted value or null",
  "confidence_score": 0.0 to 1.0,
  "confidence_level": "high/medium/low/uncertain",
  "evidence": "quote from text",
  "reasoning": "explanation of extraction"
}}
```

Respond with ONLY the JSON output."""


# =============================================================================
# Chain Resolution Prompt (for inheritance and gifts)
# =============================================================================

CHAIN_RESOLUTION_PROMPT = """Analyze the source chain for this {source_type} to trace the original source of wealth.

## NARRATIVE:
{narrative}

## IDENTIFIED SOURCE:
{source_json}

## INSTRUCTIONS:
For inheritance, trace: deceased's wealth → how they acquired it → any prior sources
For gifts, trace: donor's wealth → how they acquired it → any prior sources

Identify:
1. The immediate source (donor/deceased)
2. How they acquired their wealth
3. Any deeper chains (e.g., donor received from inheritance)
4. Compliance flags for unclear chains

## OUTPUT FORMAT:
```json
{{
  "source_id": "{source_id}",
  "chain_depth": number,
  "chain_analysis": [
    {{
      "level": 1,
      "person": "name",
      "relationship": "relationship to client",
      "source_of_their_wealth": "description",
      "confidence": 0.0 to 1.0
    }}
  ],
  "chain_complete": true/false,
  "gaps_in_chain": ["list of missing information"],
  "compliance_flags": ["any red flags"]
}}
```

Respond with ONLY the JSON output."""


# =============================================================================
# Confidence Scoring Prompt
# =============================================================================

CONFIDENCE_PROMPT = """Assess the confidence level for each extracted field.

## EXTRACTED DATA:
{extracted_json}

## ORIGINAL TEXT:
{text}

## CONFIDENCE CRITERIA:
- HIGH (0.8-1.0): Explicit, clear statement in text
- MEDIUM (0.5-0.79): Inferred from context, partial information
- LOW (0.2-0.49): Ambiguous, multiple interpretations
- UNCERTAIN (0.0-0.19): Speculative, very unclear

## OUTPUT FORMAT:
```json
{{
  "source_id": "{source_id}",
  "field_confidences": [
    {{
      "field_name": "field",
      "value": "extracted value",
      "confidence_score": 0.0 to 1.0,
      "confidence_level": "high/medium/low/uncertain",
      "evidence": "supporting text",
      "reasoning": "why this confidence level"
    }}
  ],
  "overall_source_confidence": 0.0 to 1.0
}}
```

Respond with ONLY the JSON output."""


# =============================================================================
# Helper Functions
# =============================================================================

def get_extraction_prompt(
    narrative: str,
    case_id: str = "UNKNOWN",
) -> str:
    """
    Generate the main extraction prompt with the narrative inserted.
    
    Args:
        narrative: The SOW narrative text
        case_id: Case identifier
        
    Returns:
        Formatted extraction prompt
    """
    return EXTRACTION_PROMPT.format(
        narrative=narrative,
        case_id=case_id,
    )


def get_field_prompt(
    field_name: str,
    text: str,
    sow_type: str,
    field_description: str = "",
) -> str:
    """
    Generate a field-specific extraction prompt.
    
    Args:
        field_name: Name of the field to extract
        text: Text to extract from
        sow_type: Type of SOW
        field_description: Description of what the field should contain
        
    Returns:
        Formatted field extraction prompt
    """
    return FIELD_EXTRACTION_PROMPT.format(
        field_name=field_name,
        text=text,
        sow_type=sow_type,
        field_description=field_description,
    )


def get_chain_prompt(
    source_type: str,
    narrative: str,
    source_json: str,
    source_id: str,
) -> str:
    """
    Generate a source chain resolution prompt.
    
    Args:
        source_type: Type of source (inheritance or gift)
        narrative: Original narrative text
        source_json: JSON of the extracted source
        source_id: ID of the source
        
    Returns:
        Formatted chain resolution prompt
    """
    return CHAIN_RESOLUTION_PROMPT.format(
        source_type=source_type,
        narrative=narrative,
        source_json=source_json,
        source_id=source_id,
    )


def get_confidence_prompt(
    extracted_json: str,
    text: str,
    source_id: str,
) -> str:
    """
    Generate a confidence scoring prompt.
    
    Args:
        extracted_json: JSON of extracted data
        text: Original text
        source_id: ID of the source
        
    Returns:
        Formatted confidence prompt
    """
    return CONFIDENCE_PROMPT.format(
        extracted_json=extracted_json,
        text=text,
        source_id=source_id,
    )


# =============================================================================
# SOW Type Field Descriptions (for targeted extraction)
# =============================================================================

FIELD_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "employment_income": {
        "employer_name": "Name of the company or organization where the person is employed",
        "job_title": "Job title, position, or role held at the employer",
        "employment_start_date": "Date when employment began",
        "employment_end_date": "Date when employment ended, or 'present' if still employed",
        "annual_compensation": "Annual salary, wages, or total compensation amount",
        "country_of_employment": "Country where the employment is based",
    },
    "business_income": {
        "business_name": "Name of the business entity",
        "nature_of_business": "Industry, sector, or type of business operations",
        "ownership_percentage": "Percentage of ownership in the business",
        "annual_income_from_business": "Annual income or profits derived from the business",
        "ownership_start_date": "Date when ownership began",
        "how_business_acquired": "How the business ownership was obtained (founded, purchased, inherited, etc.)",
    },
    "inheritance": {
        "deceased_name": "Name of the person who passed away",
        "relationship_to_deceased": "Relationship to the deceased (parent, spouse, grandparent, etc.)",
        "date_of_death": "Date when the deceased passed away",
        "amount_inherited": "Total value of the inheritance received",
        "nature_of_inherited_assets": "Description of what was inherited (cash, property, business, etc.)",
        "original_source_of_deceased_wealth": "How the deceased originally accumulated their wealth",
    },
    "gift": {
        "donor_name": "Name of the person who gave the gift",
        "relationship_to_donor": "Relationship to the donor",
        "gift_date": "Date when the gift was received",
        "gift_value": "Value of the gift",
        "donor_source_of_wealth": "How the donor accumulated their wealth",
        "reason_for_gift": "Reason or occasion for the gift",
    },
    # Add other SOW types as needed...
}


def get_field_description(sow_type: str, field_name: str) -> str:
    """
    Get the description for a specific field.
    
    Args:
        sow_type: Type of SOW
        field_name: Name of the field
        
    Returns:
        Field description or empty string if not found
    """
    return FIELD_DESCRIPTIONS.get(sow_type, {}).get(field_name, "")
