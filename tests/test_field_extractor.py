"""
Tests for Field Extractor.

Tests per-field extraction and confidence scoring in extractor/field_extractor.py.
"""

import pytest
from unittest.mock import MagicMock, patch

from extractor.field_extractor import FieldExtractor
from models.sow_types import SOWType


class TestFieldExtractor:
    """Test suite for FieldExtractor class."""

    @pytest.fixture
    def field_extractor(self):
        """Create a field extractor instance."""
        return FieldExtractor()

    def test_field_extractor_initialization(self, field_extractor):
        """Test field extractor initializes correctly."""
        assert field_extractor is not None

    def test_extract_employment_fields(self, field_extractor):
        """Test extraction of employment income fields with confidence."""
        narrative = """
        John works at TechCorp as a Senior Engineer since January 2020.
        His salary is £100,000 per year in the United Kingdom.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        assert "extracted_fields" in result
        assert "field_confidences" in result
        assert "completeness_score" in result

    def test_confidence_scoring_high(self, field_extractor):
        """Test high confidence scoring for explicit information."""
        narrative = """
        The client worked at Goldman Sachs as Managing Director from 
        March 2015 to December 2023, earning £350,000 annually in London, UK.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # High confidence when all fields explicitly stated
        assert result["completeness_score"] >= 0.7

    def test_confidence_scoring_medium(self, field_extractor):
        """Test medium confidence for partially stated information."""
        narrative = """
        The client works at a major bank in London. Details about exact 
        position and compensation are not provided.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Lower confidence when information is vague
        assert result["completeness_score"] < 0.7

    def test_confidence_scoring_low(self, field_extractor):
        """Test low confidence for missing information."""
        narrative = """
        The client has employment income.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Very low confidence when minimal information
        assert result["completeness_score"] < 0.5

    def test_extract_business_fields(self, field_extractor):
        """Test extraction of business income fields."""
        narrative = """
        Robert owns 100% of TechStart Ltd, a software consultancy founded in 2010.
        He draws £120,000 annually from the business.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.BUSINESS_INCOME
        )
        
        assert "extracted_fields" in result
        assert result["completeness_score"] > 0.5

    def test_extract_inheritance_fields(self, field_extractor):
        """Test extraction of inheritance fields."""
        narrative = """
        The client inherited £500,000 from his father, John Smith, who passed 
        away in March 2022. The inheritance came from the sale of the father's 
        property portfolio.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.INHERITANCE
        )
        
        assert "extracted_fields" in result
        fields = result["extracted_fields"]
        
        # Should extract key inheritance fields
        assert any(k in fields for k in ["deceased_name", "relationship_to_deceased"])

    def test_missing_fields_identification(self, field_extractor):
        """Test identification of missing required fields."""
        narrative = """
        The client works at a company but no other details are provided.
        """
        
        result = field_extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        assert "missing_fields" in result
        # Should have many missing fields
        assert len(result["missing_fields"]) > 0

    def test_completeness_score_calculation(self, field_extractor):
        """Test completeness score is calculated correctly."""
        # Full information
        complete_narrative = """
        Sarah Johnson is Chief Technology Officer at DataCorp Ltd, where she 
        has worked since April 2018 until present. Her annual package is 
        £200,000 in the United Kingdom.
        """
        
        result = field_extractor.extract_fields(
            narrative=complete_narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Should have high completeness
        assert result["completeness_score"] >= 0.7
        
        # Incomplete information
        incomplete_narrative = "The client has a job."
        
        result_incomplete = field_extractor.extract_fields(
            narrative=incomplete_narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Should have low completeness
        assert result_incomplete["completeness_score"] < 0.5


class TestFieldExtractorPerSOWType:
    """Test field extraction for each SOW type."""

    @pytest.fixture
    def extractor(self):
        """Create field extractor."""
        return FieldExtractor()

    def test_sale_of_property_extraction(self, extractor):
        """Test property sale field extraction."""
        narrative = """
        The client sold their property at 123 Main Street, London, a 3-bedroom 
        apartment, on 15 June 2023 for £750,000. They originally purchased it 
        in 2015 for £450,000.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.SALE_OF_PROPERTY
        )
        
        assert result["completeness_score"] > 0.6

    def test_gift_extraction(self, extractor):
        """Test gift field extraction."""
        narrative = """
        On Christmas 2022, the client received £100,000 as a gift from their 
        mother, who is a successful entrepreneur.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.GIFT
        )
        
        assert "extracted_fields" in result
        assert result["completeness_score"] > 0.4

    def test_lottery_winnings_extraction(self, extractor):
        """Test lottery winnings extraction."""
        narrative = """
        The client won £1,000,000 in the UK National Lottery on 10 March 2023.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.LOTTERY_WINNINGS
        )
        
        assert result["completeness_score"] > 0.5

    def test_insurance_payout_extraction(self, extractor):
        """Test insurance payout extraction."""
        narrative = """
        Following a fire at their business premises, the client received 
        £250,000 from Aviva Insurance on 20 August 2023.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.INSURANCE_PAYOUT
        )
        
        assert result["completeness_score"] > 0.5


class TestFieldExtractorEdgeCases:
    """Test edge cases in field extraction."""

    @pytest.fixture
    def extractor(self):
        """Create field extractor."""
        return FieldExtractor()

    def test_ambiguous_dates(self, extractor):
        """Test handling of ambiguous date formats."""
        narrative = """
        The client started their job sometime in 2020 and left recently.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Should have lower confidence for vague dates
        assert result["completeness_score"] < 0.8

    def test_currency_variations(self, extractor):
        """Test handling of different currency formats."""
        narrative = """
        The client earned $150,000 USD or approximately £120,000.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Should extract some monetary value
        assert "extracted_fields" in result

    def test_percentage_extraction(self, extractor):
        """Test extraction of percentage ownership."""
        narrative = """
        The client owns 33.3% of the business, acquired through founding 
        the company.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.BUSINESS_INCOME
        )
        
        fields = result["extracted_fields"]
        # Should identify ownership percentage
        assert any("33" in str(v) or "ownership" in str(k).lower() 
                   for k, v in fields.items() if v)

    def test_null_vs_not_applicable(self, extractor):
        """Test distinction between null (missing) and N/A."""
        narrative = """
        The client is currently employed at XYZ Corp.
        """
        
        result = extractor.extract_fields(
            narrative=narrative,
            sow_type=SOWType.EMPLOYMENT_INCOME
        )
        
        # Should identify missing vs N/A fields
        assert "missing_fields" in result
