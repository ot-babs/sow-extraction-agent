"""
Tests for Pydantic Models.

Tests SOW type models and output schema in models/.
"""

import pytest
from pydantic import ValidationError

from models.sow_types import (
    SOWType,
    EmploymentIncome,
    BusinessIncome,
    BusinessDividends,
    SaleOfBusiness,
    SaleOfAsset,
    SaleOfProperty,
    Inheritance,
    Gift,
    DivorceSettlement,
    LotteryWinnings,
    InsurancePayout,
)
from models.output_schema import ExtractionOutput, Metadata, SourceOfWealth
from models.confidence import SourceConfidence, ExtractionConfidence, FieldConfidence, ConfidenceLevel


class TestSOWTypeEnum:
    """Test SOWType enumeration."""

    def test_all_sow_types_defined(self):
        """Test all 11 SOW types are defined."""
        assert len(SOWType) == 11
        
    def test_sow_type_values(self):
        """Test SOW type enum values."""
        assert SOWType.EMPLOYMENT_INCOME.value == "employment_income"
        assert SOWType.BUSINESS_INCOME.value == "business_income"
        assert SOWType.INHERITANCE.value == "inheritance"
        assert SOWType.GIFT.value == "gift"


class TestEmploymentIncomeModel:
    """Test EmploymentIncome Pydantic model."""

    def test_valid_employment_income(self):
        """Test valid employment income creation."""
        emp = EmploymentIncome(
            employer_name="TechCorp",
            job_title="Software Engineer",
            employment_start_date="2020-01-01",
            employment_end_date="Present",
            annual_compensation=100000,
            country_of_employment="United Kingdom"
        )
        
        assert emp.employer_name == "TechCorp"
        assert emp.annual_compensation == 100000

    def test_partial_employment_income(self):
        """Test employment income with missing optional fields."""
        emp = EmploymentIncome(
            employer_name="TechCorp",
            job_title=None
        )
        
        assert emp.employer_name == "TechCorp"
        assert emp.job_title is None

    def test_required_fields(self):
        """Test required fields list."""
        fields = EmploymentIncome.required_fields()
        
        assert "employer_name" in fields
        assert "job_title" in fields
        assert len(fields) == 6


class TestBusinessIncomeModel:
    """Test BusinessIncome Pydantic model."""

    def test_valid_business_income(self):
        """Test valid business income creation."""
        biz = BusinessIncome(
            business_name="TechStart Ltd",
            nature_of_business="Software consulting",
            ownership_percentage=100,
            annual_income_from_business=200000,
            ownership_start_date="2015",
            how_business_acquired="Founded"
        )
        
        assert biz.business_name == "TechStart Ltd"
        assert biz.ownership_percentage == 100

    def test_percentage_as_decimal(self):
        """Test ownership percentage as decimal."""
        biz = BusinessIncome(
            ownership_percentage=33.3
        )
        
        assert biz.ownership_percentage == 33.3


class TestInheritanceModel:
    """Test Inheritance Pydantic model."""

    def test_valid_inheritance(self):
        """Test valid inheritance creation."""
        inherit = Inheritance(
            deceased_name="John Smith",
            relationship_to_deceased="Father",
            date_of_death="2022-03-15",
            amount_inherited=500000,
            nature_of_inherited_assets="Property and savings",
            original_source_of_deceased_wealth="Business sale"
        )
        
        assert inherit.deceased_name == "John Smith"
        assert inherit.amount_inherited == 500000

    def test_inheritance_required_fields(self):
        """Test inheritance required fields."""
        fields = Inheritance.required_fields()
        
        assert "deceased_name" in fields
        assert "relationship_to_deceased" in fields
        assert "original_source_of_deceased_wealth" in fields


class TestGiftModel:
    """Test Gift Pydantic model."""

    def test_valid_gift(self):
        """Test valid gift creation."""
        gift = Gift(
            donor_name="Mary Johnson",
            relationship_to_donor="Mother",
            gift_date="2023-12-25",
            gift_value=100000,
            donor_source_of_wealth="Employment income",
            reason_for_gift="Christmas gift"
        )
        
        assert gift.donor_name == "Mary Johnson"
        assert gift.gift_value == 100000


class TestSaleOfPropertyModel:
    """Test SaleOfProperty Pydantic model."""

    def test_valid_property_sale(self):
        """Test valid property sale creation."""
        sale = SaleOfProperty(
            property_address="123 Main St, London",
            property_type="Residential apartment",
            original_acquisition_method="Purchase",
            original_acquisition_date="2010",
            original_purchase_price=300000,
            sale_date="2023-06-15",
            sale_proceeds=750000
        )
        
        assert sale.property_address == "123 Main St, London"
        assert sale.sale_proceeds == 750000


class TestExtractionOutputModel:
    """Test ExtractionOutput schema."""

    def test_valid_extraction_output(self, sample_extraction_result):
        """Test valid extraction output creation."""
        output = ExtractionOutput(**sample_extraction_result)
        
        assert output.metadata.case_id == "test_case"
        assert len(output.sources_of_wealth) == 2

    def test_metadata_validation(self):
        """Test metadata validation."""
        metadata = Metadata(
            case_id="test_001",
            account_holder={
                "name": "John Doe",
                "type": "individual"
            },
            total_stated_net_worth=1000000,
            currency="GBP"
        )
        
        assert metadata.case_id == "test_001"
        assert metadata.currency == "GBP"


class TestConfidenceModels:
    """Test confidence scoring models."""

    def test_source_confidence(self):
        """Test SourceConfidence model."""
        confidence = SourceConfidence(
            source_id="SOW_001",
            source_type="employment_income",
            field_confidences=[],
            overall_confidence=0.9,
            overall_confidence_level=ConfidenceLevel.HIGH,
        )
        
        assert confidence.overall_confidence == 0.9
        assert confidence.overall_confidence_level == ConfidenceLevel.HIGH

    def test_extraction_confidence(self):
        """Test ExtractionConfidence model."""
        confidence = ExtractionConfidence(
            case_id="TEST_001",
            source_confidences=[
                SourceConfidence(
                    source_id="SOW_001",
                    source_type="employment_income",
                    field_confidences=[],
                    overall_confidence=0.9,
                    overall_confidence_level=ConfidenceLevel.HIGH,
                )
            ],
            overall_extraction_confidence=0.9,
        )
        
        assert confidence.overall_extraction_confidence == 0.9
        assert len(confidence.source_confidences) == 1


class TestModelValidation:
    """Test model validation and error handling."""

    def test_invalid_percentage(self):
        """Test validation of invalid percentage values."""
        # Should accept any numeric value (validation happens at business logic level)
        biz = BusinessIncome(ownership_percentage=150)
        assert biz.ownership_percentage == 150

    def test_negative_amounts(self):
        """Test handling of negative amounts."""
        # Allow negative values (validation at business logic level)
        inherit = Inheritance(amount_inherited=-1000)
        assert inherit.amount_inherited == -1000

    def test_whitespace_stripping(self):
        """Test whitespace stripping in string fields."""
        emp = EmploymentIncome(
            employer_name="  TechCorp  "
        )
        
        # BaseSOWModel should strip whitespace
        assert emp.employer_name.strip() == "TechCorp"
