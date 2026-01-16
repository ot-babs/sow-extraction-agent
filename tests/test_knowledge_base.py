"""
Test knowledge base integration.

This test verifies that:
1. sow_requirements.json is loaded correctly into prompts
2. All field requirements are formatted properly for LLM context
3. Validation against knowledge base works correctly
"""

import pytest
from pathlib import Path

from config.prompts import (
    SOW_REQUIREMENTS,
    get_field_requirements_text,
    get_all_field_requirements_text,
)
from utils.knowledge_base_validator import KnowledgeBaseValidator


class TestKnowledgeBaseIntegration:
    """Test suite for knowledge base integration."""
    
    def test_sow_requirements_loaded(self):
        """Test that sow_requirements.json is loaded correctly."""
        assert SOW_REQUIREMENTS is not None
        assert "source_of_wealth_types" in SOW_REQUIREMENTS
        
        sow_types = SOW_REQUIREMENTS["source_of_wealth_types"]
        assert len(sow_types) == 11
        
        # Verify all 11 types are present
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
            assert sow_type in sow_types
    
    def test_get_field_requirements_text_employment(self):
        """Test field requirements text generation for employment_income."""
        text = get_field_requirements_text("employment_income")
        
        # Verify key components are present
        assert "Employment Income" in text
        assert "employer_name" in text
        assert "job_title" in text
        assert "employment_start_date" in text
        assert "employment_end_date" in text
        assert "annual_compensation" in text
        assert "country_of_employment" in text
        
        # Verify examples are included
        assert "Examples:" in text
        assert "Barclays PLC" in text or "NHS Trust" in text
    
    def test_get_field_requirements_text_inheritance(self):
        """Test field requirements text generation for inheritance (has origin chain)."""
        text = get_field_requirements_text("inheritance")
        
        # Verify origin chain field is present
        assert "original_source_of_deceased_wealth" in text
        assert "inheritance" in text.lower()
    
    def test_get_all_field_requirements_text(self):
        """Test generation of all field requirements."""
        text = get_all_field_requirements_text()
        
        # Should contain all 11 types
        assert "Employment Income" in text
        assert "Business Income" in text
        assert "Business Dividends" in text
        assert "Sale of Business" in text
        assert "Sale of Asset" in text
        assert "Sale of Property" in text
        assert "Inheritance" in text
        assert "Gift" in text
        assert "Divorce Settlement" in text
        assert "Lottery Winnings" in text
        assert "Insurance Payout" in text
        
        # Should be substantial (all 11 types with examples)
        assert len(text) > 5000  # Should be several KB
    
    def test_knowledge_base_validator_init(self):
        """Test that validator loads requirements correctly."""
        validator = KnowledgeBaseValidator()
        
        assert validator.requirements is not None
        assert len(validator.requirements) == 11
    
    def test_validator_get_required_fields_employment(self):
        """Test getting required fields for employment_income."""
        validator = KnowledgeBaseValidator()
        
        fields = validator.get_required_fields("employment_income")
        
        expected = [
            "employer_name",
            "job_title",
            "employment_start_date",
            "employment_end_date",
            "annual_compensation",
            "country_of_employment",
        ]
        
        assert len(fields) == len(expected)
        for field in expected:
            assert field in fields
    
    def test_validator_get_field_info(self):
        """Test getting detailed field information."""
        validator = KnowledgeBaseValidator()
        
        field_info = validator.get_field_info("employment_income", "employer_name")
        
        assert field_info is not None
        assert "description" in field_info
        assert "examples" in field_info
        assert len(field_info["examples"]) >= 3
    
    def test_validate_source_complete(self):
        """Test validation of a complete source."""
        validator = KnowledgeBaseValidator()
        
        # Complete employment_income source
        source = {
            "source_type": "employment_income",
            "extracted_fields": {
                "employer_name": "Barclays PLC",
                "job_title": "CFO",
                "employment_start_date": "March 2015",
                "employment_end_date": "Present",
                "annual_compensation": 150000,
                "country_of_employment": "United Kingdom",
            }
        }
        
        result = validator.validate_source(source, "employment_income")
        
        assert result["valid"] is True
        assert result["coverage"] == 1.0
        assert result["fields_present"] == 6
        assert result["fields_missing"] == 0
        assert len(result["missing_fields"]) == 0
    
    def test_validate_source_incomplete(self):
        """Test validation of an incomplete source."""
        validator = KnowledgeBaseValidator()
        
        # Incomplete employment_income source (missing 3 fields)
        source = {
            "source_type": "employment_income",
            "extracted_fields": {
                "employer_name": "Barclays PLC",
                "job_title": "CFO",
                "annual_compensation": 150000,
            }
        }
        
        result = validator.validate_source(source, "employment_income")
        
        assert result["valid"] is False
        assert result["coverage"] == 0.5  # 3 out of 6 fields
        assert result["fields_present"] == 3
        assert result["fields_missing"] == 3
        assert len(result["missing_fields"]) == 3
        
        # Check missing field details
        missing_field_names = [f["field_name"] for f in result["missing_fields"]]
        assert "employment_start_date" in missing_field_names
        assert "employment_end_date" in missing_field_names
        assert "country_of_employment" in missing_field_names
    
    def test_validate_source_with_nulls(self):
        """Test that null values are treated as missing."""
        validator = KnowledgeBaseValidator()
        
        source = {
            "source_type": "employment_income",
            "extracted_fields": {
                "employer_name": "Barclays PLC",
                "job_title": None,  # null value
                "employment_start_date": "",  # empty string
                "employment_end_date": "Present",
                "annual_compensation": 150000,
                "country_of_employment": "United Kingdom",
            }
        }
        
        result = validator.validate_source(source, "employment_income")
        
        assert result["valid"] is False
        assert result["fields_present"] == 4  # Only non-null/non-empty
        assert result["fields_missing"] == 2  # job_title and employment_start_date
    
    def test_knowledge_base_file_exists(self):
        """Verify knowledge base file exists and is valid JSON."""
        kb_path = Path(__file__).parent.parent / "knowledge_base" / "sow_requirements.json"
        
        assert kb_path.exists(), "sow_requirements.json not found"
        
        import json
        with open(kb_path, "r") as f:
            data = json.load(f)
        
        assert "source_of_wealth_types" in data
        assert len(data["source_of_wealth_types"]) == 11
