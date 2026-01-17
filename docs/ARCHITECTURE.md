# SOW Extraction Agent - Architecture

## System Overview

The SOW Extraction Agent is an AI-powered application that extracts structured Source of Wealth (SOW) information from unstructured client narratives (.docx files) using GPT-4.1, with comprehensive validation, confidence scoring, and chain tracing capabilities.

## Architecture Diagram

![Architecture Diagram](./architecture.excalidraw)

*(Open architecture.excalidraw in Excalidraw to view the interactive diagram)*

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Streamlit UI Layer                        │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐ │
│  │File Upload │  │   Batch    │  │Side-by-Side│  │   JSON    │ │
│  │            │  │ Processing │  │  Comparison│  │  Export   │ │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    Extraction Orchestrator                       │
│                     (sow_extractor.py)                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ 1. Parse Document → 2. LLM Extraction → 3. Field Extract │  │
│  │ → 4. Chain Resolve → 5. Confidence Score → 6. Validate   │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
         ↓                    ↓                    ↓
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│  Document Parser│  │   LLM Client    │  │ Field Extractor │
│  (.docx → text) │  │  (GPT-4.1 API)  │  │  (Confidence)   │
└─────────────────┘  └─────────────────┘  └─────────────────┘
                              ↓
                     ┌─────────────────┐
                     │  Cache Service  │
                     │  (File-based)   │
                     └─────────────────┘
```

## Component Architecture

### 1. Presentation Layer (`app.py`)

**Responsibility:** User interface and interaction

**Components:**
- File upload widget (single/batch)
- Progress tracking
- Results display with confidence highlighting
- Side-by-side comparison view
- JSON export functionality

**Technology:** Streamlit

**Key Files:**
- `app.py` - Main Streamlit application

### 2. Configuration Layer (`config/`)

**Responsibility:** Application settings and prompts

**Components:**
- Environment variable management
- LLM prompt templates
- API configuration

**Key Files:**
- `settings.py` - Pydantic settings management
- `prompts.py` - GPT-4.1 prompt templates
- `CONFIG.md` - Configuration documentation

**Design Patterns:**
- Singleton pattern for settings (via `@lru_cache`)
- Template pattern for prompts

### 3. Extraction Layer (`extractor/`)

**Responsibility:** Core SOW extraction logic

**Components:**

#### 3.1 Document Parser
- Parses .docx files to plain text
- Extracts metadata
- Handles malformed documents

#### 3.2 SOW Extractor (Orchestrator)
- Coordinates extraction pipeline
- Manages batch processing
- Aggregates results

#### 3.3 Field Extractor
- Per-field confidence scoring
- Missing field identification
- Completeness calculation

#### 3.4 Chain Resolver
- Traces inheritance chains
- Traces gift chains
- Identifies ultimate sources

**Key Files:**
- `document_parser.py`
- `sow_extractor.py`
- `field_extractor.py`
- `chain_resolver.py`
- `EXTRACTOR.md`

**Design Patterns:**
- Pipeline pattern (extraction flow)
- Strategy pattern (different SOW types)

### 4. Data Model Layer (`models/`)

**Responsibility:** Data structures and validation

**Components:**

#### 4.1 SOW Type Models
- 11 Pydantic models (one per SOW type)
- Field validation
- Required field definitions

#### 4.2 Output Schema
- ExtractionOutput
- Metadata
- SourceOfWealth
- Summary

#### 4.3 Confidence Models
- SourceConfidence
- ExtractionConfidence

**Key Files:**
- `sow_types.py` - SOW type definitions
- `output_schema.py` - Output structure
- `confidence.py` - Confidence scoring models
- `MODELS.md`

**Design Patterns:**
- Builder pattern (Pydantic models)
- Value Object pattern (immutable data)

### 5. Service Layer (`services/`)

**Responsibility:** External integrations and caching

**Components:**

#### 5.1 LLM Client
- OpenAI GPT-4.1 integration
- Retry logic with exponential backoff
- Response parsing
- Structured output support

#### 5.2 Cache Service
- File-based LLM response caching
- TTL-based expiration
- Cache key generation

**Key Files:**
- `llm_client.py` - OpenAI client wrapper
- `cache_service.py` - Caching implementation
- `SERVICES.md`

**Design Patterns:**
- Adapter pattern (OpenAI API wrapper)
- Cache-aside pattern

### 6. Utility Layer (`utils/`)

**Responsibility:** Helper functions

**Components:**
- Input validation
- Output formatting
- Currency formatting
- Completeness calculation

**Key Files:**
- `validators.py`
- `formatters.py`
- `UTILS.md`

## Data Flow

### Single File Extraction

```
1. User uploads .docx file
   ↓
2. DocumentParser extracts text
   ↓
3. LLMClient sends to GPT-4.1 (with caching)
   ↓
4. FieldExtractor calculates per-field confidence
   ↓
5. ChainResolver traces inheritance/gift chains (if applicable)
   ↓
