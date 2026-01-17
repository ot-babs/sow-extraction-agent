"""
Config Package - Application configuration and prompt templates.

This package manages:
- Environment variables and API configuration
- LLM prompt templates for SOW extraction
- Application settings and constants
"""

from config.settings import Settings, get_settings
from config.prompts import (
    SYSTEM_PROMPT,
    EXTRACTION_PROMPT,
    FIELD_EXTRACTION_PROMPT,
    CHAIN_RESOLUTION_PROMPT,
    CONFIDENCE_PROMPT,
    get_extraction_prompt,
    get_field_prompt,
)

__all__ = [
    "Settings",
    "get_settings",
    "SYSTEM_PROMPT",
    "EXTRACTION_PROMPT",
    "FIELD_EXTRACTION_PROMPT",
    "CHAIN_RESOLUTION_PROMPT",
    "CONFIDENCE_PROMPT",
    "get_extraction_prompt",
    "get_field_prompt",
]
