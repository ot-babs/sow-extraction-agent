# Knowledge Base Integration

## Overview

The SOW Extraction Agent now uses the `knowledge_base/sow_requirements.json` file to guide LLM extraction and validate outputs. This ensures all required fields are properly extracted and verified against canonical requirements.

## What Was Integrated

### 1. **Prompt Enhancement** (`config/prompts.py`)

The knowledge base is now loaded and integrated into the extraction prompts:

```python
# Load requirements from knowledge_base/sow_requirements.json
SOW_REQUIREMENTS = _load_sow_requirements()

# Generate formatted text for LLM context
def get_field_requirements_text(sow_type: str) -> str:
    """Format requirements for a specific SOW type with examples"""
    
def get_all_field_requirements_text() -> str:
    """Format all 11 SOW types with complete field definitions"""
```

**EXTRACTION_PROMPT** now includes:
- Complete field requirements from the knowledge base (not hardcoded)
- Field descriptions and examples for each SOW type
- Source chain guidance (inheritance/gift origin tracing)
- Deduplication and nested source handling

### 2. **Validation System** (`utils/knowledge_base_validator.py`)

New `KnowledgeBaseValidator` class that:

- **Validates individual sources**: Checks if all required fields are present
- **Calculates coverage**: Percentage of required fields extracted (0.0-1.0)
- **Identifies missing fields**: Lists what's missing with descriptions and examples
- **Validates full extractions**: Aggregate metrics across all sources

```python
validator = KnowledgeBaseValidator()

# Validate single source
validation = validator.validate_source(source_dict, "employment_income")
# Returns: {valid, coverage, missing_fields, ...}

# Validate entire extraction
result = validator.validate_extraction(extraction_output)
# Returns: {overall_valid, avg_coverage, source_validations, ...}
```

### 3. **UI Integration** (`app.py`)

Both extraction modes now show knowledge base validation:

**Pipeline Mode:**
- ⚠️ Warning expander for missing required fields
- ✅ Success badge when all fields validated
- Detailed missing field breakdown with examples

**Agentic Mode:**
- 🔍 Field coverage panel for each source
- Color-coded coverage indicators (🟢 complete, 🟡 partial, 🔴 incomplete)
- Per-field missing field alerts

### 4. **Test Suite** (`tests/test_knowledge_base.py`)

Comprehensive tests covering:
- Requirements loading from JSON
- Field requirements text generation
- Validator initialization and field lookups
- Complete vs incomplete source validation
- Null value handling
- All 11 SOW types

**Test Results:** ✅ 11/11 passing

## Knowledge Base Structure

### sow_requirements.json

Contains all 11 SOW types with:

```json
{
  "source_of_wealth_types": {
    "employment_income": {
      "display_name": "Employment Income",
      "description": "Income derived from salaried or contracted employment",
      "required_fields": {
        "employer_name": {
          "description": "Name of the employing organization",
          "examples": ["Barclays PLC", "NHS Trust", "Self-employed as Consultant"]
        },
        // ... 5 more fields
      }
    },
    // ... 10 more types
  }
}
```

Each field includes:
- **description**: What the field represents
- **examples**: 3+ real-world examples

### sow_requirements_reference.md

Human-readable reference with:
- Table format for each SOW type
- Key considerations section
- Source chain guidance
- Nested source patterns

## How It Works

### 1. Extraction Flow

```
User uploads document
    ↓
Document text extracted
    ↓
LLM receives prompt with:
  - Narrative text
  - Complete field requirements from knowledge_base
  - Examples for each field
  - Source chain instructions
    ↓
LLM extracts structured data
    ↓
Validator checks against knowledge_base
    ↓
UI displays coverage + missing fields
```

### 2. Source Chain Tracing

For **inheritance** and **gift** sources, the knowledge base enforces origin tracing:

- **inheritance**: `original_source_of_deceased_wealth` is REQUIRED
  - Example: "Inherited £500k from father, who accumulated it via successful medical practice"
  
