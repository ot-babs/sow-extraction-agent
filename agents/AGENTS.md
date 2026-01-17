# Agents Package

## Overview

The agents package provides a **LangChain-based agentic architecture** for Source of Wealth (SOW) extraction. Instead of a fixed pipeline, this system uses intelligent agents that can:

- **Reason through chain-of-thought** to trace fund origins
- **Run in parallel** for efficient extraction of multiple sources
- **Make dynamic decisions** (re-extract, ask follow-ups, resolve chains)

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Narrative Input                          │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ExtractionOrchestrator                       │
│  • Analyzes narrative to identify sources                       │
│  • Spawns parallel agents for each source type                  │
│  • Aggregates results and calculates confidence                 │
└─────────────────────────────────────────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│ EmploymentAgent  │ │ InheritanceAgent │ │   GiftAgent      │
│                  │ │                  │ │                  │
│ Chain-of-thought │ │ Chain-of-thought │ │ Chain-of-thought │
│ extraction with  │ │ extraction with  │ │ extraction with  │
│ origin tracing   │ │ origin tracing   │ │ origin tracing   │
└──────────────────┘ └──────────────────┘ └──────────────────┘
          │                    │                    │
          └────────────────────┼────────────────────┘
                               │
                               ▼
                    ┌──────────────────┐
                    │      Tools       │
                    │ • resolve_chain  │
                    │ • follow_up      │
                    │ • re_extract     │
                    └──────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      ExtractionOutput                           │
│  • List of SourceOfWealth objects                               │
│  • Missing fields with reasons                                  │
│  • Follow-up questions                                          │
│  • Origin chains (traced backward)                              │
└─────────────────────────────────────────────────────────────────┘
```

## Components

### 1. ExtractionOrchestrator (`orchestrator.py`)

The main coordinator that manages the extraction workflow:

```python
from agents import ExtractionOrchestrator

orchestrator = ExtractionOrchestrator(
    max_workers=5,              # Max parallel agents
    confidence_threshold=0.7,   # Below this, trigger re-extraction
    completeness_threshold=0.8, # Below this, generate follow-ups
)

result = orchestrator.extract(
    narrative="John is a software engineer at Google earning $200,000...",
    case_id="CASE_001"
)
```

**Responsibilities:**
- Identify sources in narrative
- Spawn parallel extraction agents
- Aggregate results into final output
- Calculate overall confidence

### 2. BaseSOWAgent (`base_agent.py`)

Abstract base class for all SOW type agents:

```python
from agents import BaseSOWAgent

class CustomAgent(BaseSOWAgent):
    def get_source_type(self) -> str:
        return "custom_type"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        # Return chain-of-thought prompt
        pass
```

**Features:**
- Chain-of-thought reasoning template
- Automatic confidence calculation
- Missing field identification
- Follow-up question generation

### 3. Specialized Agents (`sow_agents.py`)

11 specialized agents, one for each SOW type:

| Agent | Source Type | Special Instructions |
|-------|-------------|---------------------|
| `EmploymentIncomeAgent` | employment_income | Look for job titles, salaries, employers |
| `BusinessIncomeAgent` | business_income | Look for business names, revenue, ownership |
| `BusinessDividendsAgent` | business_dividends | Look for dividend amounts, shares owned |
| `SaleOfBusinessAgent` | sale_of_business | Trace original business acquisition |
| `SaleOfAssetAgent` | sale_of_asset | Trace original asset acquisition |
| `SaleOfPropertyAgent` | sale_of_property | Trace original property purchase |
| `InheritanceAgent` | inheritance | **Deep tracing** of deceased's wealth origin |
| `GiftAgent` | gift | **Deep tracing** of donor's wealth origin |
| `DivorceSettlementAgent` | divorce_settlement | Trace marital asset origins |
| `LotteryWinningsAgent` | lottery_winnings | Terminal source (no tracing needed) |
| `InsurancePayoutAgent` | insurance_payout | Identify triggering event |

### 4. Tools (`tools.py`)

LangChain tools for dynamic agent decisions:

#### `resolve_chain`
```python
from agents.tools import resolve_chain

result = resolve_chain.invoke({
    "source_description": "Inherited business from father",
    "source_type": "inheritance",
    "narrative": "Full narrative text..."
})
# Returns: chain of ownership, terminal source, gaps
```

#### `generate_followup_questions`
```python
from agents.tools import generate_followup_questions

questions = generate_followup_questions.invoke({
    "source_type": "inheritance",
    "missing_fields": ["deceased_occupation", "date_received"],
    "low_confidence_fields": ["inheritance_amount"],
    "context": "Inherited from father"
})
# Returns: ["What was your father's occupation?", ...]
```

#### `re_extract_with_focus`
```python
from agents.tools import re_extract_with_focus

