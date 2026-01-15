"""
Pytest Configuration and Fixtures.

This module provides shared fixtures and configuration for all tests.
Fixtures load training/holdout data and provide mock LLM responses.
"""

import json
import pytest
from pathlib import Path
from typing import Any, Generator
from unittest.mock import MagicMock, patch

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent


# =============================================================================
# Path Fixtures
# =============================================================================

@pytest.fixture
def project_root() -> Path:
    """Return the project root directory."""
    return PROJECT_ROOT


@pytest.fixture
def training_data_dir(project_root: Path) -> Path:
    """Return the training data directory."""
    return project_root / "training_data"


@pytest.fixture
def holdout_data_dir(project_root: Path) -> Path:
    """Return the holdout data directory."""
    return project_root / "holdout_data"


@pytest.fixture
def knowledge_base_dir(project_root: Path) -> Path:
    """Return the knowledge base directory."""
    return project_root / "knowledge_base"


# =============================================================================
# Training Data Fixtures
# =============================================================================

def load_case_data(case_dir: Path) -> dict[str, Any]:
    """Load expected output and input narrative path for a test case."""
    expected_output_path = case_dir / "expected_output.json"
    input_narrative_path = case_dir / "input_narrative.docx"
    
    with open(expected_output_path) as f:
        expected_output = json.load(f)
    
    return {
        "case_id": case_dir.name,
        "expected_output": expected_output,
        "input_path": input_narrative_path,
    }


@pytest.fixture
def case_01_employment_simple(training_data_dir: Path) -> dict[str, Any]:
    """Load case_01: Simple employment-only scenario."""
    return load_case_data(training_data_dir / "case_01_employment_simple")


@pytest.fixture
def case_02_property_sale(training_data_dir: Path) -> dict[str, Any]:
    """Load case_02: Property sale scenario."""
    return load_case_data(training_data_dir / "case_02_property_sale")


@pytest.fixture
def case_03_employment_property(training_data_dir: Path) -> dict[str, Any]:
    """Load case_03: Combined employment and property sale."""
    return load_case_data(training_data_dir / "case_03_employment_property")


@pytest.fixture
def case_04_inheritance_partial(training_data_dir: Path) -> dict[str, Any]:
    """Load case_04: Inheritance with partial information."""
    return load_case_data(training_data_dir / "case_04_inheritance_partial")


@pytest.fixture
def case_05_business_income_dividends(training_data_dir: Path) -> dict[str, Any]:
    """Load case_05: Business income with dividends."""
    return load_case_data(training_data_dir / "case_05_business_income_dividends")


@pytest.fixture
def case_06_multigenerational_gift(training_data_dir: Path) -> dict[str, Any]:
    """Load case_06: Multi-generational gift chain."""
    return load_case_data(training_data_dir / "case_06_multigenerational_gift")


@pytest.fixture
def case_07_multiple_sources_hnw(training_data_dir: Path) -> dict[str, Any]:
    """Load case_07: High net worth with multiple sources."""
    return load_case_data(training_data_dir / "case_07_multiple_sources_hnw")


@pytest.fixture
def case_08_joint_account(training_data_dir: Path) -> dict[str, Any]:
    """Load case_08: Joint account with multiple holders."""
    return load_case_data(training_data_dir / "case_08_joint_account")


@pytest.fixture
def case_09_nested_inheritance(training_data_dir: Path) -> dict[str, Any]:
    """Load case_09: Nested inheritance with dividends."""
    return load_case_data(training_data_dir / "case_09_nested_inheritance_dividends")


@pytest.fixture
def case_10_international(training_data_dir: Path) -> dict[str, Any]:
    """Load case_10: International complexity."""
    return load_case_data(training_data_dir / "case_10_international_complexity")


# =============================================================================
# Holdout Data Fixtures (Edge Cases)
# =============================================================================

@pytest.fixture
def case_11_vague_narrative(holdout_data_dir: Path) -> dict[str, Any]:
    """Load case_11: Deliberately vague/incomplete narrative."""
    return load_case_data(holdout_data_dir / "case_11_vague_narrative")


@pytest.fixture
def case_12_divorce_chain(holdout_data_dir: Path) -> dict[str, Any]:
    """Load case_12: Divorce settlement chain."""
    return load_case_data(holdout_data_dir / "case_12_divorce_chain")


@pytest.fixture
def case_13_lottery_gift(holdout_data_dir: Path) -> dict[str, Any]:
    """Load case_13: Lottery and gift combination."""
    return load_case_data(holdout_data_dir / "case_13_lottery_gift")


