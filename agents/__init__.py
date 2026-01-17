"""
Agents Package - LangChain-based agentic extraction system.

This package provides an agentic architecture for SOW extraction:
- SOWReasoningAgent: Knowledge Base driven reasoning agent (PREFERRED)
- ExtractionOrchestrator: Legacy parallel agent coordinator
- SOW Type Agents: Specialized agents for each SOW type

Architecture (New - KB-Driven):
    Narrative → SOWReasoningAgent → KB Validation → Output
                      ↓
              Knowledge Base (sow_requirements.json)
"""

# New KB-driven reasoning agent (PREFERRED)
from agents.reasoning_agent import (
    SOWReasoningAgent,
    get_reasoning_agent,
    extract_sow,
)

# Legacy orchestrator (for backward compatibility)
from agents.orchestrator import ExtractionOrchestrator
from agents.base_agent import BaseSOWAgent, ExtractionResult
from agents.state import ExtractionState, AgentState, SourceExtractionState
from agents.sow_agents import (
    AGENT_REGISTRY,
    get_agent_for_type,
    EmploymentIncomeAgent,
    BusinessIncomeAgent,
    BusinessDividendsAgent,
    SaleOfBusinessAgent,
    SaleOfAssetAgent,
    SaleOfPropertyAgent,
    InheritanceAgent,
    GiftAgent,
    DivorceSettlementAgent,
    LotteryWinningsAgent,
    InsurancePayoutAgent,
)
from agents.tools import (
    resolve_chain,
    generate_followup_questions,
    re_extract_with_focus,
    EXTRACTION_TOOLS,
)

__all__ = [
    # KB-Driven Reasoning Agent (PREFERRED)
    "SOWReasoningAgent",
    "get_reasoning_agent",
    "extract_sow",
    # Legacy Orchestrator
    "ExtractionOrchestrator",
    # Base classes
    "BaseSOWAgent",
    "ExtractionResult",
    # State
    "ExtractionState",
    "AgentState",
    "SourceExtractionState",
    # Agent registry
    "AGENT_REGISTRY",
    "get_agent_for_type",
    # Specialized agents
    "EmploymentIncomeAgent",
    "BusinessIncomeAgent",
    "BusinessDividendsAgent",
    "SaleOfBusinessAgent",
    "SaleOfAssetAgent",
    "SaleOfPropertyAgent",
    "InheritanceAgent",
    "GiftAgent",
    "DivorceSettlementAgent",
    "LotteryWinningsAgent",
    "InsurancePayoutAgent",
    # Tools
    "resolve_chain",
    "generate_followup_questions",
    "re_extract_with_focus",
    "EXTRACTION_TOOLS",
]
