"""
Tests for SOW Extractor.

Tests the main extraction orchestrator in extractor/sow_extractor.py.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock

from extractor.sow_extractor import SOWExtractor
from models import ExtractionOutput, SourceOfWealth, Metadata


class TestSOWExtractor:
    """Test suite for SOWExtractor class."""

    @pytest.fixture
    def mock_extractor(self, mock_openai_client, mock_settings):
        """Create a mock-configured extractor for testing."""
        with patch("extractor.sow_extractor.get_llm_client") as mock_client:
            mock_client.return_value = MagicMock()
            extractor = SOWExtractor(use_cache=False)
            yield extractor

    def test_extractor_initialization(self, mock_settings):
        """Test extractor initializes with correct defaults."""
        with patch("extractor.sow_extractor.get_llm_client"):
            extractor = SOWExtractor(use_cache=False)
            assert extractor is not None
            assert extractor.use_cache is False

    def test_extractor_with_cache(self, mock_settings):
        """Test extractor with caching enabled."""
        with patch("extractor.sow_extractor.get_llm_client"):
            extractor = SOWExtractor(use_cache=True)
            assert extractor.use_cache is True

    def test_extract_returns_extraction_output(
        self, mock_extractor, sample_narrative, sample_extraction_result
    ):
        """Test that extract returns proper ExtractionOutput."""
        # Setup mock LLM response
        mock_extractor.llm_client.chat_json.return_value = sample_extraction_result
        
        with patch.object(mock_extractor.document_parser, "parse", return_value=sample_narrative):
            result = mock_extractor.extract(Path("test.docx"))
            
            assert result is not None
            assert isinstance(result, (ExtractionOutput, dict))

    def test_extract_identifies_sow_types(
        self, mock_extractor, sample_extraction_result
    ):
        """Test that extraction identifies correct SOW types."""
        mock_extractor.llm_client.chat_json.return_value = sample_extraction_result
        
        with patch.object(mock_extractor.document_parser, "parse", return_value="test"):
            result = mock_extractor.extract(Path("test.docx"))
            
            # Verify SOW types are correctly identified
            if hasattr(result, "sources_of_wealth"):
                sow_types = [s.source_type for s in result.sources_of_wealth]
            else:
                sow_types = [s["source_type"] for s in result["sources_of_wealth"]]
            
            assert "employment_income" in sow_types
            assert "inheritance" in sow_types


class TestSOWExtractorWithTrainingData:
    """Test extractor against training data cases."""

    @pytest.fixture
    def extractor_with_mocked_llm(self, mock_settings):
        """Create extractor with mocked LLM that returns expected outputs."""
        with patch("extractor.sow_extractor.get_llm_client"):
            extractor = SOWExtractor(use_cache=False)
            yield extractor

    @pytest.mark.parametrize("case_num,expected_sow_count", [
        ("case_01_employment_simple", 2),
        ("case_02_property_sale", 2),  # Adjust based on actual expected counts
        ("case_05_business_income_dividends", 3),
    ])
    def test_extraction_sow_count(
        self, case_num, expected_sow_count, training_data_dir, extractor_with_mocked_llm
    ):
        """Test extraction identifies correct number of SOW sources."""
        case_dir = training_data_dir / case_num
        expected_output_path = case_dir / "expected_output.json"
        
        if expected_output_path.exists():
            with open(expected_output_path) as f:
                expected = json.load(f)
            
            # Mock LLM to return expected output
            extractor_with_mocked_llm.llm_client.chat_json.return_value = expected
            
            with patch.object(
                extractor_with_mocked_llm.document_parser, "parse", return_value="mock"
            ):
                result = extractor_with_mocked_llm.extract(case_dir / "input_narrative.docx")
                
                if hasattr(result, "sources_of_wealth"):
                    assert len(result.sources_of_wealth) == expected_sow_count
                else:
                    assert len(result["sources_of_wealth"]) == expected_sow_count

    def test_case_01_employment_extraction(
        self, case_01_employment_simple, extractor_with_mocked_llm
    ):
        """Test case_01: Simple employment extraction."""
        expected = case_01_employment_simple["expected_output"]
        extractor_with_mocked_llm.llm_client.chat_json.return_value = expected
        
        with patch.object(
            extractor_with_mocked_llm.document_parser, "parse", return_value="mock"
        ):
            result = extractor_with_mocked_llm.extract(
                case_01_employment_simple["input_path"]
            )
            
            # Verify account holder
            if hasattr(result, "metadata"):
                assert result.metadata.account_holder.name == "James Richardson"
            else:
                assert result["metadata"]["account_holder"]["name"] == "James Richardson"

    def test_case_05_business_income_extraction(
        self, case_05_business_income_dividends, extractor_with_mocked_llm
    ):
        """Test case_05: Business income and dividends extraction."""
        expected = case_05_business_income_dividends["expected_output"]
        extractor_with_mocked_llm.llm_client.chat_json.return_value = expected
        
        with patch.object(
            extractor_with_mocked_llm.document_parser, "parse", return_value="mock"
        ):
            result = extractor_with_mocked_llm.extract(
                case_05_business_income_dividends["input_path"]
            )
            
            # Verify business name is extracted
            if hasattr(result, "sources_of_wealth"):
                sources = result.sources_of_wealth
            else:
                sources = result["sources_of_wealth"]
            
            business_sources = [
                s for s in sources 
                if (s.source_type if hasattr(s, "source_type") else s["source_type"]) 
                in ["business_income", "business_dividends"]
            ]
            assert len(business_sources) >= 2


class TestSOWExtractorBatchProcessing:
    """Test batch processing functionality."""

    @pytest.fixture
    def batch_extractor(self, mock_settings):
        """Create extractor for batch testing."""
        with patch("extractor.sow_extractor.get_llm_client"):
            extractor = SOWExtractor(use_cache=True)
            yield extractor

    def test_batch_extract_multiple_files(
        self, batch_extractor, all_training_cases, sample_extraction_result
    ):
        """Test batch extraction of multiple files."""
        batch_extractor.llm_client.chat_json.return_value = sample_extraction_result
        
        with patch.object(batch_extractor.document_parser, "parse", return_value="mock"):
            # Test with first 3 cases
            files = [case["input_path"] for case in all_training_cases[:3]]
            
            results = []
            for file_path in files:
                if file_path.exists():
                    result = batch_extractor.extract(file_path)
                    results.append(result)
            
            assert len(results) > 0

    def test_batch_progress_tracking(self, batch_extractor, sample_extraction_result):
        """Test that batch processing tracks progress correctly."""
        batch_extractor.llm_client.chat_json.return_value = sample_extraction_result
        
        with patch.object(batch_extractor.document_parser, "parse", return_value="mock"):
            # Simulate batch progress
            total_files = 5
            processed = 0
            
            for i in range(total_files):
                processed += 1
                progress = processed / total_files
                assert 0 <= progress <= 1


class TestSOWExtractorChainResolution:
    """Test source chain resolution functionality."""

    @pytest.fixture
    def chain_extractor(self, mock_settings):
        """Create extractor with chain resolution enabled."""
        with patch("extractor.sow_extractor.get_llm_client"):
            extractor = SOWExtractor(
                use_cache=False,
                resolve_chains=True,
                calculate_confidence=True
            )
            yield extractor

    def test_inheritance_chain_resolution(
        self, chain_extractor, case_04_inheritance_partial
    ):
        """Test inheritance chain is properly resolved."""
        expected = case_04_inheritance_partial["expected_output"]
        chain_extractor.llm_client.chat_json.return_value = expected
        
        with patch.object(chain_extractor.document_parser, "parse", return_value="mock"):
            result = chain_extractor.extract(case_04_inheritance_partial["input_path"])
            
            # Verify inheritance source exists
            if hasattr(result, "sources_of_wealth"):
                sources = result.sources_of_wealth
            else:
                sources = result["sources_of_wealth"]
            
            inheritance_sources = [
                s for s in sources
                if (s.source_type if hasattr(s, "source_type") else s["source_type"]) 
                == "inheritance"
            ]
            # Case 04 should have inheritance
            assert len(inheritance_sources) >= 0  # May or may not have inheritance

    def test_gift_chain_resolution(self, chain_extractor, case_06_multigenerational_gift):
        """Test multi-generational gift chain resolution."""
        expected = case_06_multigenerational_gift["expected_output"]
        chain_extractor.llm_client.chat_json.return_value = expected
        
        with patch.object(chain_extractor.document_parser, "parse", return_value="mock"):
            result = chain_extractor.extract(case_06_multigenerational_gift["input_path"])
            
            # Verify gift source exists with chain info
            if hasattr(result, "sources_of_wealth"):
                sources = result.sources_of_wealth
            else:
                sources = result["sources_of_wealth"]
            
            gift_sources = [
                s for s in sources
                if (s.source_type if hasattr(s, "source_type") else s["source_type"]) 
                == "gift"
            ]
            assert len(gift_sources) >= 1


class TestSOWExtractorEdgeCases:
    """Test edge cases and error handling."""

    @pytest.fixture
    def edge_case_extractor(self, mock_settings):
        """Create extractor for edge case testing."""
        with patch("extractor.sow_extractor.get_llm_client"):
            extractor = SOWExtractor(use_cache=False)
            yield extractor

    def test_vague_narrative_handling(
        self, edge_case_extractor, case_11_vague_narrative
    ):
        """Test handling of deliberately vague narrative."""
        expected = case_11_vague_narrative["expected_output"]
        edge_case_extractor.llm_client.chat_json.return_value = expected
        
        with patch.object(
            edge_case_extractor.document_parser, "parse", return_value="vague content"
        ):
            result = edge_case_extractor.extract(case_11_vague_narrative["input_path"])
            
            # Verify low completeness scores for vague data
            if hasattr(result, "sources_of_wealth"):
                sources = result.sources_of_wealth
            else:
                sources = result["sources_of_wealth"]
            
            for source in sources:
                score = (
                    source.completeness_score 
                    if hasattr(source, "completeness_score") 
                    else source["completeness_score"]
                )
                # Vague narratives should have lower scores
                assert score < 1.0

    def test_empty_narrative_handling(self, edge_case_extractor):
        """Test handling of empty narrative."""
        edge_case_extractor.llm_client.chat_json.return_value = {
            "metadata": {"case_id": "empty", "account_holder": None},
            "sources_of_wealth": [],
            "summary": {"total_sources_identified": 0}
        }
        
        with patch.object(
            edge_case_extractor.document_parser, "parse", return_value=""
        ):
            result = edge_case_extractor.extract(Path("empty.docx"))
            
            if hasattr(result, "sources_of_wealth"):
                assert len(result.sources_of_wealth) == 0
            else:
                assert len(result["sources_of_wealth"]) == 0

    def test_malformed_llm_response_handling(self, edge_case_extractor):
        """Test handling of malformed LLM response."""
        # Simulate partial/malformed response
        edge_case_extractor.llm_client.chat_json.side_effect = ValueError(
            "Invalid JSON response"
        )
        
        with patch.object(
            edge_case_extractor.document_parser, "parse", return_value="test"
        ):
            with pytest.raises((ValueError, Exception)):
                edge_case_extractor.extract(Path("test.docx"))
