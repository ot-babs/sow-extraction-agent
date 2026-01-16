# Agents Package

## Overview

The agents package provides a **Knowledge-Base Driven Reasoning Agent** for Source of Wealth (SOW) extraction. The system uses the knowledge base as the single source of truth, enabling dynamic adaptation to new SOW types without code changes.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Narrative Input                          │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SOWReasoningAgent                            │
│  • Loads field requirements from Knowledge Base                 │
│  • Identifies sources in narrative via LLM                      │
│  • Extracts fields per source using KB schema                   │
│  • Validates extracted fields against KB                        │
│  • Calculates completeness scores                               │
│  • Generates follow-up questions for missing fields             │
└─────────────────────────────────────────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  KnowledgeBase   │ │    LLM Client    │ │  Cache Service   │
│                  │ │                  │ │                  │
│ sow_requirements │ │   GPT-4.1 API    │ │  File-based      │
│     .json        │ │   with retry     │ │  response cache  │
└──────────────────┘ └──────────────────┘ └──────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                   AgentExtractionResult                         │
│  • account_holder: Dict with name and type                      │
│  • sources: List[ExtractedSource]                               │
│  • follow_up_questions: List[str]                               │
│  • calculate_summary() -> completeness stats                    │
│  • to_output_json() -> export format                            │
└─────────────────────────────────────────────────────────────────┘
```

## Files

| File | Purpose |
|------|---------|
| `reasoning_agent.py` | SOWReasoningAgent - main extraction engine |
| `orchestrator.py` | Legacy orchestrator (deprecated) |
| `base_agent.py` | Base agent class |
| `sow_agents.py` | Legacy per-type agents (deprecated) |
| `state.py` | Agent state management |
| `tools.py` | Agent tools |

## SOWReasoningAgent

The primary extraction agent that uses chain-of-thought reasoning with KB-driven prompts.

### Usage

```python
from agents import get_reasoning_agent, SOWReasoningAgent

# Get singleton instance
agent = get_reasoning_agent()

# Extract with progress callback
def on_step(step: str):
    print(f"Agent: {step}")

result = agent.extract(
    narrative="John is a software engineer at Google earning $200,000...",
    case_id="CASE_001",
    on_step=on_step  # Optional callback for live updates
)

# Access results
print(result.account_holder)  # {'name': 'John', 'type': 'individual'}
print(result.sources)         # List of ExtractedSource objects
print(result.calculate_summary())  # Completeness statistics
```

### Extraction Flow

1. **Extract Metadata** - Account holder name, type, net worth, currency
2. **Identify Sources** - Scan narrative for all SOW types present
3. **Extract Fields** - For each source, extract fields using KB schema
4. **Validate** - Check extracted fields against KB requirements
5. **Calculate Completeness** - Compute per-source and overall scores
6. **Generate Follow-ups** - Create questions for missing fields

### Constructor

```python
agent = SOWReasoningAgent(
    model="gpt-4.1",        # LLM model to use
    temperature=0.0,        # 0 for deterministic output
    kb=None                 # Optional: inject KnowledgeBase instance
)
```

### Methods

| Method | Description | Returns |
|--------|-------------|---------|
| `extract(narrative, case_id, on_step)` | Main extraction method | `AgentExtractionResult` |
| `_extract_metadata(narrative)` | Extract account holder info | `dict` |
| `_identify_sources(narrative)` | Find all SOW types in text | `List[dict]` |
| `_extract_source(narrative, sow_type, ...)` | Extract single source | `ExtractedSource, List[str]` |
| `_generate_follow_up_questions(...)` | Create follow-up questions | `List[str]` |

## ExtractedSource

Result object for a single source of wealth:

```python
@dataclass
class ExtractedSource:
    source_type: str           # e.g., "employment_income"
    source_id: str             # e.g., "SOW_001"
    description: str           # Brief description
    extracted_fields: dict     # Field name -> value
    missing_fields: List[dict] # [{"field_name": "...", "reason": "..."}]
    completeness_score: float  # 0.0 to 1.0
    reasoning: List[str]       # Chain-of-thought steps
```

## AgentExtractionResult

Complete extraction result:

```python
@dataclass
class AgentExtractionResult:
    case_id: str
    account_holder: dict       # {"name": "...", "type": "individual|joint"}
    total_stated_net_worth: Optional[float]
    currency: str
    sources: List[ExtractedSource]
    follow_up_questions: List[str]
    agent_reasoning_summary: List[str]
    
    def calculate_summary(self) -> dict:
        """Calculate completeness statistics."""
        return {
            "total_sources": len(self.sources),
            "complete_sources": ...,
            "incomplete_sources": ...,
            "overall_completeness": ...
        }
    
    def to_output_json(self) -> dict:
        """Convert to JSON export format."""
        ...
```

## Knowledge Base Integration

The agent loads SOW type definitions from `knowledge_base/sow_requirements.json`:

```python
from models import get_kb

kb = get_kb()

# Agent uses KB to:
# 1. Get list of valid SOW types
types = kb.get_all_sow_types()

# 2. Get required fields for prompts
fields = kb.get_required_fields("employment_income")

# 3. Validate extracted data
field_names = kb.get_field_names("employment_income")
```

## Live Progress Updates

The agent supports real-time progress updates via the `on_step` callback:

```python
# In Streamlit
with st.status("Extracting...") as status:
    def update_status(step: str):
        status.update(label=step)
        st.write(step)
    
    result = agent.extract(narrative, case_id, on_step=update_status)
```

Steps reported:
1. "Step 1: Extracting metadata..."
2. "Step 2: Scanning narrative for sources of wealth..."
3. "Step 3: Extracting fields for each source..."
4. "Step 4: Compiling extraction results..."

## Testing

The agent is tested against all training data cases:

```bash
# Run agent tests (26 tests)
pytest tests/test_reasoning_agent.py -v

# Test specific functionality
pytest tests/test_reasoning_agent.py::TestSourceIdentification -v
```

### Test Coverage

| Test Class | Tests | Coverage |
|------------|-------|----------|
| TestKnowledgeBase | 3 | KB loading, field validation |
| TestMetadataExtraction | 4 | Account holder, net worth |
| TestSourceIdentification | 5 | Source type detection |
| TestFieldExtraction | 2 | Per-field extraction |
| TestCompletenessScoring | 3 | Score calculation |
| TestOutputSchema | 1 | JSON export format |
| TestTrainingDataIntegration | 6 | Full case validation |
| TestFollowUpQuestions | 2 | Question generation |

## Related Documentation

- [SOLUTION_README.md](../SOLUTION_README.md) - Solution overview
- [models/MODELS.md](../models/MODELS.md) - Data models including kb_models.py
- [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) - System architecture
- [docs/KNOWLEDGE_BASE_INTEGRATION.md](../docs/KNOWLEDGE_BASE_INTEGRATION.md) - KB details
