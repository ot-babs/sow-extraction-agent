# SOW Extraction Agent - Architecture

## System Overview

The SOW Extraction Agent is a **Knowledge-Base Driven Agentic System** that extracts structured Source of Wealth (SOW) information from unstructured client narratives (.docx files) using GPT-4.1, with comprehensive validation, completeness scoring, and chain tracing capabilities.

## High-Level Architecture

```mermaid
flowchart TB
    subgraph UI["Streamlit UI Layer"]
        Upload["File Upload\n(batch support)"]
        DocPreview["Document Preview\n(mammoth HTML)"]
        Results["Results Table\n(Material Icons)"]
        Export["JSON Export"]
    end

    subgraph Agent["Reasoning Agent Layer"]
        RA["SOWReasoningAgent"]
        KB[(Knowledge Base\nsow_requirements.json)]
        Steps["Chain-of-Thought\nReasoning Steps"]
    end

    subgraph Services["Service Layer"]
        LLM["LLM Client\n(GPT-4.1)"]
        Cache["Cache Service\n(File-based)"]
        Parser["Document Parser\n(.docx → text)"]
    end

    subgraph Models["Model Layer"]
        Factory["SOWModelFactory"]
        Dynamic["Dynamic Pydantic Models"]
        Output["AgentExtractionResult"]
    end

    Upload --> Parser
    Parser --> RA
    KB --> RA
    RA --> LLM
    LLM <-.-> Cache
    RA --> Factory
    Factory --> Dynamic
    Dynamic --> Output
    Output --> Results
    DocPreview --> UI
    Results --> Export
```

## Knowledge-Base Driven Design

The system uses a **single source of truth** principle where all SOW type definitions come from the knowledge base:

```mermaid
flowchart LR
    subgraph KB["knowledge_base/sow_requirements.json"]
        Types["11 SOW Types"]
        Fields["Required Fields"]
        Meta["Display Names\n& Descriptions"]
    end

    KB --> |"load at runtime"| KBClass["KnowledgeBase\nClass"]
    
    KBClass --> |"generates"| Models["Pydantic Models\n(no hardcoding)"]
    KBClass --> |"informs"| Prompts["LLM Prompts\n(field lists)"]
    KBClass --> |"validates"| Extraction["Field Extraction\n(per-source)"]
    KBClass --> |"calculates"| Scores["Completeness\nScores"]
```

**Benefits:**
- Add new SOW types by editing JSON only
- No code changes needed for field updates
- Consistent validation across entire pipeline

## Component Architecture

### 1. Presentation Layer (`app.py`)

**Responsibility:** User interface and interaction

```mermaid
flowchart LR
    subgraph Streamlit["app.py"]
        Header["Header\n(Material Icons)"]
        Sidebar["Sidebar\n(Settings, KB Reference)"]
        
        subgraph Main["Main Content"]
            UploadView["Upload Section\n(batch files)"]
            TabView["Tabbed Results\n(per file)"]
            
            subgraph SplitView["Side-by-Side Layout"]
                Doc["Document Panel\n(formatted/plain)"]
                Res["Results Panel\n(table format)"]
            end
        end
    end
```

**Key Features:**
- Batch file upload with progress
- Live spinner showing agent reasoning steps
- Side-by-side document vs. results view
- Material Icons throughout (no emojis)
- Collapsible reasoning panel

### 2. Agent Layer (`agents/`)

**Responsibility:** Core extraction logic with reasoning

```mermaid
flowchart TB
    subgraph ReasoningAgent["SOWReasoningAgent"]
        Init["Initialize with KB"]
        
        subgraph Extract["extract() Method"]
            Step1["1. Load KB field definitions"]
            Step2["2. Identify source types in narrative"]
            Step3["3. Extract fields per source"]
            Step4["4. Validate against KB schema"]
            Step5["5. Calculate completeness"]
            Step6["6. Generate follow-up questions"]
        end
        
        Callback["on_step callback\n(UI updates)"]
    end
    
    Init --> Extract
    Step1 --> Step2 --> Step3 --> Step4 --> Step5 --> Step6
    Extract -.-> Callback
```

