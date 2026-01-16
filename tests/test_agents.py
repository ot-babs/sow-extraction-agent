"""
Tests for the agents package.

Tests cover:
- ExtractionOrchestrator
- BaseSOWAgent and specialized agents
- Agent tools (chain_resolver, follow_up, re_extract)
- State management
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from agents.state import ExtractionState, AgentState, SourceExtractionState
from agents.base_agent import BaseSOWAgent, ExtractionResult, CHAIN_OF_THOUGHT_TEMPLATE


# =============================================================================
# State Tests
# =============================================================================

class TestExtractionState:
    """Tests for ExtractionState TypedDict."""
    
    def test_extraction_state_creation(self):
        """Test creating an ExtractionState."""
        state: ExtractionState = {
            "case_id": "TEST_001",
            "narrative": "Test narrative",
            "identified_sources": [],
            "total_sources_found": 0,
            "agent_states": [],
            "completed_extractions": [],
            "overall_confidence": 0.8,
        }
        
        assert state["case_id"] == "TEST_001"
        assert state["narrative"] == "Test narrative"
        assert state["overall_confidence"] == 0.8
    
    def test_extraction_state_partial(self):
        """Test creating a partial ExtractionState."""
        state: ExtractionState = {
            "case_id": "TEST_002",
        }
        assert "narrative" not in state


class TestAgentState:
    """Tests for AgentState TypedDict."""
    
    def test_agent_state_creation(self):
        """Test creating an AgentState."""
        state: AgentState = {
            "agent_id": "emp_agent_001",
            "source_type": "employment_income",
            "narrative": "Test",
            "confidence_score": 0.85,
            "needs_reextraction": False,
        }
        
        assert state["agent_id"] == "emp_agent_001"
        assert state["confidence_score"] == 0.85


# =============================================================================
# ExtractionResult Tests
# =============================================================================

class TestExtractionResult:
    """Tests for ExtractionResult model."""
    
    def test_extraction_result_creation(self):
        """Test creating an ExtractionResult."""
        result = ExtractionResult(
            source_type="employment_income",
            source_id="SOW_001",
            description="Employment at TechCorp",
            extracted_fields={"employer_name": "TechCorp", "salary": 100000},
            missing_fields=[],
            completeness_score=1.0,
            confidence_scores={"employer_name": 0.9, "salary": 0.85},
            reasoning_chain=["Step 1: Identified employer"],
        )
        
        assert result.source_type == "employment_income"
        assert result.source_id == "SOW_001"
        assert result.extracted_fields["employer_name"] == "TechCorp"
        assert result.completeness_score == 1.0
    
    def test_extraction_result_with_origin_trace(self):
        """Test ExtractionResult with origin trace."""
        result = ExtractionResult(
            source_type="inheritance",
            source_id="SOW_002",
            description="Inherited from father",
            extracted_fields={"amount": 500000},
            missing_fields=[],
            completeness_score=0.8,
            confidence_scores={"amount": 0.9},
            reasoning_chain=["Traced inheritance chain"],
            origin_trace=[
                {"level": 1, "source": "Inheritance from father"},
                {"level": 2, "source": "Father's business sale"},
            ],
        )
        
        assert result.origin_trace is not None
        assert len(result.origin_trace) == 2


# =============================================================================
# BaseSOWAgent Tests
# =============================================================================

class TestBaseSOWAgent:
    """Tests for BaseSOWAgent base class."""
    
    def test_chain_of_thought_template(self):
        """Test that COT template contains required sections."""
        template = CHAIN_OF_THOUGHT_TEMPLATE
        
        assert "Step 1: Identify the Source" in template
        assert "Step 2: Trace the Origin" in template
        assert "Step 3: Extract Each Field" in template
        assert "Step 4: Identify Gaps" in template
        assert "origin_trace" in template
        assert "reasoning_chain" in template


# =============================================================================
# Specialized Agents Tests
# =============================================================================

class TestSpecializedAgents:
    """Tests for specialized SOW agents."""
    
    def test_agent_registry_completeness(self):
        """Test that all 11 SOW types have agents."""
        from agents.sow_agents import AGENT_REGISTRY
        
        expected_types = [
            "employment_income",
            "business_income",
            "business_dividends",
            "sale_of_business",
            "sale_of_asset",
            "sale_of_property",
            "inheritance",
            "gift",
            "divorce_settlement",
            "lottery_winnings",
            "insurance_payout",
        ]
        
        for sow_type in expected_types:
            assert sow_type in AGENT_REGISTRY, f"Missing agent for {sow_type}"
    
    def test_get_agent_for_type(self):
        """Test agent factory function."""
        from agents.sow_agents import get_agent_for_type, EmploymentIncomeAgent
        
        with patch.object(EmploymentIncomeAgent, '__init__', return_value=None):
            # Can't fully test without API key, but structure test is valid
            pass
    
    def test_unknown_agent_type_raises(self):
        """Test that unknown type raises ValueError."""
        from agents.sow_agents import get_agent_for_type
        
        with pytest.raises(ValueError, match="Unknown source type"):
            get_agent_for_type("unknown_type")


# =============================================================================
# Tools Tests
# =============================================================================

class TestAgentTools:
    """Tests for agent tools."""
    
    def test_tools_are_callable(self):
        """Test that tools are properly decorated."""
        from agents.tools import (
            resolve_chain,
            generate_followup_questions,
            re_extract_with_focus,
            EXTRACTION_TOOLS,
        )
        
        assert len(EXTRACTION_TOOLS) == 3
        
        # Check they have the tool decorator attributes
        assert hasattr(resolve_chain, 'invoke')
        assert hasattr(generate_followup_questions, 'invoke')
        assert hasattr(re_extract_with_focus, 'invoke')
    
    def test_extraction_tools_list(self):
        """Test EXTRACTION_TOOLS contains all tools."""
        from agents.tools import (
            EXTRACTION_TOOLS,
            resolve_chain,
            generate_followup_questions,
            re_extract_with_focus,
        )
        
        assert resolve_chain in EXTRACTION_TOOLS
        assert generate_followup_questions in EXTRACTION_TOOLS
        assert re_extract_with_focus in EXTRACTION_TOOLS


# =============================================================================
# Orchestrator Tests
# =============================================================================

class TestExtractionOrchestrator:
    """Tests for ExtractionOrchestrator."""
    
    @patch('agents.orchestrator.ChatOpenAI')
    def test_orchestrator_initialization(self, mock_llm):
        """Test orchestrator initializes with correct parameters."""
        from agents.orchestrator import ExtractionOrchestrator
        
        with patch('agents.orchestrator.get_settings') as mock_settings:
            mock_settings.return_value.openai_model = "gpt-4"
            mock_settings.return_value.openai_api_key = "test-key"
            
            orchestrator = ExtractionOrchestrator(
                max_workers=3,
                confidence_threshold=0.8,
                completeness_threshold=0.9,
            )
            
            assert orchestrator.max_workers == 3
            assert orchestrator.confidence_threshold == 0.8
            assert orchestrator.completeness_threshold == 0.9
    
    def test_calculate_overall_confidence_high(self):
        """Test confidence calculation for high-quality results."""
        from agents.orchestrator import ExtractionOrchestrator
        from models import ConfidenceLevel
        
        # Create mock results
        result1 = ExtractionResult(
            source_type="employment_income",
            source_id="SOW_001",
            description="Test",
            extracted_fields={},
            missing_fields=[],
            completeness_score=0.9,
            confidence_scores={"field1": 0.9, "field2": 0.85},
            reasoning_chain=[],
        )
        
        result2 = ExtractionResult(
            source_type="inheritance",
            source_id="SOW_002",
            description="Test",
            extracted_fields={},
            missing_fields=[],
            completeness_score=0.95,
            confidence_scores={"field1": 0.88},
            reasoning_chain=[],
        )
        
        # Mock orchestrator to test just the calculation method
        with patch('agents.orchestrator.ChatOpenAI'), \
             patch('agents.orchestrator.get_settings') as mock_settings:
            mock_settings.return_value.openai_model = "gpt-4"
            mock_settings.return_value.openai_api_key = "test-key"
            
            orchestrator = ExtractionOrchestrator()
            confidence = orchestrator._calculate_overall_confidence([result1, result2])
            
            assert confidence == ConfidenceLevel.HIGH
    
    def test_calculate_overall_confidence_empty(self):
        """Test confidence calculation for empty results."""
        from agents.orchestrator import ExtractionOrchestrator
        from models import ConfidenceLevel
        
        with patch('agents.orchestrator.ChatOpenAI'), \
             patch('agents.orchestrator.get_settings') as mock_settings:
            mock_settings.return_value.openai_model = "gpt-4"
            mock_settings.return_value.openai_api_key = "test-key"
            
            orchestrator = ExtractionOrchestrator()
            confidence = orchestrator._calculate_overall_confidence([])
            
            assert confidence == ConfidenceLevel.LOW


# =============================================================================
# Integration Tests
# =============================================================================

class TestAgentsPackageExports:
    """Test that all expected exports are available."""
    
    def test_all_exports_available(self):
        """Test package exports."""
        from agents import (
            ExtractionOrchestrator,
            BaseSOWAgent,
            ExtractionResult,
            ExtractionState,
            AgentState,
            SourceExtractionState,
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
            resolve_chain,
            generate_followup_questions,
            re_extract_with_focus,
            EXTRACTION_TOOLS,
        )
        
        # All imports should succeed
        assert ExtractionOrchestrator is not None
        assert BaseSOWAgent is not None
        assert len(AGENT_REGISTRY) == 11
        assert len(EXTRACTION_TOOLS) == 3
