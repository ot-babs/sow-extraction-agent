"""
Agents Package - LangChain-based agentic extraction system.

This package provides an agentic architecture for SOW extraction:
- ExtractionOrchestrator: Main agent that coordinates extraction
- SOW Type Agents: Specialized agents for each SOW type (run in parallel)
- Tools: Chain resolver, follow-up questions, re-extraction

Architecture:
    Narrative → Orchestrator → [Parallel SOW Agents] → Aggregator → Output
                    ↓
              Tools (chain_resolver, follow_up, re_extract)
"""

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
    # Orchestrator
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