**Key Files:**
- `reasoning_agent.py` - SOWReasoningAgent implementation
- `AGENTS.md` - Documentation

### 3. Model Layer (`models/`)

**Responsibility:** Data structures and validation

```mermaid
classDiagram
    class KnowledgeBase {
        +Dict source_types
        +get_all_sow_types()
        +get_required_fields(type)
        +get_display_name(type)
        +create_model(type)
    }
    
    class SOWModelFactory {
        +create_model(kb, type)
        +validate_fields(data, type)
    }
    
    class AgentExtractionResult {
        +str case_id
        +Dict account_holder
        +List~ExtractedSource~ sources
        +List follow_up_questions
        +calculate_summary()
        +to_output_json()
    }
    
    class ExtractedSource {
        +str source_type
        +str source_id
        +str description
        +Dict extracted_fields
        +List missing_fields
        +float completeness_score
    }
    
    KnowledgeBase --> SOWModelFactory
    SOWModelFactory --> AgentExtractionResult
    AgentExtractionResult --> ExtractedSource
```

**Key Files:**
- `kb_models.py` - KB-driven dynamic models
- `output_schema.py` - Output JSON schema
- `MODELS.md` - Documentation

### 4. Service Layer (`services/`)

**Responsibility:** External integrations

```mermaid
flowchart LR
    subgraph LLMClient["llm_client.py"]
        OpenAI["OpenAI API"]
        Retry["Retry Logic\n(exponential backoff)"]
        Parse["Response Parsing"]
    end
    
    subgraph CacheService["cache_service.py"]
        Hash["Prompt Hashing"]
        Store["File Storage\n(.cache/)"]
        TTL["TTL Management"]
    end
    
    subgraph DocParser["document_parser.py"]
        DOCX["python-docx"]
        Mammoth["mammoth\n(HTML preview)"]
        Text["Text Extraction"]
    end
    
    LLMClient <--> CacheService
```

### 5. Configuration Layer (`config/`)

**Responsibility:** Application settings

```mermaid
flowchart TB
    subgraph Config["config/"]
        Settings["settings.py\n(Pydantic Settings)"]
        Prompts["prompts.py\n(LLM Templates)"]
    end
    
    subgraph Env[".env"]
        API["OPENAI_API_KEY"]
        Model["LLM_MODEL"]
        Temp["LLM_TEMPERATURE"]
        Cache["CACHE_ENABLED"]
    end
    
    Env --> Settings
    Settings --> App["Application"]
    Prompts --> Agent["ReasoningAgent"]
```

## Data Flow

### Single File Extraction

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit
    participant P as DocumentParser
    participant A as ReasoningAgent
    participant KB as KnowledgeBase
    participant LLM as GPT-4.1
    participant C as Cache

    U->>UI: Upload .docx
    UI->>P: Parse document
    P-->>UI: narrative text
    
    UI->>A: extract(narrative, case_id, on_step)
    
    A->>KB: get_all_sow_types()
    KB-->>A: 11 types + fields
    
    A->>UI: on_step("Identifying sources...")
    A->>C: Check cache
    alt Cache hit
        C-->>A: Cached response
    else Cache miss
        A->>LLM: Identify sources prompt
        LLM-->>A: Source types
        A->>C: Store in cache
    end
    
    loop For each source
        A->>UI: on_step("Extracting {type}...")
        A->>LLM: Extract fields prompt
        LLM-->>A: Structured fields
        A->>A: Validate with Pydantic
    end
    
    A->>A: Calculate completeness
    A->>A: Generate follow-ups
    A-->>UI: AgentExtractionResult
    
    UI->>U: Display results