6. ExtractionOutput validated via Pydantic
   ↓
7. Results displayed in Streamlit UI
```

### Batch Processing

```
1. User uploads multiple .docx files
   ↓
2. For each file (with progress tracking):
   - Run single file extraction pipeline
   - Cache intermediate results
   ↓
3. Aggregate all results
   ↓
4. Display batch summary + individual results
```

## Caching Strategy

### File-Based Cache

**Cache Location:** `.cache/` directory

**Cache Structure:**
```
.cache/
├── llm_responses/
│   ├── {hash_of_prompt}.json
│   └── {hash_of_prompt}.json
└── metadata.json
```

**Cache Key Generation:**
```python
cache_key = hashlib.sha256(
    f"{prompt}:{model}:{temperature}".encode()
).hexdigest()
```

**TTL Management:**
- Default: 24 hours
- Configurable via `CACHE_TTL_HOURS`
- Cleanup on application start

**Benefits:**
- No external dependencies (Redis not required)
- Easy debugging (readable JSON files)
- Portable across environments

## Confidence Scoring

### Three-Tier System

**High Confidence (0.8-1.0):**
- Information explicitly stated
- All required fields present
- No ambiguity

**Medium Confidence (0.5-0.79):**
- Information partially stated or implied
- Some required fields missing
- Minor ambiguities

**Low Confidence (0.0-0.49):**
- Information vague or uncertain
- Many required fields missing
- Significant ambiguities

### Calculation

```python
completeness_score = (
    fields_present / required_fields_total
) * confidence_adjustment
```

Where `confidence_adjustment` factors in:
- Explicitness of information
- Consistency across narrative
- Presence of supporting details

## Chain Resolution

### Inheritance Chain Example

```
Client inherited from Father
  ↓
Father inherited from Grandfather
  ↓
Grandfather earned via Business Sale
  ↓
Ultimate Source: Sale of Business
```

### Gift Chain Example

```
Client received gift from Uncle
  ↓
Uncle's source: Employment Income
  ↓
Ultimate Source: Employment Income
```

## Error Handling

### Levels

1. **Input Validation:** Validate .docx files before processing
2. **Parsing Errors:** Handle corrupted documents gracefully
3. **API Errors:** Retry with exponential backoff
4. **Response Validation:** Validate LLM output against schema
5. **User Feedback:** Clear error messages in UI

### Retry Strategy

```python
@retry(
    retry=retry_if_exception_type((RateLimitError, APITimeoutError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
)
```

## Performance Optimization

### 1. LLM Response Caching
- Avoids redundant API calls
- Reduces cost and latency
- File-based (no external DB required)

### 2. Batch Processing
- Process multiple files in sequence
- Progress tracking for user feedback
- Reuse extractor instance

### 3. Lazy Loading
- Load training data only when needed
- Stream large documents

## Security Considerations

### 1. API Key Management
- Stored in `.env` file (not committed)
- Validated on startup
- No hardcoding

### 2. File Upload Validation
- File type validation (.docx only)
- File size limits
- Malware scanning (future enhancement)

### 3. Data Privacy
- No persistent storage of client data
- Temporary files cleaned up
- Cache can be disabled

## Scalability

### Current Limits
- Single-threaded processing
- File-based caching
- Local file uploads

### Future Enhancements
- **Redis Caching:** For distributed deployments
- **Async Processing:** Parallel file processing
- **Cloud Storage:** S3/Azure Blob integration
- **Database:** Persistent storage of extractions
- **API Mode:** REST API for programmatic access

## Testing Strategy

See [tests/TESTS.md](../tests/TESTS.md) for comprehensive testing documentation.

**Coverage Targets:**
- Unit tests: 90%+
- Integration tests: All training cases
- Edge cases: All holdout cases

## Deployment

### Local Development
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with API keys

# 3. Run application
streamlit run app.py
```

### Production (Future)
- Docker containerization
- Cloud deployment (AWS/Azure/GCP)
- CI/CD pipeline
- Monitoring and logging

## Related Documentation

- [config/CONFIG.md](../config/CONFIG.md) - Configuration details
- [extractor/EXTRACTOR.md](../extractor/EXTRACTOR.md) - Extraction logic
- [models/MODELS.md](../models/MODELS.md) - Data models
- [services/SERVICES.md](../services/SERVICES.md) - Service layer
- [utils/UTILS.MD](../utils/UTILS.md) - Utilities
- [tests/TESTS.md](../tests/TESTS.md) - Testing strategy

## Appendix: Component Diagrams

Individual component diagrams are available in [component_diagrams/](./component_diagrams/):

- `extraction_pipeline.excalidraw` - Detailed extraction flow
- `llm_interaction.excalidraw` - LLM client architecture
- `caching_strategy.excalidraw` - Cache implementation
- `confidence_scoring.excalidraw` - Confidence calculation
- `chain_resolution.excalidraw` - Chain tracing logic

*(Open .excalidraw files in Excalidraw for interactive viewing)*
