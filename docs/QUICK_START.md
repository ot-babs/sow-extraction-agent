# SOW Extraction Agent - Quick Start Guide

## Project Overview

The **SOW Extraction Agent** is an AI-powered Streamlit application that extracts structured Source of Wealth (SOW) information from client narratives (.docx files) using GPT-4.1, with features including:

- 🎯 **Per-field confidence scoring** (high/medium/low)
- 🔗 **Source chain tracing** for inheritance and gifts
- 📊 **Batch processing** with progress tracking
- 🔄 **LLM response caching** for cost optimization
- 📋 **Side-by-side comparison** view
- 📤 **JSON export** functionality

## Project Structure

```
wealth-agent/
├── app.py                      # Streamlit UI entry point
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── README.md                   # Main documentation
├── config/                     # Configuration & prompts
│   ├── settings.py            # Pydantic settings
│   ├── prompts.py             # GPT-4.1 prompts
│   └── CONFIG.md              # Configuration docs
├── extractor/                  # Core extraction logic
│   ├── document_parser.py     # .docx parsing
│   ├── sow_extractor.py       # Main orchestrator
│   ├── field_extractor.py     # Confidence scoring
│   ├── chain_resolver.py      # Chain tracing
│   └── EXTRACTOR.md           # Extractor docs
├── models/                     # Pydantic data models
│   ├── sow_types.py           # 11 SOW type models
│   ├── output_schema.py       # Output schema
│   ├── confidence.py          # Confidence models
│   └── MODELS.md              # Model docs
├── services/                   # External integrations
│   ├── llm_client.py          # OpenAI GPT-4.1 client
│   ├── cache_service.py       # LLM caching
│   └── SERVICES.md            # Service docs
├── utils/                      # Helper utilities
│   ├── validators.py          # Input validation
│   ├── formatters.py          # Output formatting
│   └── UTILS.md               # Utility docs
├── tests/                      # Comprehensive test suite
│   ├── conftest.py            # Pytest fixtures
│   ├── test_document_parser.py
│   ├── test_sow_extractor.py
│   ├── test_field_extractor.py
│   ├── test_chain_resolver.py
│   ├── test_llm_client.py
│   ├── test_models.py
│   └── TESTS.md               # Testing docs
├── docs/                       # Architecture documentation
│   ├── ARCHITECTURE.md        # System architecture
│   ├── architecture.excalidraw # Main diagram
│   └── component_diagrams/    # Component-level diagrams
├── knowledge_base/             # SOW requirements reference
│   ├── sow_requirements.json
│   └── sow_requirements_reference.md
├── training_data/              # Training cases (case_01 - case_10)
│   └── case_*/
│       ├── input_narrative.docx
│       └── expected_output.json
├── holdout_data/               # Holdout test cases (case_11 - case_15)
│   └── case_*/
│       ├── input_narrative.docx
│       └── expected_output.json
└── outputs/                    # Generated extraction outputs
```

## Quick Start

### 1. Clone and Setup

```bash
# Navigate to project directory
cd /path/to/wealth-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your API key
nano .env  # or use your preferred editor
```

**Required settings in .env:**
```bash
OPENAI_API_KEY=sk-your-actual-api-key-here
```

### 3. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

## Running Tests

### Install Test Dependencies (already in requirements.txt)
```bash
pip install pytest pytest-cov pytest-mock
```

### Run All Tests
```bash
pytest
```

### Run with Coverage
```bash
pytest --cov=. --cov-report=html
open htmlcov/index.html  # View coverage report
```

### Run Specific Test Categories
```bash
# Unit tests only
pytest -m unit

# Integration tests only
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Specific test file
pytest tests/test_sow_extractor.py

# Specific test
pytest tests/test_sow_extractor.py::TestSOWExtractor::test_extract_returns_extraction_output -v
```

## Using the Application

### Single File Extraction

1. Click **"Browse files"** in the sidebar
2. Select a `.docx` file containing SOW narrative
3. Click **"Extract SOW Information"**
4. View results with confidence scoring
5. Export to JSON if needed

### Batch Processing

1. Switch to **"Batch Processing"** tab
2. Upload multiple `.docx` files
3. Click **"Process All Files"**
4. Monitor progress bar
5. Review individual results
6. Export batch results

### Side-by-Side Comparison

1. After extraction, click **"Show Side-by-Side View"**
2. View original narrative alongside extracted JSON
3. Verify completeness and accuracy

## Testing Against Training Cases

The project includes 15 test cases (10 training + 5 holdout):

### Training Cases (case_01 - case_10)

| Case | Complexity | Description |
|------|-----------|-------------|
| case_01 | Simple | Employment only |
| case_02 | Simple | Property sale |
| case_03 | Medium | Employment + property |
| case_04 | Medium | Inheritance (partial) |
| case_05 | Medium | Business income + dividends |
| case_06 | Medium | Multi-generational gift |
| case_07 | Complex | Multiple sources (HNW) |
| case_08 | Complex | Joint account |
| case_09 | Complex | Nested inheritance |
| case_10 | Complex | International complexity |

### Holdout Cases (case_11 - case_15)

