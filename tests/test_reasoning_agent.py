"""
Tests for SOW Reasoning Agent.

Tests the agentic extraction against training data to validate:
1. Source type identification accuracy
2. Field extraction accuracy
3. Metadata extraction (account holder, net worth, currency)
4. Completeness scoring

The training data serves as our ground truth for model improvement.
"""

import json
import pytest
from pathlib import Path
from typing import Any

from agents.reasoning_agent import SOWReasoningAgent
from models.kb_models import AgentExtractionResult, ExtractedSource, get_kb
from extractor.document_parser import DocumentParser


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture(scope="module")
def agent() -> SOWReasoningAgent:
    """Create a reasoning agent instance (shared across tests in module)."""
    return SOWReasoningAgent()


@pytest.fixture(scope="module")
def parser() -> DocumentParser:
    """Create a document parser instance."""
    return DocumentParser()


@pytest.fixture
def project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).parent.parent


def load_case(case_path: Path) -> dict[str, Any]:
    """Load a test case with narrative and expected output."""
    expected_path = case_path / "expected_output.json"
    narrative_path = case_path / "input_narrative.docx"
    
    with open(expected_path) as f:
        expected = json.load(f)
    
    return {
        "case_id": case_path.name,
        "expected": expected,
        "narrative_path": narrative_path,
    }


# =============================================================================
# Knowledge Base Tests
# =============================================================================

class TestKnowledgeBase:
    """Test that knowledge base is properly loaded."""
    
    def test_kb_loads_all_sow_types(self):
        """Verify all 11 SOW types are loaded from KB."""
        kb = get_kb()
        sow_types = kb.get_all_sow_types()
        
        assert len(sow_types) == 11
        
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
            assert sow_type in sow_types, f"Missing SOW type: {sow_type}"
    
    def test_kb_has_required_fields_for_each_type(self):
        """Verify each SOW type has required fields defined."""
        kb = get_kb()
        
        for sow_type in kb.get_all_sow_types():
            fields = kb.get_field_names(sow_type)
            assert len(fields) > 0, f"No fields defined for {sow_type}"
    
    def test_employment_income_has_expected_fields(self):
        """Verify employment_income has the correct required fields."""
        kb = get_kb()
        fields = kb.get_field_names("employment_income")
        
        expected_fields = [
            "employer_name",
            "job_title",
            "employment_start_date",
            "employment_end_date",
            "annual_compensation",
            "country_of_employment",
        ]
        
        for field in expected_fields:
            assert field in fields, f"Missing field: {field}"


# =============================================================================
# Metadata Extraction Tests
# =============================================================================

