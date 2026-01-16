"""
Agents Package - Knowledge-Base Driven Agentic SOW Extraction.

This package provides an agentic architecture for SOW extraction:
- SOWReasoningAgent: Knowledge Base driven reasoning agent

Architecture:
    Narrative → SOWReasoningAgent → KB Validation → Output
                      ↓
              Knowledge Base (sow_requirements.json)
"""

from agents.reasoning_agent import (
    SOWReasoningAgent,
    get_reasoning_agent,
    extract_sow,
)
from agents.state import ExtractionState, AgentState, SourceExtractionState
from agents.tools import (
    resolve_chain,
    generate_followup_questions,
    re_extract_with_focus,
    EXTRACTION_TOOLS,
)

__all__ = [
    # KB-Driven Reasoning Agent
    "SOWReasoningAgent",
    "get_reasoning_agent",
    "extract_sow",
    # State
    "ExtractionState",
    "AgentState",
    "SourceExtractionState",
    # Tools
    "resolve_chain",
    "generate_followup_questions",
    "re_extract_with_focus",
    "EXTRACTION_TOOLS",
]
