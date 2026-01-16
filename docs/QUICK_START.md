# SOW Extraction Agent - Quick Start Guide

## Project Overview

The **SOW Extraction Agent** is an AI-powered Streamlit application that extracts structured Source of Wealth (SOW) information from client narratives (.docx files) using a **Knowledge-Base Driven Reasoning Agent** with GPT-4.1.

### Key Features

- **Knowledge-Base Driven** - All SOW types and field requirements loaded from JSON
- **Reasoning Agent** - Chain-of-thought extraction with step-by-step reasoning
- **Batch Processing** - Upload and process multiple documents
- **Live Progress** - Spinner shows agent reasoning steps in real-time
- **Side-by-Side View** - Document preview LEFT, results table RIGHT
- **LLM Response Caching** - File-based caching reduces API costs
- **JSON Export** - Download structured extraction results
- **Professional UI** - Material Icons, clean design

## Project Structure

```
wealth-agent/
├── app.py                      # Streamlit UI entry point
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── SOLUTION_README.md          # Solution documentation
│
├── agents/                     # Agentic extraction system
│   ├── reasoning_agent.py     # SOWReasoningAgent (main)
│   ├── orchestrator.py        # Legacy orchestrator
│   ├── base_agent.py          # Base agent class
│   └── AGENTS.md              # Agent documentation
│
├── models/                     # Pydantic data models
│   ├── kb_models.py           # KB-driven dynamic models
│   ├── sow_types.py           # SOW type definitions
│   ├── output_schema.py       # Output schema
│   ├── confidence.py          # Confidence models
│   └── MODELS.md              # Model documentation
│
├── config/                     # Configuration & prompts
│   ├── settings.py            # Pydantic settings
│   ├── prompts.py             # GPT-4.1 prompts
│   └── CONFIG.md              # Configuration docs
│
├── extractor/                  # Document parsing
│   ├── document_parser.py     # .docx parsing
│   └── EXTRACTOR.md           # Extractor docs
│
├── services/                   # External integrations
│   ├── llm_client.py          # OpenAI GPT-4.1 client
│   ├── cache_service.py       # LLM caching
│   └── SERVICES.md            # Service docs
│
├── utils/                      # Helper utilities
│   ├── validators.py          # Input validation
│   ├── formatters.py          # Output formatting
│   ├── knowledge_base_validator.py
│   └── UTILS.md               # Utility docs
│
├── tests/                      # Test suite (68 tests)
│   ├── conftest.py            # Pytest fixtures
│   ├── test_reasoning_agent.py # 26 agent tests
│   ├── test_knowledge_base.py # KB tests
│   ├── test_document_parser.py
│   ├── test_models.py
│   └── TESTS.md               # Testing docs
│
├── docs/                       # Architecture documentation
│   ├── ARCHITECTURE.md        # System architecture (Mermaid)
│   ├── KNOWLEDGE_BASE_INTEGRATION.md
│   ├── architecture.excalidraw
│   └── component_diagrams/
│
├── knowledge_base/             # Source of truth
│   ├── sow_requirements.json  # 11 SOW type definitions
│   └── sow_requirements_reference.md
│
├── training_data/              # 10 training cases
│   └── case_*/
│       ├── input_narrative.docx
│       └── expected_output.json
│
└── holdout_data/               # 5 holdout cases
    └── case_*/
        └── expected_output.json
```

## Quick Start

### 1. Setup Environment

```bash
# Navigate to project directory
cd wealth-agent

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your OpenAI API key
OPENAI_API_KEY=sk-your-key-here
```

### 3. Run Application

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

### 4. Run Tests

```bash
# All 68 tests
pytest -v

# Just agent tests
pytest tests/test_reasoning_agent.py -v

# With coverage
pytest --cov=. --cov-report=html
```

## Usage

### Single File Extraction

1. Upload a `.docx` file containing a SOW narrative
2. Click "Extract All"
3. Watch the agent reasoning steps in the spinner
4. Review results in the side-by-side view
5. Export as JSON

### Batch Processing

1. Upload multiple `.docx` files at once
2. Click "Extract All" to process all files
3. Navigate results using tabs (one per file)
4. Each file has its own document preview and results table

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Streamlit UI                             │
│  Upload → Document Preview │ Results Table → JSON Export        │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SOWReasoningAgent                            │
│  • Loads field requirements from Knowledge Base                 │
│  • Identifies sources via LLM                                   │
│  • Extracts fields per source using KB schema                   │
│  • Validates and calculates completeness                        │
│  • Generates follow-up questions for missing fields             │
└─────────────────────────────────────────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  KnowledgeBase   │ │    LLM Client    │ │  Cache Service   │
│  (JSON source    │ │  (GPT-4.1 API)   │ │  (File-based)    │
│   of truth)      │ │                  │ │                  │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

## Key Components

### SOWReasoningAgent

The main extraction engine that uses chain-of-thought reasoning:

```python
from agents import get_reasoning_agent

agent = get_reasoning_agent()
result = agent.extract(
    narrative="John is a software engineer at Google...",
    case_id="CASE_001",
    on_step=lambda step: print(step)  # Live progress callback
)

# Access results
print(result.sources)  # List of ExtractedSource
print(result.calculate_summary())  # Completeness stats
```

### KnowledgeBase

Dynamic model generation from JSON:

```python
from models import get_kb

kb = get_kb()

# Get all SOW types
types = kb.get_all_sow_types()  # ['employment_income', 'business_income', ...]

# Get required fields for a type
fields = kb.get_required_fields('employment_income')

# Create Pydantic model dynamically
Model = kb.create_model('employment_income')
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | - | OpenAI API key |
| `LLM_MODEL` | No | `gpt-4.1` | Model to use |
| `LLM_TEMPERATURE` | No | `0.0` | Temperature (0 = deterministic) |
| `CACHE_ENABLED` | No | `true` | Enable response caching |
| `CACHE_TTL_HOURS` | No | `24` | Cache expiration |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity |

## Troubleshooting

### API Key Issues
```bash
# Verify key is set
echo $OPENAI_API_KEY

# Check .env file exists
cat .env
```

### Import Errors
```bash
# Ensure virtual environment is active
source .venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Test Failures
```bash
# Run with verbose output
pytest -v --tb=long

# Run specific test
pytest tests/test_reasoning_agent.py::TestKnowledgeBase -v
```

## Related Documentation

- [SOLUTION_README.md](../SOLUTION_README.md) - Complete solution documentation
- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture with Mermaid diagrams
- [agents/AGENTS.md](../agents/AGENTS.md) - Agent implementation details
- [models/MODELS.md](../models/MODELS.md) - Data model documentation
