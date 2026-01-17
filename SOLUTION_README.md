# SOW Extraction Agent - Solution Documentation

## Overview

This is a **Knowledge-Base Driven Agentic System** for extracting structured Source of Wealth (SOW) information from unstructured client narratives. Built with a reasoning agent architecture that uses the knowledge base as its single source of truth, ensuring adaptability and consistency.

---

## Quick Start

```bash
# 1. Clone and navigate
cd wealth-agent

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 5. Run the application
streamlit run app.py

# 6. Run tests
pytest -v
```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up --build

# Or build manually
docker build -t sow-extraction-agent .
docker run -p 8501:8501 -e OPENAI_API_KEY=your-key sow-extraction-agent

# Access at http://localhost:8501
```

### Generate Outputs for All Cases

```bash
# Generate JSON outputs for all 15 cases
python generate_outputs.py

# Single case only
python generate_outputs.py --case 01

# Training cases only
python generate_outputs.py --training

# Holdout cases only  
python generate_outputs.py --holdout
```

---

## Architecture Overview

### System Design

```mermaid
flowchart TB
    subgraph UI["Streamlit UI Layer"]
        Upload[":material/upload_file: File Upload"]
        Preview[":material/description: Document Preview"]
        Results[":material/analytics: Results Table"]
        Export[":material/download: JSON Export"]
    end

    subgraph Agent["Reasoning Agent"]
        KB[(Knowledge Base)]
        Reasoner["SOWReasoningAgent"]
        Steps["Chain-of-Thought\nReasoning"]
    end

    subgraph LLM["LLM Layer"]
        GPT["GPT-4.1"]
        Cache["Response Cache"]
    end

    subgraph Models["Dynamic Models"]
        Factory["SOWModelFactory"]
        Pydantic["Pydantic Models"]
    end

    Upload --> |".docx bytes"| Parser["DocumentParser"]
    Parser --> |"narrative text"| Reasoner
    KB --> |"field requirements"| Reasoner
    Reasoner --> |"prompts"| GPT
    GPT --> |"structured output"| Reasoner
    Cache -.-> GPT
    Reasoner --> |"extraction"| Factory
    Factory --> |"validated"| Pydantic
    Pydantic --> Results
    Results --> Export
    Preview --> |"mammoth HTML"| UI
```

### Knowledge-Base Driven Design

The system is designed around a **single source of truth** principle:

```mermaid
flowchart LR
    subgraph KB["knowledge_base/sow_requirements.json"]
        Types["11 SOW Types"]
        Fields["Required Fields"]
        Validation["Validation Rules"]
    end

    KB --> |"runtime loading"| KBClass["KnowledgeBase Class"]
    KBClass --> |"generates"| Models["Pydantic Models"]
    KBClass --> |"informs"| Prompts["LLM Prompts"]
    KBClass --> |"validates"| Extraction["Field Extraction"]
    KBClass --> |"calculates"| Scores["Completeness Scores"]
