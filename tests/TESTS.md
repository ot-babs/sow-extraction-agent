# Tests Documentation

## Overview

This test suite validates the SOW (Source of Wealth) extraction system. Tests are organized into four main categories:

1. **Reasoning Agent Tests** - Core agentic extraction validation against training data
2. **Model Tests** - Pydantic model validation
3. **Knowledge Base Tests** - KB loading and validation
4. **Document Parser Tests** - DOCX parsing functionality

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_reasoning_agent.py -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html

# Run only unit tests (fast, no LLM calls)
pytest tests/test_models.py tests/test_knowledge_base.py tests/test_document_parser.py -v
```

## Test Files

### test_reasoning_agent.py (Core Agentic Tests)

The main test file validating the agentic extraction system against training data. These tests make actual LLM calls and validate end-to-end extraction accuracy.

**Test Classes:**

| Class | Purpose | Test Count |
|-------|---------|------------|
| `TestKnowledgeBase` | Validates KB loads all 11 SOW types with required fields | 3 |
| `TestMetadataExtraction` | Tests account holder, net worth, and currency extraction | 4 |
| `TestSourceIdentification` | Validates correct source types are identified | 5 |
| `TestFieldExtraction` | Tests field extraction accuracy per source type | 2 |
| `TestCompletenessScoring` | Validates completeness scoring logic | 3 |
| `TestOutputSchema` | Tests output JSON format matches expected schema | 1 |
| `TestTrainingDataIntegration` | Integration tests against training data cases | 6 |
| `TestFollowUpQuestions` | Tests follow-up question generation | 2 |

**Key Tests:**
- `test_source_types_identified` - Validates correct SOW types found
- `test_no_false_positive_business_income_case_01` - Prevents misclassification
- `test_source_count_matches_expected` - Validates extraction completeness
- `test_to_output_json_has_required_keys` - Schema compliance

### test_models.py

Tests for Pydantic models in `models/`.

**Coverage:**
- SOW type enum validation (all 11 types)
- Individual SOW models (EmploymentIncome, BusinessIncome, Inheritance, Gift, etc.)
- Output schema models (ExtractionOutput, Metadata, SourceOfWealth)
- Confidence scoring models (SourceConfidence, ExtractionConfidence)

### test_knowledge_base.py

Tests for knowledge base integration.

**Coverage:**
- Loading sow_requirements.json correctly
- Field requirements text generation for prompts
- KnowledgeBaseValidator functionality
- Validation of complete vs incomplete sources

### test_document_parser.py

Tests for document parsing in `extractor/document_parser.py`.

**Coverage:**
- Valid DOCX parsing from training data
- Invalid file extension handling
- Edge cases (unicode content, large files, corrupted files)
- Empty paragraph handling

## Training Data Integration

Tests use actual training data from `training_data/` directory:

| Case | What's Tested |
|------|---------------|
| case_01_employment_simple | Account holder, net worth (£1.8M), 2 employment sources |
| case_02_property_sale | Property sale fields, employment context, net worth (£1.45M) |

## Test Statistics

- **Total Tests**: 68
- **Passing**: 68 (100%)
- **Execution Time**: ~6-7 minutes (includes LLM calls)

## Adding New Training Case Tests

When adding tests for additional training cases, update the parametrized tests:

```python
@pytest.mark.parametrize("case_name,expected_types", [
    ("case_01_employment_simple", ["employment_income", "employment_income"]),
    ("case_02_property_sale", ["sale_of_property", "employment_income"]),
    # Add new cases here:
    ("case_03_employment_property", ["employment_income", "sale_of_property"]),
])
def test_source_types_identified(self, case_name, expected_types, ...):
    ...
```

## Test Requirements (README Compliance)

- [x] **Minimum 5 unit tests** covering core extraction logic (68 tests total)
- [x] **Tests runnable via pytest** 
- [x] **Integration with training data**
- [x] **Validates extraction accuracy**
- [x] **Validates completeness scoring**

## Key Fixtures (conftest.py)

| Fixture | Scope | Description |
|---------|-------|-------------|
| `agent` | module | SOWReasoningAgent instance |
| `parser` | module | DocumentParser instance |
| `project_root` | function | Path to project root |
| `case_01_employment_simple` | function | Training case data loader |
| `case_02_property_sale` | function | Training case data loader |
| `all_training_cases` | function | All 10 training cases |
| `sow_requirements` | function | Loaded KB JSON |
| `sample_narrative` | function | Sample narrative text |
| `mock_settings` | function | Mocked application settings |