| Case | Type | Description |
|------|------|-------------|
| case_11 | Edge | Vague narrative |
| case_12 | Edge | Divorce chain |
| case_13 | Edge | Lottery + gift |
| case_14 | Edge | Insurance + inheritance |
| case_15 | Edge | Business earnout |

### Run Test Against Specific Case

```bash
# Test case_01
pytest tests/test_sow_extractor.py::TestSOWExtractorWithTrainingData::test_case_01_employment_extraction -v

# Test all cases
pytest tests/test_sow_extractor.py::TestSOWExtractorWithTrainingData -v
```

## Key Features Explained

### 1. Confidence Scoring

Each extracted field receives a confidence score:

- **High (0.8-1.0):** Information explicitly stated
- **Medium (0.5-0.79):** Information implied or partial
- **Low (0.0-0.49):** Information vague or uncertain

**Example:**
```python
{
  "employer_name": "TechCorp",
  "field_confidences": {
    "employer_name": {
      "confidence_score": 0.95,
      "confidence_level": "high",
      "reasoning": "Explicitly stated in text"
    }
  }
}
```

### 2. Chain Resolution

Traces inheritance and gift chains to ultimate source:

**Example:**
```
Client inherited from Father
  ↓
Father inherited from Grandfather
  ↓
Grandfather earned via Business Sale
  ↓
Ultimate Source: Sale of Business
```

### 3. LLM Caching

Responses are cached to reduce costs:

- Cache location: `.cache/llm_responses/`
- Cache key: Hash of prompt + model + temperature
- TTL: 24 hours (configurable)
- Saves ~80% on API costs for repeated queries

### 4. Completeness Scoring

Overall completeness calculated as:
```
completeness_score = (fields_present / required_fields_total) * confidence_adjustment
```

## Configuration Options

### Settings in .env

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *required* | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4.1` | Model for extraction |
| `OPENAI_TEMPERATURE` | `0.1` | Response temperature |
| `CACHE_ENABLED` | `true` | Enable caching |
| `CACHE_TTL_HOURS` | `24` | Cache expiration |
| `LOG_LEVEL` | `INFO` | Logging level |

See [.env.example](.env.example) for full list.

## Architecture Overview

```
User Upload (.docx)
    ↓
DocumentParser (extract text)
    ↓
LLMClient (GPT-4.1 extraction) ← Cache Service
    ↓
FieldExtractor (confidence scoring)
    ↓
ChainResolver (trace inheritance/gifts)
    ↓
Output (JSON with confidence)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed architecture.

## Documentation Map

| Document | Purpose |
|----------|---------|
| [README.md](README.md) | Main project documentation |
| [QUICK_START.md](docs/QUICK_START.md) | This guide |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture |
| [config/CONFIG.md](config/CONFIG.md) | Configuration details |
| [extractor/EXTRACTOR.md](extractor/EXTRACTOR.md) | Extraction logic |
| [models/MODELS.md](models/MODELS.md) | Data models |
| [services/SERVICES.md](services/SERVICES.md) | Service layer |
| [utils/UTILS.md](utils/UTILS.md) | Utilities |
| [tests/TESTS.md](tests/TESTS.md) | Testing guide |

## Common Tasks

### Add a New SOW Type

1. Update `knowledge_base/sow_requirements.json`
2. Create model in `models/sow_types.py`
3. Update `SOWType` enum
4. Add test case to `training_data/`
5. Write tests in `tests/test_models.py`

### Modify Extraction Prompt

1. Edit `config/prompts.py`
2. Update relevant prompt template
3. Test with training cases
4. Update `config/CONFIG.md` if needed

### Add New Test Case

1. Create directory: `training_data/case_XX_description/`
2. Add `input_narrative.docx`
3. Create `expected_output.json`
4. Add fixture to `tests/conftest.py`
5. Write test in relevant test file

## Troubleshooting

### Common Issues

**"OpenAI API key is required"**
- Ensure `.env` file exists with `OPENAI_API_KEY` set
- Check API key is valid

**"No module named 'config'"**
- Ensure you're in project root directory
- Activate virtual environment

**Tests failing on import**
```bash
# Add project to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:${PWD}"
pytest
```

**Streamlit port already in use**
```bash
# Use different port
streamlit run app.py --server.port 8502
```

## Performance Tips

1. **Enable caching:** Set `CACHE_ENABLED=true` (default)
2. **Batch processing:** Process multiple files at once
3. **Temperature:** Keep low (0.1) for consistency
4. **Max tokens:** Adjust based on narrative length

## Next Steps

- [ ] Run all tests: `pytest`
- [ ] Try single file extraction with case_01
- [ ] Test batch processing with multiple cases
- [ ] Review architecture documentation
- [ ] Explore Excalidraw diagrams

## Support and Resources

- **Documentation:** See `docs/` directory
- **Issues:** Check test output for specific errors
- **Architecture:** Review `docs/ARCHITECTURE.md`
- **API Reference:** OpenAI GPT-4.1 documentation

---

**Ready to start?** Run `streamlit run app.py` and upload your first .docx file!
