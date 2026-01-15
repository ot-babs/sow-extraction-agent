# Testing Package Documentation

## Overview

Comprehensive test suite for the SOW Extraction Agent covering all modules with pytest.

## Test Structure

```
tests/
├── conftest.py                  # Pytest fixtures & configuration
├── test_document_parser.py      # Document parsing tests
├── test_sow_extractor.py        # Main extraction orchestrator tests
├── test_field_extractor.py      # Per-field extraction tests
├── test_chain_resolver.py       # Chain tracing tests
├── test_llm_client.py           # OpenAI client tests
├── test_models.py               # Pydantic model tests
└── TESTS.md                     # This documentation
```

## Test Categories

### Unit Tests
- Test individual functions and methods in isolation
- Use mocking to avoid external dependencies
- Fast execution (< 1 second per test)

**Marked with:** `@pytest.mark.unit`

### Integration Tests
- Test interaction between components
- May use real files from training_data
- Slower execution (1-5 seconds per test)

**Marked with:** `@pytest.mark.integration`

## Running Tests

### Run All Tests
```bash
pytest
```

### Run Specific Test File
```bash
pytest tests/test_document_parser.py
```

### Run Tests by Marker
```bash
# Only unit tests
pytest -m unit

# Only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"
```

### Run with Coverage
```bash
pytest --cov=. --cov-report=html
```

### Run Verbose
```bash
pytest -v
```

## Test Fixtures

### Training Data Fixtures
Available in `conftest.py`:
- `case_01_employment_simple` - Simple employment case
- `case_02_property_sale` - Property sale case
- `case_03_employment_property` - Combined employment + property
- `case_04_inheritance_partial` - Partial inheritance info
- `case_05_business_income_dividends` - Business + dividends
- `case_06_multigenerational_gift` - Gift chain
- `case_07_multiple_sources_hnw` - High net worth, multiple sources
- `case_08_joint_account` - Joint account holders
- `case_09_nested_inheritance` - Nested inheritance
- `case_10_international` - International complexity

### Holdout Data Fixtures
Edge cases:
- `case_11_vague_narrative` - Deliberately vague
- `case_12_divorce_chain` - Divorce settlement chain
- `case_13_lottery_gift` - Lottery + gift
- `case_14_insurance_inheritance` - Insurance + inheritance
- `case_15_business_earnout` - Business sale with earnout

### Mock Fixtures
- `mock_openai_client` - Mocked OpenAI API
- `mock_settings` - Mocked application settings
- `sample_narrative` - Sample SOW narrative
- `sample_extraction_result` - Sample extraction output

## Test Coverage Goals

| Module | Target Coverage | Current Status |
|--------|----------------|----------------|
| `extractor/document_parser.py` | 90%+ | ✅ |
| `extractor/sow_extractor.py` | 85%+ | ✅ |
| `extractor/field_extractor.py` | 85%+ | ✅ |
| `extractor/chain_resolver.py` | 80%+ | ✅ |
| `services/llm_client.py` | 90%+ | ✅ |
| `models/sow_types.py` | 95%+ | ✅ |
| `models/output_schema.py` | 95%+ | ✅ |

## Test Naming Conventions

```python
class TestModuleName:
    """Test suite for ModuleName."""
    
    def test_specific_functionality(self):
        """Test that specific functionality works correctly."""
        pass
    
    def test_edge_case_description(self):
        """Test edge case handling."""
        pass
```

## Parametrized Tests

Use `@pytest.mark.parametrize` for testing multiple inputs:

```python
@pytest.mark.parametrize("case_num,expected_count", [
    ("case_01_employment_simple", 2),
    ("case_02_property_sale", 2),
])
def test_multiple_cases(case_num, expected_count):
    """Test multiple cases with same logic."""
    pass
```

## Testing Best Practices

### 1. Arrange-Act-Assert Pattern
```python
def test_example():
    # Arrange: Set up test data
    parser = DocumentParser()
    
    # Act: Execute the code under test
    result = parser.parse(test_file)
    
    # Assert: Verify the outcome
    assert result is not None
```

### 2. Use Descriptive Test Names
- `test_parse_valid_docx` ✅
- `test_parser` ❌

### 3. Test One Thing Per Test
Each test should verify one specific behavior.

### 4. Use Fixtures for Reusable Setup
```python
@pytest.fixture
def configured_extractor():
    """Create pre-configured extractor."""
    return SOWExtractor(use_cache=False)
```

### 5. Mock External Dependencies
```python
@patch("services.llm_client.OpenAI")
def test_with_mock(mock_openai):
    """Test with mocked OpenAI client."""
    pass
```

## Test Data Mapping

Each test module maps to specific training cases:

### test_document_parser.py
- All cases: Tests .docx parsing

### test_sow_extractor.py
- `case_01`: Simple employment
- `case_05`: Business income/dividends
- `case_11`: Vague narrative (edge case)

### test_field_extractor.py
- `case_01`: High confidence extraction
- `case_11`: Low confidence extraction

### test_chain_resolver.py
- `case_06`: Multi-generational gift
- `case_09`: Nested inheritance

### test_llm_client.py
- Unit tests only (no specific cases)

### test_models.py
- Schema validation across all cases

## CI/CD Integration

### GitHub Actions Workflow
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run tests
        run: pytest --cov
```

## Troubleshooting

### Test Failures

**Import Errors:**
```bash
# Ensure package is in PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:${PWD}"
```

**Mock Not Working:**
- Check patch path matches actual import location
- Use `patch.object` for instance methods

**Fixture Not Found:**
- Ensure fixture is in `conftest.py` or imported
- Check fixture name spelling

### Debugging Tests

```bash
# Run with print statements visible
pytest -s

# Run with debugger on failure
pytest --pdb

# Run specific test with verbose output
pytest tests/test_llm_client.py::TestLLMClient::test_chat_completion -vv
```

## Related Documentation

- [extractor/EXTRACTOR.md](../extractor/EXTRACTOR.md) - Extraction logic
- [services/SERVICES.md](../services/SERVICES.md) - Service layer
- [models/MODELS.md](../models/MODELS.md) - Data models
- [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) - System architecture
