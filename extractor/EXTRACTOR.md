# Extractor Package

## 📋 Objective

Core extraction logic for Source of Wealth processing. This package handles document parsing, LLM-based extraction, per-field confidence scoring, and source chain resolution.

## 📁 Files

| File | Purpose |
|------|---------|
| [document_parser.py](document_parser.py) | Parse .docx files to extract text |
| [sow_extractor.py](sow_extractor.py) | Main extraction orchestrator |
| [field_extractor.py](field_extractor.py) | Per-field extraction with confidence |
| [chain_resolver.py](chain_resolver.py) | Source chain resolution for inheritance/gifts |

---

## 📄 Document Parser (`document_parser.py`)

### Objective
Parse .docx files and extract all text content for SOW extraction.

### Standards Checklist

- [ ] Parse .docx files using python-docx library
- [ ] Extract text from paragraphs
- [ ] Extract text from tables (configurable)
- [ ] Handle uploaded files via `parse_from_bytes()`
- [ ] Get document metadata via `get_document_info()`
- [ ] Proper error handling for invalid files
- [ ] Logging of parsing operations

### Usage

```python
from extractor import DocumentParser, parse_docx

# Using class
parser = DocumentParser()
text = parser.parse("path/to/narrative.docx")

# Using convenience function
text = parse_docx("path/to/narrative.docx")

# From uploaded bytes (Streamlit)
text = parser.parse_from_bytes(uploaded_file.getvalue())
```

### Test Cases

| Case | File |
|------|------|
| Simple narrative | [case_01/input_narrative.docx](../training_data/case_01_employment_simple/input_narrative.docx) |
| Complex multi-source | [case_07/input_narrative.docx](../training_data/case_07_hnw_multiple_sources/input_narrative.docx) |
| Edge case vague | [case_11](../holdout_data/case_11_vague_incomplete) |

---

## 🎯 SOW Extractor (`sow_extractor.py`)

### Objective
Main orchestrator for the extraction pipeline. Coordinates all components to produce complete extraction results.

### Standards Checklist

- [ ] `extract()` method for single document extraction
- [ ] `extract_from_text()` for raw text extraction
- [ ] `extract_batch()` for multiple documents
- [ ] Integration with DocumentParser
- [ ] Integration with FieldExtractor (confidence scoring)
- [ ] Integration with ChainResolver (source chains)
- [ ] LLM response parsing and validation
- [ ] Summary calculation
- [ ] Error handling with fallback results
- [ ] Comprehensive logging

### Extraction Pipeline

```
1. Parse Document
       │
       ▼
2. Extract via LLM (GPT-4.1)
       │
       ▼
3. Parse LLM Response → ExtractionOutput
       │
       ▼
4. Resolve Source Chains (inheritance/gift)
       │
       ▼
5. Add Confidence Scores
       │
       ▼
6. Calculate Summary
       │
       ▼
7. Return ExtractionOutput
```

### Usage

```python
from extractor import SOWExtractor, extract_sow

# Using class
extractor = SOWExtractor(
    use_cache=True,
    resolve_chains=True,
    calculate_confidence=True
)
result = extractor.extract("path/to/narrative.docx", case_id="case_01")

# Batch processing
results = extractor.extract_batch([
    "case_01/input_narrative.docx",
    "case_02/input_narrative.docx",
])

# Using convenience function
result = extract_sow("path/to/narrative.docx")
```

---

## 🎯 Field Extractor (`field_extractor.py`)

### Objective
Extract individual fields with confidence scoring to indicate extraction certainty.

### Standards Checklist

- [ ] `extract_field()` for single field extraction
- [ ] `extract_with_confidence()` for all fields of a source
- [ ] `get_source_confidence()` returns SourceConfidence model
- [ ] `validate_extraction()` checks required fields
- [ ] Confidence levels: HIGH, MEDIUM, LOW, UNCERTAIN
- [ ] Evidence citation from source text
- [ ] Reasoning explanation for confidence level
- [ ] Integration with LLM via targeted prompts

### Confidence Scoring

| Level | Score Range | Criteria |
|-------|-------------|----------|
| HIGH | 0.8 - 1.0 | Explicit, unambiguous statement in text |
| MEDIUM | 0.5 - 0.79 | Inferred from context, partially stated |
| LOW | 0.2 - 0.49 | Ambiguous, multiple possible interpretations |
| UNCERTAIN | 0.0 - 0.19 | Speculative, no clear evidence |

### Usage

```python
from extractor import FieldExtractor

extractor = FieldExtractor()

# Score confidence for extracted fields
confidence = extractor.extract_with_confidence(
    source_type="employment_income",
    extracted_fields={"employer_name": "Acme Corp", "job_title": "CEO"},
    narrative="John Smith is CEO of Acme Corp...",
    source_id="SOW_001"
)

# Validate extraction completeness
validation = extractor.validate_extraction(
    source_type="employment_income",
    extracted_fields=extracted_fields
)
```

---

## 🔗 Chain Resolver (`chain_resolver.py`)

### Objective
Resolve source chains for inheritance and gift sources to trace the ultimate source of wealth.