improved = re_extract_with_focus.invoke({
    "narrative": "...",
    "source_type": "employment_income",
    "focus_fields": ["salary_amount", "employer_name"],
    "previous_extraction": {...}
})
# Returns: improved extraction for focus fields
```

## State Management

### AgentState

State for a single agent's extraction:

```python
{
    "agent_id": "employment_agent_001",
    "source_type": "employment_income",
    "narrative": "...",
    "extracted_source": SourceOfWealth(...),
    "reasoning_steps": [
        "Step 1: Identified employment at Google",
        "Step 2: Traced career progression",
        "Step 3: Extracted salary of $200,000"
    ],
    "origin_trace": [{"level": 1, "source": "Employment", ...}],
    "confidence_score": 0.85,
    "needs_reextraction": False,
    "followup_questions": []
}
```

### ExtractionState

Main orchestrator state:

```python
{
    "case_id": "CASE_001",
    "narrative": "...",
    "identified_sources": [{"type": "employment_income", ...}],
    "agent_states": [...],
    "completed_extractions": [...],
    "final_output": ExtractionOutput(...),
    "overall_confidence": 0.82,
    "all_followup_questions": [...],
    "errors": []
}
```

## Chain-of-Thought Reasoning

Every agent uses chain-of-thought prompting to:

1. **Identify the source** - Describe in one sentence
2. **Trace the origin** - Walk backward through the chain
3. **Extract each field** - Quote evidence, rate confidence
4. **Identify gaps** - Note missing information

Example output:
```json
{
  "reasoning_chain": [
    "Step 1: This is an inheritance from John's father, Michael.",
    "Step 2: Tracing backward - Michael was a founder of TechCorp which he sold in 2015 for $5M. The original business was started in 1990 with personal savings from his engineering career.",
    "Step 3: Extracted fields - inheritance_amount: $2.5M (high confidence), relationship: father (high confidence), date: 2020 (medium confidence)"
  ],
  "origin_trace": [
    {"level": 1, "holder": "John", "source_type": "inheritance", "description": "Inherited from father"},
    {"level": 2, "holder": "Michael", "source_type": "sale_of_business", "description": "Sold TechCorp for $5M"},
    {"level": 3, "holder": "Michael", "source_type": "employment_income", "description": "Engineering career savings used to start TechCorp"}
  ]
}
```

## Usage Examples

### Basic Extraction

```python
from agents import ExtractionOrchestrator

orchestrator = ExtractionOrchestrator()

result = orchestrator.extract("""
    John Smith is a partner at Goldman Sachs, earning $500,000 annually.
    He also inherited $2 million from his father in 2020, who made his
    fortune through real estate investments in New York in the 1980s.
""")

print(f"Found {len(result.sources)} sources")
for source in result.sources:
    print(f"- {source.source_type}: {source.description}")
    if source.origin_chain:
        print(f"  Origin chain: {len(source.origin_chain)} levels traced")
```

### Using Individual Agents

```python
from agents import EmploymentIncomeAgent, InheritanceAgent

# For a known source type
emp_agent = EmploymentIncomeAgent()
result = emp_agent.extract(
    narrative="John is a VP at Microsoft earning $300k...",
    source_id="SOW_001"
)

print(f"Completeness: {result.completeness_score}")
print(f"Reasoning: {result.reasoning_chain}")
```

### Using Tools Directly

```python
from agents.tools import resolve_chain, generate_followup_questions

# Trace an inheritance chain
chain_result = resolve_chain.invoke({
    "source_description": "Inherited family business",
    "source_type": "inheritance",
    "narrative": "..."
})

# Generate follow-up questions
questions = generate_followup_questions.invoke({
    "source_type": "inheritance",
    "missing_fields": ["deceased_occupation"],
    "low_confidence_fields": [],
    "context": "Inherited from grandmother"
})
```

## Configuration

The agents use settings from `config/settings.py`:

```python
# .env file
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini  # or gpt-4, gpt-4-turbo
```

Override model per-agent:

```python
agent = EmploymentIncomeAgent(
    model="gpt-4-turbo",
    temperature=0.0
)
```

## Testing

```bash
# Run agent tests
pytest tests/test_agents.py -v

# Run with coverage
pytest tests/test_agents.py --cov=agents
```

## Best Practices

1. **Always use the orchestrator** for full narratives - it handles source identification
2. **Use individual agents** when you know the exact source type
3. **Check `needs_followup`** on results to see if more info is needed
4. **Review `origin_trace`** for inheritance/gift sources
5. **Monitor `confidence_scores`** per field for quality assessment