```

**Benefits:**
- Add new SOW types by editing JSON only
- No code changes needed for field updates
- Consistent validation across pipeline

---

## Deliverables Checklist

### Streamlit Application
| Feature | Status | Implementation |
|---------|--------|----------------|
| File upload (.docx) | Done | `st.file_uploader` with batch support |
| Extraction results display | Done | Side-by-side table format with Material Icons |
| Missing field highlighting | Done | Red X markers with "Missing" label |
| Completeness scoring | Done | Progress bars + percentage metrics |
| Follow-up questions | Done | Generated based on missing fields |
| JSON export | Done | Download button with formatted output |
| Professional UI | Done | Material Icons, clean CSS, responsive layout |

### Code Quality
| Requirement | Status | Evidence |
|-------------|--------|----------|
| Type hints | Done | All functions typed |
| Docstrings | Done | Google-style docstrings |
| Error handling | Done | Try/except with logging |
| No hardcoded values | Done | `config/settings.py` |
| Logging | Done | Python `logging` module |
| PEP 8 compliance | Done | Black + isort formatting |
| Modular design | Done | Separation of concerns |

### Testing
| Test Suite | Count | Coverage |
|------------|-------|----------|
| Reasoning Agent | 26 | All 10 training cases |
| Knowledge Base | 8 | Model generation, validation |
| Document Parser | 5 | Parsing, edge cases |
| Models | 10 | Pydantic validation |
| **Total** | **68** | Core extraction logic |

Run tests:
```bash
pytest -v                    # All tests
pytest -v -k "reasoning"     # Agent tests only
pytest --cov=. --cov-report=html  # Coverage report
```

### Bonus Features
| Feature | Status | Description |
|---------|--------|-------------|
| Caching | ✅ Done | File-based LLM response cache |
| Batch processing | ✅ Done | Multi-file upload with tabs |
| Comparison view | ✅ Done | Document LEFT, results RIGHT |
| Confidence scores | ✅ Done | Per-source completeness |
| Containerisation | ✅ Done | Dockerfile + docker-compose |
| CI/CD | ✅ Done | GitHub Actions workflow |
| Live reasoning | ✅ Done | Spinner shows agent steps |

---

## Project Structure

```
wealth-agent/
├── app.py                      # Streamlit application
├── generate_outputs.py         # Batch output generation script
├── requirements.txt            # Dependencies (pinned versions)
├── .env.example               # Environment template
├── Dockerfile                 # Container image
├── docker-compose.yml         # Docker orchestration
│
├── .github/workflows/         # CI/CD
│   └── ci.yml                # GitHub Actions pipeline
│
├── agents/                    # Agentic extraction
│   ├── reasoning_agent.py     # SOWReasoningAgent (main)
│   ├── state.py              # Agent state management
│   ├── tools.py              # Agent tools
│   └── AGENTS.md             # Documentation
│
├── models/                    # Data models
│   ├── kb_models.py          # KB-driven dynamic models
│   ├── output_schema.py      # Output JSON schema
│   └── MODELS.md             # Documentation
│
├── config/                    # Configuration
│   ├── settings.py           # Pydantic settings
│   ├── prompts.py            # LLM prompt templates
│   └── CONFIG.md             # Documentation
│
├── extractor/                 # Document processing
│   ├── document_parser.py    # .docx parsing (mammoth)
│   └── EXTRACTOR.md          # Documentation
│
├── services/                  # External services
│   ├── llm_client.py         # OpenAI GPT-4.1 client
│   ├── cache_service.py      # Response caching
│   └── SERVICES.md           # Documentation
│
├── knowledge_base/            # Source of truth
│   └── sow_requirements.json # 11 SOW type definitions
│
├── tests/                     # Test suite
│   ├── test_reasoning_agent.py  # 26 agent tests
│   ├── test_knowledge_base.py   # KB tests
│   └── conftest.py             # Fixtures
│
├── training_data/             # 10 training cases
│   └── case_XX_*/            # input_narrative.docx + expected_output.json
│
├── holdout_data/              # 5 holdout cases
│   └── case_XX_*/            # For evaluation
│
├── generated_outputs/         # Our extraction outputs
│   └── case_XX_*_output.json # Generated by generate_outputs.py
│
└── docs/                      # Architecture docs
    ├── ARCHITECTURE.md        # System architecture
    └── QUICK_START.md         # Setup guide
```

---

## Technical Decisions

### Why Agentic Architecture?

```mermaid
flowchart LR
    subgraph Old["Classic Pipeline"]
        P1["Parse"] --> P2["Extract"]
        P2 --> P3["Validate"]
        P3 --> P4["Format"]
    end

    subgraph New["Reasoning Agent"]
        R1["Read KB"] --> R2["Reason about narrative"]
        R2 --> R3["Identify sources"]
        R3 --> R4["Extract with context"]
        R4 --> R5["Self-validate"]
    end
```

**Reasoning Agent Advantages:**
1. **Adaptability** - Add SOW types without code changes
2. **Context awareness** - Understands relationships between sources
3. **Self-correction** - Can reason about missing fields
4. **Transparency** - Reasoning steps are logged

### Why KB-Driven Models?

```python
# Traditional: Hardcoded models
class EmploymentIncomeModel(BaseModel):
    employer_name: str
    job_title: str
    # ... 10+ fields per type × 11 types = maintenance nightmare

