# Config Package

## 📋 Objective

Centralize all application configuration, environment variables, and LLM prompt templates. This package ensures no hardcoded values and provides a single source of truth for all settings.

## 📁 Files

| File | Purpose |
|------|---------|
| [settings.py](settings.py) | Environment variables and application settings |
| [prompts.py](prompts.py) | LLM prompt templates for GPT-4.1 |

---

## ⚙️ Settings (`settings.py`)

### Objective
Manage all application configuration using Pydantic Settings with environment variable support.

### Standards Checklist

- [ ] All settings loaded from environment variables
- [ ] `.env` file support via pydantic-settings
- [ ] No hardcoded API keys or secrets
- [ ] Sensible defaults for all non-sensitive settings
- [ ] Settings singleton via `@lru_cache`
- [ ] Type hints on all settings fields
- [ ] Validation ranges for numeric settings

### Configuration Categories

| Category | Settings |
|----------|----------|
| **OpenAI API** | `openai_api_key`, `openai_model`, `openai_temperature`, `openai_max_tokens`, `openai_timeout` |
| **Caching** | `cache_enabled`, `cache_dir`, `cache_ttl_hours` |
| **Application** | `log_level`, `max_batch_size`, `confidence_threshold_high`, `confidence_threshold_medium` |
| **Paths** | `knowledge_base_path`, `training_data_path`, `holdout_data_path`, `outputs_path` |

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-...

# Optional (with defaults)
OPENAI_MODEL=gpt-4.1
OPENAI_TEMPERATURE=0.1
OPENAI_MAX_TOKENS=4096
CACHE_ENABLED=true
CACHE_DIR=.cache
LOG_LEVEL=INFO
```

---

## 📝 Prompts (`prompts.py`)

### Objective
Define all LLM prompt templates for GPT-4.1 extraction with consistent formatting and clear instructions.

### Standards Checklist

- [ ] `SYSTEM_PROMPT` defines the AI's role and rules
- [ ] `EXTRACTION_PROMPT` for main SOW extraction
- [ ] `FIELD_EXTRACTION_PROMPT` for targeted field extraction
- [ ] `CHAIN_RESOLUTION_PROMPT` for inheritance/gift chains
- [ ] `CONFIDENCE_PROMPT` for confidence scoring
- [ ] Helper functions for prompt generation
- [ ] Field descriptions for all SOW types
- [ ] Clear JSON output format specifications

### Prompt Engineering Strategy

#### 1. Role Definition
```
You are an expert compliance analyst specializing in Source of Wealth (SOW) 
extraction for KYC/AML purposes in wealth management.
```

#### 2. Critical Rules
- Never hallucinate or invent information
- Mark missing fields as null
- Distinguish "not stated" vs "not applicable"
- Extract dates and numbers in consistent formats

#### 3. Output Structure
- Always JSON format
- Match expected_output.json schema exactly
- Include field_confidences for per-field scoring

#### 4. Chain-of-Thought
For complex cases (inheritance, gifts):
1. Identify immediate source
2. Trace back to original wealth accumulation
3. Flag gaps in the chain
4. Generate compliance alerts

### Prompt Templates

| Template | Purpose | Used By |
|----------|---------|---------|
| `SYSTEM_PROMPT` | Sets AI role and global rules | All extractions |
| `EXTRACTION_PROMPT` | Main extraction from narrative | `sow_extractor.py` |
| `FIELD_EXTRACTION_PROMPT` | Extract single field | `field_extractor.py` |
| `CHAIN_RESOLUTION_PROMPT` | Trace inheritance/gift chains | `chain_resolver.py` |
| `CONFIDENCE_PROMPT` | Score extraction confidence | `field_extractor.py` |

---

## 🔗 Dependencies

```python
# Required packages
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-dotenv>=1.0.0
```

---

## 🧪 Related Tests

| Test File | Coverage |
|-----------|----------|
| [tests/test_config.py](../tests/test_config.py) | Settings loading and prompt generation |

---

## 📊 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      config/                                 │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                   settings.py                        │    │
│  ├─────────────────────────────────────────────────────┤    │
│  │                                                      │    │
│  │  Environment Variables (.env)                        │    │
│  │         │                                            │    │
│  │         ▼                                            │    │
│  │  ┌─────────────┐                                     │    │
│  │  │  Settings   │◄── @lru_cache (singleton)          │    │
│  │  ├─────────────┤                                     │    │
│  │  │ OpenAI API  │                                     │    │
│  │  │ Caching     │                                     │    │
│  │  │ Application │                                     │    │
│  │  │ Paths       │                                     │    │
│  │  └─────────────┘                                     │    │
│  │                                                      │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                   prompts.py                         │    │
│  ├─────────────────────────────────────────────────────┤    │
│  │                                                      │    │
│  │  SYSTEM_PROMPT ──────┐                               │    │
│  │                      │                               │    │
│  │  EXTRACTION_PROMPT ──┼──► LLM Client                 │    │
│  │                      │                               │    │
│  │  FIELD_PROMPT ───────┤                               │    │
│  │                      │                               │    │
│  │  CHAIN_PROMPT ───────┤                               │    │
│  │                      │                               │    │
│  │  CONFIDENCE_PROMPT ──┘                               │    │
│  │                                                      │    │
│  │  Helper Functions:                                   │    │
│  │  - get_extraction_prompt()                           │    │
│  │  - get_field_prompt()                                │    │
│  │  - get_chain_prompt()                                │    │
│  │                                                      │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 📚 Usage Examples

### Loading Settings

```python
from config import get_settings

settings = get_settings()

# Access configuration
api_key = settings.openai_api_key
model = settings.openai_model
cache_enabled = settings.cache_enabled
```

### Using Prompts

```python
from config import get_extraction_prompt, SYSTEM_PROMPT

# Generate extraction prompt
prompt = get_extraction_prompt(
    narrative="John Smith is employed at...",
    case_id="case_01"
)

# Use with LLM client
response = client.chat(
    system=SYSTEM_PROMPT,
    user=prompt
)
```

---

## 🔐 Security Notes

1. **Never commit `.env` files** - Use `.env.example` as template
2. **API keys via environment** - Never hardcode in source
3. **Validate settings on startup** - Use `settings.validate_api_key()`
4. **Log sanitized settings** - Don't log secrets