- **gift**: `donor_source_of_wealth` is REQUIRED
  - Example: "Gift from grandfather, who earned it from business sale"

The prompt now includes explicit instructions to trace these chains.

### 3. Completeness Calculation

```python
completeness_score = fields_present / total_required_fields
```

Example:
- **employment_income** has 6 required fields
- Extracted: employer_name, job_title, annual_compensation (3 fields)
- Missing: employment_start_date, employment_end_date, country_of_employment (3 fields)
- **Coverage: 0.50 (50%)**

## Benefits

### ✅ **Consistency**
- Single source of truth for field requirements
- No more hardcoded field lists in prompts
- Easy to update requirements (just edit JSON)

### ✅ **Completeness**
- LLM has full context of what to extract
- Examples guide extraction format
- Validation ensures nothing is missed

### ✅ **Transparency**
- Users see exactly what's missing
- Field descriptions shown in UI
- Examples help understand requirements

### ✅ **Compliance**
- Origin chains enforced for inheritance/gift
- All regulatory requirements captured
- Audit trail via validation reports

## Usage Examples

### Get Field Requirements

```python
from config.prompts import get_field_requirements_text

# Get requirements for one SOW type
employment_reqs = get_field_requirements_text("employment_income")

# Get all requirements (for main extraction prompt)
all_reqs = get_all_field_requirements_text()
```

### Validate Extraction

```python
from utils.knowledge_base_validator import KnowledgeBaseValidator

validator = KnowledgeBaseValidator()

# Validate extraction output
validation = validator.validate_extraction(extraction_output)

print(f"Overall valid: {validation['overall_valid']}")
print(f"Average coverage: {validation['average_coverage']:.0%}")

# Get missing field details
if not validation['overall_valid']:
    missing_summary = validator.get_missing_fields_summary(validation)
    for msg in missing_summary:
        print(msg)
```

### Check Required Fields

```python
# Get list of required field names
fields = validator.get_required_fields("employment_income")
# Returns: ['employer_name', 'job_title', ...]

# Get detailed field info
info = validator.get_field_info("employment_income", "employer_name")
# Returns: {'description': '...', 'examples': [...]}
```

## Files Modified

1. **config/prompts.py**
   - Added `_load_sow_requirements()`
   - Added `get_field_requirements_text()`
   - Added `get_all_field_requirements_text()`
   - Updated EXTRACTION_PROMPT with knowledge base integration
   - Added source chain and nested source guidance

2. **utils/knowledge_base_validator.py** (NEW)
   - `KnowledgeBaseValidator` class
   - Source and extraction validation
   - Missing field summary generation
   - Field info lookup methods

3. **app.py**
   - Imported `KnowledgeBaseValidator`
   - Added validation to `render_extraction_results()`
   - Added validation to `render_agentic_results()`
   - UI indicators for coverage and missing fields

4. **tests/test_knowledge_base.py** (NEW)
   - 11 comprehensive tests
   - Covers all integration points
   - Validates JSON loading and formatting

## Testing

Run knowledge base tests:

```bash
pytest tests/test_knowledge_base.py -v
```

Expected output: ✅ 11/11 passing

## Next Steps

To update field requirements in the future:

1. Edit `knowledge_base/sow_requirements.json`
2. Update `knowledge_base/sow_requirements_reference.md` (optional)
3. Run tests: `pytest tests/test_knowledge_base.py`
4. Clear cache: `rm -rf .cache`
5. Restart app: `streamlit run app.py`

The LLM will automatically use the updated requirements on next extraction.

## Performance Impact

- **Prompt size**: +9KB (from 9,025 chars of formatted requirements)
- **Token usage**: ~2,000 additional tokens per extraction
- **Benefits**: More complete extractions, fewer follow-up questions needed
- **Trade-off**: Worth it for improved accuracy and completeness

## Monitoring

Track these metrics in production:

- **Average coverage score**: Should be > 0.80 (80%)
- **Fully complete sources**: Should increase over time
- **Missing field patterns**: Identify common gaps to improve prompts
- **Source chain completeness**: For inheritance/gift, should be 100%