@pytest.fixture
def case_14_insurance_inheritance(holdout_data_dir: Path) -> dict[str, Any]:
    """Load case_14: Insurance payout and inheritance."""
    return load_case_data(holdout_data_dir / "case_14_insurance_inheritance")


@pytest.fixture
def case_15_business_earnout(holdout_data_dir: Path) -> dict[str, Any]:
    """Load case_15: Business sale with earnout."""
    return load_case_data(holdout_data_dir / "case_15_business_earnout")


# =============================================================================
# All Cases Fixture
# =============================================================================

@pytest.fixture
def all_training_cases(training_data_dir: Path) -> list[dict[str, Any]]:
    """Load all training cases (case_01 through case_10)."""
    cases = []
    for case_dir in sorted(training_data_dir.iterdir()):
        if case_dir.is_dir() and case_dir.name.startswith("case_"):
            cases.append(load_case_data(case_dir))
    return cases


@pytest.fixture
def all_holdout_cases(holdout_data_dir: Path) -> list[dict[str, Any]]:
    """Load all holdout cases (case_11 through case_15)."""
    cases = []
    for case_dir in sorted(holdout_data_dir.iterdir()):
        if case_dir.is_dir() and case_dir.name.startswith("case_"):
            cases.append(load_case_data(case_dir))
    return cases


# =============================================================================
# Knowledge Base Fixtures
# =============================================================================

@pytest.fixture
def sow_requirements(knowledge_base_dir: Path) -> dict[str, Any]:
    """Load SOW requirements schema."""
    with open(knowledge_base_dir / "sow_requirements.json") as f:
        return json.load(f)


# =============================================================================
# Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_openai_client() -> Generator[MagicMock, None, None]:
    """Mock OpenAI client for unit tests."""
    with patch("services.llm_client.OpenAI") as mock:
        mock_client = MagicMock()
        mock.return_value = mock_client
        yield mock_client


@pytest.fixture
def mock_settings() -> Generator[MagicMock, None, None]:
    """Mock application settings."""
    with patch("config.settings.Settings") as mock:
        mock_instance = MagicMock()
        mock_instance.openai_api_key = "test-api-key"
        mock_instance.openai_model = "gpt-4.1"
        mock_instance.openai_temperature = 0.1
        mock_instance.openai_max_tokens = 4096
        mock_instance.cache_enabled = False
        mock.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def sample_narrative() -> str:
    """Sample SOW narrative for testing."""
    return """
    John Smith is a Senior Software Engineer at TechCorp Ltd, where he has worked 
    since January 2018. His current annual salary is £120,000. He is based in the 
    United Kingdom.
    
    In 2022, he inherited £50,000 from his late grandmother, Mary Smith, who passed 
    away in March 2022. The inheritance came from the sale of her house.
    """


@pytest.fixture
def sample_extraction_result() -> dict[str, Any]:
    """Sample extraction result for testing."""
    return {
        "metadata": {
            "case_id": "test_case",
            "account_holder": {
                "name": "John Smith",
                "type": "individual"
            },
            "total_stated_net_worth": None,
            "currency": "GBP"
        },
        "sources_of_wealth": [
            {
                "source_type": "employment_income",
                "source_id": "SOW_001",
                "description": "Current employment at TechCorp Ltd",
                "extracted_fields": {
                    "employer_name": "TechCorp Ltd",
                    "job_title": "Senior Software Engineer",
                    "employment_start_date": "January 2018",
                    "employment_end_date": "Present",
                    "annual_compensation": 120000,
                    "country_of_employment": "United Kingdom"
                },
                "missing_fields": [],
                "completeness_score": 1.0
            },
            {
                "source_type": "inheritance",
                "source_id": "SOW_002",
                "description": "Inheritance from grandmother",
                "extracted_fields": {
                    "deceased_name": "Mary Smith",
                    "relationship_to_deceased": "Grandmother",
                    "date_of_death": "March 2022",
                    "amount_inherited": 50000,
                    "nature_of_inherited_assets": "Proceeds from house sale",
                    "original_source_of_deceased_wealth": "Property sale"
                },
                "missing_fields": [],
                "completeness_score": 1.0
            }
        ],
        "summary": {
            "total_sources_identified": 2,
            "fully_complete_sources": 2,
            "sources_with_missing_fields": 0,
            "overall_completeness_score": 1.0
        }
    }


# =============================================================================
# Pytest Configuration
# =============================================================================

def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )


def pytest_collection_modifyitems(config, items):
    """Auto-mark tests based on directory structure."""
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        else:
            item.add_marker(pytest.mark.unit)