```

### Batch Processing

```mermaid
flowchart TB
    Upload["Upload Multiple Files"]
    
    subgraph ForEach["For Each File"]
        Status["st.status spinner"]
        Parse["Parse .docx"]
        Extract["Agent.extract()"]
        Store["Store result"]
        
        Status --> Parse --> Extract --> Store
    end
    
    Upload --> ForEach
    ForEach --> Tabs["Tabbed Results View"]
    Tabs --> Export["Export All"]
```

## Caching Strategy

```mermaid
flowchart TB
    Request["LLM Request"]
    
    Hash["Generate Cache Key\nsha256(prompt + model + temp)"]
    
    Check{"Cache\nExists?"}
    
    subgraph Hit["Cache Hit"]
        Load["Load from .cache/"]
        Return1["Return cached response"]
    end
    
    subgraph Miss["Cache Miss"]
        Call["Call OpenAI API"]
        Save["Save to .cache/"]
        Return2["Return fresh response"]
    end
    
    Request --> Hash --> Check
    Check -->|Yes| Hit
    Check -->|No| Miss
```

**Cache Location:** `.cache/llm_responses/`

**TTL Management:** Configurable via `CACHE_TTL_HOURS` (default: 24)

## Completeness Scoring

```mermaid
flowchart LR
    subgraph Input["Extracted Source"]
        Fields["extracted_fields dict"]
        Type["source_type"]
    end
    
    subgraph KB["Knowledge Base"]
        Required["required_fields for type"]
    end
    
    subgraph Calc["Calculation"]
        Count["Count non-null fields"]
        Total["Total required fields"]
        Score["completeness_score =\nfilled / total"]
    end
    
    Input --> Calc
    KB --> Calc
    Calc --> Output["0.0 - 1.0 score"]
```

## Error Handling

```mermaid
flowchart TB
    subgraph Errors["Error Types"]
        Input["Input Errors\n(invalid files)"]
        Parse["Parse Errors\n(corrupted .docx)"]
        API["API Errors\n(rate limits, timeouts)"]
        Valid["Validation Errors\n(schema mismatch)"]
    end
    
    subgraph Handling["Handling Strategy"]
        Validate["Validate early"]
        Retry["Retry with backoff"]
        Graceful["Graceful degradation"]
        Log["Log for debugging"]
    end
    
    Input --> Validate
    Parse --> Graceful
    API --> Retry
    Valid --> Log
```

### Retry Strategy

```python
@retry(
    retry=retry_if_exception_type((RateLimitError, APITimeoutError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
)
```

## Testing Strategy

```mermaid
flowchart TB
    subgraph Tests["Test Suite (68 tests)"]
        Agent["test_reasoning_agent.py\n26 tests"]
        KB["test_knowledge_base.py\n8 tests"]
        Parser["test_document_parser.py\n5 tests"]
        Models["test_models.py\n10 tests"]
        Other["Other tests\n19 tests"]
    end
    
    subgraph Data["Test Data"]
        Training["training_data/\n10 cases"]
        Holdout["holdout_data/\n5 cases"]
    end
    
    Training --> Agent
    Data --> Tests
```

**Run Tests:**
```bash
pytest -v                           # All tests
pytest tests/test_reasoning_agent.py -v  # Agent tests
pytest --cov=. --cov-report=html    # Coverage report
```

## Deployment

### Local Development

```bash
# Setup
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Run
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
CMD ["streamlit", "run", "app.py"]
```

## Security Considerations

| Concern | Mitigation |
|---------|------------|
| API Key exposure | `.env` file, not committed |
| File upload attacks | Type validation, size limits |
| Data privacy | No persistent storage, cache clearable |
| LLM prompt injection | Input sanitization |

## Related Documentation

- [SOLUTION_README.md](../SOLUTION_README.md) - Solution overview
- [agents/AGENTS.md](../agents/AGENTS.md) - Agent implementation
- [models/MODELS.md](../models/MODELS.md) - Data models
- [services/SERVICES.md](../services/SERVICES.md) - Service layer
- [config/CONFIG.md](../config/CONFIG.md) - Configuration
- [tests/TESTS.md](../tests/TESTS.md) - Testing strategy