class TestMetadataExtraction:
    """Test metadata extraction (account holder, net worth, currency)."""
    
    @pytest.mark.parametrize("case_name,expected_holder,expected_type", [
        ("case_01_employment_simple", "James Richardson", "individual"),
        ("case_02_property_sale", "Catherine Moore", "individual"),
    ])
    def test_account_holder_extraction(
        self, 
        case_name: str, 
        expected_holder: str, 
        expected_type: str,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that account holder name and type are correctly extracted."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        assert result.account_holder["name"] == expected_holder
        assert result.account_holder["type"] == expected_type
    
    @pytest.mark.parametrize("case_name,expected_net_worth,expected_currency", [
        ("case_01_employment_simple", 1800000, "GBP"),
        ("case_02_property_sale", 1450000, "GBP"),
    ])
    def test_net_worth_extraction(
        self,
        case_name: str,
        expected_net_worth: float,
        expected_currency: str,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that total stated net worth and currency are correctly extracted."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        assert result.total_stated_net_worth == expected_net_worth
        assert result.currency == expected_currency


# =============================================================================
# Source Identification Tests
# =============================================================================

class TestSourceIdentification:
    """Test that the correct source types are identified from narratives."""
    
    @pytest.mark.parametrize("case_name,expected_types", [
        ("case_01_employment_simple", ["employment_income", "employment_income"]),
        ("case_02_property_sale", ["sale_of_property", "employment_income"]),
    ])
    def test_source_types_identified(
        self,
        case_name: str,
        expected_types: list[str],
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that the correct SOW types are identified."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        extracted_types = sorted([s.source_type for s in result.sources])
        expected_sorted = sorted(expected_types)
        
        assert extracted_types == expected_sorted, \
            f"Expected {expected_sorted}, got {extracted_types}"
    
    @pytest.mark.parametrize("case_name,expected_count", [
        ("case_01_employment_simple", 2),
        ("case_02_property_sale", 2),
    ])
    def test_source_count(
        self,
        case_name: str,
        expected_count: int,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that the correct number of sources are identified."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        assert len(result.sources) == expected_count, \
            f"Expected {expected_count} sources, got {len(result.sources)}"
    
    def test_no_false_positive_business_income_case_01(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Ensure 'savings from employment' is not misidentified as business_income."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        source_types = [s.source_type for s in result.sources]
        assert "business_income" not in source_types, \
            "False positive: 'savings from employment' should not be business_income"


# =============================================================================
# Field Extraction Tests
# =============================================================================

class TestFieldExtraction:
    """Test that fields are correctly extracted for each source type."""
    
    def test_employment_fields_extracted_case_01(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test employment fields are extracted for case_01."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        # Find the Meridian employment source
        meridian_source = next(
            (s for s in result.sources 
             if s.source_type == "employment_income" 
             and "Meridian" in str(s.extracted_fields.get("employer_name", ""))),
            None
        )
        
        assert meridian_source is not None, "Meridian employment source not found"
        
        fields = meridian_source.extracted_fields
        assert fields.get("employer_name") is not None
        assert "Meridian" in fields["employer_name"]
        assert fields.get("job_title") is not None
        assert "Chief Technology Officer" in fields["job_title"] or "CTO" in fields["job_title"]
    
    def test_property_sale_fields_extracted_case_02(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test property sale fields are extracted for case_02."""
        case_path = project_root / "training_data" / "case_02_property_sale"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        # Find the property sale source
        property_source = next(
            (s for s in result.sources if s.source_type == "sale_of_property"),
            None
        )
        
        assert property_source is not None, "Property sale source not found"
        
        fields = property_source.extracted_fields
        assert fields.get("property_address") is not None
        assert "Highgate" in str(fields.get("property_address", ""))
        assert fields.get("sale_proceeds") is not None or fields.get("sale_price") is not None


# =============================================================================
# Completeness Scoring Tests
# =============================================================================

class TestCompletenessScoring:
    """Test completeness scoring based on KB requirements."""
    
    def test_completeness_score_range(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that completeness scores are between 0 and 1."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        for source in result.sources:
            assert 0.0 <= source.completeness_score <= 1.0, \
                f"Completeness score {source.completeness_score} out of range for {source.source_id}"
    
    def test_complete_source_has_no_missing_fields(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that a source with completeness 1.0 has no missing fields."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        for source in result.sources:
            if source.completeness_score == 1.0:
                assert len(source.missing_fields) == 0, \
                    f"Source {source.source_id} has 100% completeness but has missing fields"
    
    def test_overall_completeness_calculated(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that overall completeness is calculated correctly."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        summary = result.calculate_summary()
        
        assert "overall_completeness" in summary
        assert 0.0 <= summary["overall_completeness"] <= 1.0


# =============================================================================
# Output Schema Tests
# =============================================================================

class TestOutputSchema:
    """Test that output matches expected JSON schema."""
    
    def test_to_output_json_has_required_keys(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that to_output_json produces required keys."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        output = result.to_output_json()
        
        # Check top-level keys
        assert "metadata" in output
        assert "sources_of_wealth" in output
        assert "summary" in output
        assert "recommended_follow_up_questions" in output
        
        # Check metadata keys
        metadata = output["metadata"]
        assert "case_id" in metadata
        assert "account_holder" in metadata
        assert "total_stated_net_worth" in metadata
        assert "currency" in metadata
        
        # Check source keys
        for source in output["sources_of_wealth"]:
            assert "source_type" in source
            assert "source_id" in source
            assert "extracted_fields" in source
            assert "missing_fields" in source
            assert "completeness_score" in source


# =============================================================================
# Integration Tests Against Training Data
# =============================================================================

class TestTrainingDataIntegration:
    """
    Integration tests that run extraction on training data cases
    and compare against expected outputs.
    
    These tests validate the overall system accuracy.
    """
    
    @pytest.mark.parametrize("case_name", [
        "case_01_employment_simple",
        "case_02_property_sale",
    ])
    def test_extraction_produces_valid_output(
        self,
        case_name: str,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that extraction produces valid structured output."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        # Should have at least one source
        assert len(result.sources) > 0, f"No sources extracted for {case_name}"
        
        # Each source should have valid type
        kb = get_kb()
        valid_types = kb.get_all_sow_types()
        for source in result.sources:
            assert source.source_type in valid_types, \
                f"Invalid source type: {source.source_type}"
    
    @pytest.mark.parametrize("case_name", [
        "case_01_employment_simple",
        "case_02_property_sale",
    ])
    def test_source_count_matches_expected(
        self,
        case_name: str,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that number of sources matches expected output."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        expected_count = len(case["expected"]["sources_of_wealth"])
        actual_count = len(result.sources)
        
        assert actual_count == expected_count, \
            f"Expected {expected_count} sources, got {actual_count} for {case_name}"
    
    @pytest.mark.parametrize("case_name", [
        "case_01_employment_simple",
        "case_02_property_sale",
    ])
    def test_source_types_match_expected(
        self,
        case_name: str,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that source types match expected output."""
        case_path = project_root / "training_data" / case_name
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        expected_types = sorted([
            s["source_type"] for s in case["expected"]["sources_of_wealth"]
        ])
        actual_types = sorted([s.source_type for s in result.sources])
        
        assert actual_types == expected_types, \
            f"Expected types {expected_types}, got {actual_types} for {case_name}"


# =============================================================================
# Follow-up Questions Tests
# =============================================================================

class TestFollowUpQuestions:
    """Test follow-up question generation."""
    
    def test_follow_up_questions_generated_for_missing_fields(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that follow-up questions are generated for sources with missing fields."""
        case_path = project_root / "training_data" / "case_02_property_sale"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        # Case 02 has incomplete employment_income source
        incomplete_sources = [s for s in result.sources if s.completeness_score < 1.0]
        
        if incomplete_sources:
            # Should have at least some follow-up questions
            assert len(result.follow_up_questions) > 0, \
                "No follow-up questions generated for incomplete sources"
    
    def test_follow_up_questions_are_strings(
        self,
        agent: SOWReasoningAgent,
        parser: DocumentParser,
        project_root: Path,
    ):
        """Test that follow-up questions are properly formatted strings."""
        case_path = project_root / "training_data" / "case_01_employment_simple"
        case = load_case(case_path)
        
        narrative = parser.parse(case["narrative_path"])
        result = agent.extract(narrative, case["case_id"])
        
        for question in result.follow_up_questions:
            assert isinstance(question, str)
            assert len(question) > 0
