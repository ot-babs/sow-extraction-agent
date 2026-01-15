"""
Agent State Definitions.

Defines the state objects that flow through the agent graph.
Uses TypedDict for LangGraph compatibility.
"""

from typing import Any, Optional
from typing_extensions import TypedDict

from models import ExtractionOutput, SourceOfWealth


class SourceExtractionState(TypedDict, total=False):
    """State for individual source extraction."""
    
    source_type: str
    narrative_segment: str
    extracted_data: dict[str, Any]
    confidence_scores: dict[str, float]
    missing_fields: list[str]
    chain_analysis: Optional[dict[str, Any]]
    needs_followup: bool
    followup_questions: list[str]
    extraction_attempts: int


class AgentState(TypedDict, total=False):
    """State for a single SOW extraction agent."""
    
    agent_id: str
    source_type: str
    narrative: str
    
    # Extraction results
    extracted_source: Optional[SourceOfWealth]
    raw_extraction: dict[str, Any]
    
    # Chain of thought reasoning
    reasoning_steps: list[str]
    origin_trace: list[dict[str, Any]]
    
    # Quality metrics
    confidence_score: float
    completeness_score: float
    
    # Agent decisions
    action_taken: str
    needs_reextraction: bool
    needs_chain_resolution: bool
    
    # Follow-up
    followup_questions: list[str]
    
    # Errors
    error: Optional[str]


class ExtractionState(TypedDict, total=False):
    """
    Main state object for the extraction orchestrator.
    
    This flows through the LangGraph and accumulates results
    from all parallel SOW agents.
    """
    
    # Input
    case_id: str
    narrative: str
    
    # Initial analysis
    identified_sources: list[dict[str, str]]  # [{type, description, segment}]
    total_sources_found: int
    
    # Parallel extraction results
    agent_states: list[AgentState]
    completed_extractions: list[SourceOfWealth]
    
    # Aggregated results
    final_output: Optional[ExtractionOutput]
    
    # Quality metrics
    overall_confidence: float
    overall_completeness: float
    sources_needing_review: list[str]
    
    # Follow-up questions (aggregated)
    all_followup_questions: list[str]
    
    # Metadata
    extraction_timestamp: str
    total_llm_calls: int
    
    # Error handling
    errors: list[str]