# KB-Driven: Dynamic generation
kb = get_kb()
EmploymentModel = kb.create_model("employment_income")
# Fields loaded from JSON, updated without code changes
```

### Why mammoth for Document Preview?

```python
# Preserves formatting in HTML preview
result = mammoth.convert_to_html(io.BytesIO(document_bytes))
html_content = result.value  # Renders bold, italic, lists properly
```

---

## Extraction Flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit
    participant A as ReasoningAgent
    participant KB as KnowledgeBase
    participant LLM as GPT-4.1
    participant M as Models

    U->>UI: Upload .docx files
    UI->>UI: Parse with mammoth
    UI->>A: extract(narrative, case_id)
    
    A->>KB: Get SOW type definitions
    KB-->>A: 11 types with required fields
    
    A->>LLM: Identify sources (prompt 1)
    LLM-->>A: Source types found
    
    loop For each source type
        A->>LLM: Extract fields (prompt 2)
        LLM-->>A: Structured fields
        A->>M: Validate with Pydantic
        M-->>A: ExtractedSource
    end
    
    A->>A: Calculate completeness scores
    A->>A: Generate follow-up questions
    A-->>UI: AgentExtractionResult
    
    UI->>U: Display results + export
```

---

## Known Limitations & Trade-offs

### Limitations

| Limitation | Mitigation |
|------------|------------|
| Single LLM dependency (GPT-4.1) | Abstracted via `llm_client.py` for easy swap |
| English narratives only | Prompts could be localized |
| No OCR support | Only .docx text extraction |
| Synchronous processing | Could add async for large batches |

### Trade-offs Made

| Decision | Trade-off | Rationale |
|----------|-----------|-----------|
| KB-driven models | Slight runtime overhead | Flexibility > performance |
| File-based cache | Not distributed | Simple deployment, no Redis needed |
| Reasoning agent | More LLM calls | Better accuracy, transparency |
| No confidence percentages | Less granular | Avoid hallucinated confidence values |

---

## Sample Screenshots

### Upload View
- Clean file uploader with batch support
- Material Icons for professional look
- Document count indicator

### Extraction View
- Side-by-side layout: Document LEFT, Results RIGHT
- Live spinner showing agent reasoning steps
- Expandable reasoning panel

### Results Table
- Green checkmarks for extracted fields
- Red X marks for missing fields with "Missing" label
- Completeness progress bar per source
- Follow-up questions section

### Export
- Download JSON button
- Preview JSON inline

---

## Prompt Engineering Strategy

### Multi-Step Reasoning

1. **Source Identification Prompt**
   - Lists all SOW types from KB
   - Asks LLM to identify which are present
   - Returns list of source_type strings

2. **Field Extraction Prompt** (per source)
   - Provides KB fields for that specific type
   - Asks for structured JSON extraction
   - Emphasizes "null if not stated"

3. **Follow-up Generation Prompt**
   - Reviews missing fields
   - Generates client-friendly questions
   - Prioritizes by importance

### Key Prompt Principles

```
[+] Explicit field definitions from KB
[+] "null if not stated" to prevent hallucination
[+] JSON mode for structured output
[+] Chain-of-thought for complex cases
[-] No confidence percentages (unreliable)
```

---

## Configuration

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-...

# Optional
LLM_MODEL=gpt-4.1              # Default model
LLM_TEMPERATURE=0.0            # Deterministic output
CACHE_ENABLED=true             # File-based caching
CACHE_TTL_HOURS=24             # Cache expiration
LOG_LEVEL=INFO                 # Logging verbosity
```

### Modifying SOW Types

Edit `knowledge_base/sow_requirements.json`:

```json
{
  "source_types": {
    "new_source_type": {
      "display_name": "New Source Type",
      "description": "Description for prompts",
      "required_fields": {
        "field_name": {
          "type": "string",
          "description": "What this field captures",
          "required": true
        }
      }
    }
  }
}
```

No code changes needed - the agent will automatically:
- Include new type in identification prompts
- Generate Pydantic model at runtime
- Validate extracted fields
- Calculate completeness

---

## Running Tests

```bash
# All tests (68 total)
pytest -v

# Specific test files
pytest tests/test_reasoning_agent.py -v  # 26 tests
pytest tests/test_knowledge_base.py -v   # 8 tests

# With coverage
pytest --cov=. --cov-report=html
open htmlcov/index.html

# Run against specific training case
pytest -v -k "case_01"
```

---

## Deployment

### Local Development
```bash
streamlit run app.py
```

### Docker (Optional)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501"]
```

---

## Contact

For questions about this implementation, please review:
- [ARCHITECTURE.md](docs/ARCHITECTURE.md) - System design details
- [AGENTS.md](agents/AGENTS.md) - Agent implementation
- [MODELS.md](models/MODELS.md) - Data model documentation