### Standards Checklist

- [ ] `resolve()` method for single source chain resolution
- [ ] `resolve_batch()` for multiple sources
- [ ] `get_compliance_summary()` for compliance reporting
- [ ] Multi-level chain tracing (configurable max depth)
- [ ] Gap identification in chains
- [ ] Compliance flag generation
- [ ] Support for nested sources (inherited business → dividends)

### Why Chain Resolution Matters

For compliance (KYC/AML), regulators require understanding the **ultimate source** of funds:

- **Gift**: Where did the donor get the money?
- **Inheritance**: How did the deceased accumulate wealth?

Example chain:
```
Client received £1M gift from father
    └── Father earned from sale of business
        └── Business was founded with inheritance from grandmother
            └── Grandmother was a successful entrepreneur
```

### Chain Analysis Output

```json
{
  "source_id": "SOW_001",
  "chain_depth": 3,
  "chain": [
    {"level": 1, "person": "Father", "source_of_their_wealth": "Sale of business"},
    {"level": 2, "person": "Grandmother", "source_of_their_wealth": "Entrepreneurship"}
  ],
  "chain_complete": true,
  "gaps_in_chain": [],
  "compliance_flags": []
}
```

### Test Cases for Chain Resolution

| Case | Chain Type | Complexity |
|------|------------|------------|
| [case_04](../training_data/case_04_inheritance_incomplete) | Inheritance | Medium - incomplete deceased SOW |
| [case_06](../training_data/case_06_multi_generational_gift) | Gift | Complex - multi-generational |
| [case_09](../training_data/case_09_inherited_business_dividends) | Inheritance + Dividends | Complex - nested |
| [case_13](../holdout_data/case_13_lottery_gift_chain) | Gift from lottery winner | Edge case |

---

## 🔗 Dependencies

```python
# Required packages
python-docx>=0.8.11
openai>=1.0.0
pydantic>=2.0.0
```

---

## 🧪 Related Tests

| Test File | Coverage |
|-----------|----------|
| [tests/test_document_parser.py](../tests/test_document_parser.py) | Document parsing and error handling |
| [tests/test_sow_extractor.py](../tests/test_sow_extractor.py) | Full extraction pipeline |
| [tests/test_field_extractor.py](../tests/test_field_extractor.py) | Field extraction and confidence |
| [tests/test_chain_resolver.py](../tests/test_chain_resolver.py) | Chain resolution logic |

---

## 📊 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           extractor/                                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    sow_extractor.py                              │    │
│  │                    (Main Orchestrator)                           │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│         │                    │                    │                      │
│         │                    │                    │                      │
│         ▼                    ▼                    ▼                      │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐                │
│  │  document_  │     │   field_    │     │   chain_    │                │
│  │  parser.py  │     │ extractor   │     │  resolver   │                │
│  └─────────────┘     └─────────────┘     └─────────────┘                │
│         │                    │                    │                      │
│         ▼                    ▼                    ▼                      │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐                │
│  │   .docx     │     │ Per-field   │     │ Inheritance │                │
│  │   Files     │     │ Confidence  │     │ Gift Chains │                │
│  └─────────────┘     └─────────────┘     └─────────────┘                │
│                                                                          │
│  Data Flow:                                                             │
│                                                                          │
│  .docx ──► DocumentParser ──► Text                                      │
│                                 │                                        │
│                                 ▼                                        │
│            LLM Client ◄─── Extraction Prompt                            │
│                 │                                                        │
│                 ▼                                                        │
│         ExtractionOutput                                                │
│                 │                                                        │
│         ┌──────┴──────┐                                                 │
│         ▼             ▼                                                 │
│   FieldExtractor  ChainResolver                                         │
│         │             │                                                 │
│         ▼             ▼                                                 │
│   Confidence     Chain Analysis                                         │
│         │             │                                                 │
│         └──────┬──────┘                                                 │
│                ▼                                                        │
│        Final ExtractionOutput                                           │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📚 Usage Examples

### Basic Extraction

```python
from extractor import extract_sow

result = extract_sow("training_data/case_01_employment_simple/input_narrative.docx")

print(f"Sources found: {result.summary.total_sources_identified}")
print(f"Completeness: {result.summary.overall_completeness_score}")

for source in result.sources_of_wealth:
    print(f"  - {source.source_type}: {source.description}")
```

### With Confidence Scoring

```python
from extractor import SOWExtractor

extractor = SOWExtractor(calculate_confidence=True)
result = extractor.extract("path/to/narrative.docx")

for source in result.sources_of_wealth:
    confidences = source.extracted_fields.get("_field_confidences", [])
    for fc in confidences:
        print(f"  {fc['field_name']}: {fc['confidence_level']} ({fc['confidence_score']})")
```

### Batch Processing

```python
from pathlib import Path
from extractor import SOWExtractor

extractor = SOWExtractor()

# Get all training cases
cases = list(Path("training_data").glob("*/input_narrative.docx"))

# Process batch
results = extractor.extract_batch(cases)

for result in results:
    print(f"{result.metadata.case_id}: {result.summary.overall_completeness_score}")
```
