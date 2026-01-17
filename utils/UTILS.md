# Utils Package

## 📋 Objective

Provide utility functions for input validation, output formatting, and export operations. This package ensures consistent data handling across the application.

## 📁 Files

| File | Purpose |
|------|---------|
| [validators.py](validators.py) | Input validation utilities |
| [formatters.py](formatters.py) | Output formatting and export helpers |

---

## ✅ Validators (`validators.py`)

### Objective
Validate all inputs to the extraction system to ensure data quality and prevent errors.

### Standards Checklist

- [ ] `validate_docx_file()` - Validate .docx files before processing
- [ ] `validate_extraction_output()` - Validate extraction results
- [ ] `validate_sow_type()` - Validate SOW type strings
- [ ] `validate_batch_input()` - Validate batch processing inputs
- [ ] Return structured validation results with errors/warnings
- [ ] Provide helpful suggestions for invalid inputs
- [ ] Log validation operations

### Validation Functions

| Function | Purpose | Returns |
|----------|---------|---------|
| `validate_docx_file(path)` | Check file exists, is .docx, valid size | `{valid, errors, warnings, file_info}` |
| `validate_extraction_output(output)` | Validate extraction completeness | `{valid, errors, warnings}` |
| `validate_sow_type(type)` | Check if SOW type is valid | `{valid, suggestion}` |
| `validate_batch_input(paths)` | Validate multiple files | `{valid, file_validations}` |

### Usage

```python
from utils import validate_docx_file, validate_sow_type

# Validate file
result = validate_docx_file("path/to/file.docx")
if not result["valid"]:
    for error in result["errors"]:
        print(f"Error: {error}")

# Validate SOW type
result = validate_sow_type("employment")
if not result["valid"]:
    print(f"Did you mean: {result['suggestion']}?")
```

---

## 📝 Formatters (`formatters.py`)

### Objective
Format extraction results for display and export with consistent styling.

### Standards Checklist

- [ ] `format_currency()` - Format monetary values with symbols
- [ ] `format_percentage()` - Format percentage values
- [ ] `format_date()` - Parse and format dates
- [ ] `format_confidence_badge()` - Create confidence indicators
- [ ] `format_source_for_display()` - Format single source for UI
- [ ] `format_extraction_for_display()` - Format complete extraction for UI
- [ ] `export_to_json()` - Export extraction to JSON file
- [ ] `export_batch_to_json()` - Export multiple extractions
- [ ] `generate_comparison_html()` - Create side-by-side view HTML

### Formatting Functions

| Function | Purpose | Example Output |
|----------|---------|----------------|
| `format_currency(1500000, "GBP")` | Format money | `£1.50M` |
| `format_percentage(25.5)` | Format percentage | `25.5%` |
| `format_date("2024-01-15")` | Format date | `15 January 2024` |
| `format_confidence_badge("high", 0.95)` | Confidence badge | `✅ High (95%)` |

### Confidence Badges

| Level | Badge |
|-------|-------|
| HIGH | ✅ High |
| MEDIUM | 🔶 Medium |
| LOW | ⚠️ Low |
| UNCERTAIN | ❓ Uncertain |

### Usage

```python
from utils import format_currency, format_extraction_for_display, export_to_json

# Format currency
print(format_currency(1500000, "GBP"))  # £1.50M

# Format for UI display
display_data = format_extraction_for_display(extraction)

# Export to JSON
path = export_to_json(extraction, "outputs/case_01_output.json")
```

---

## 🔗 Dependencies

```python
# Standard library only - no external dependencies
```

---

## 🧪 Related Tests

| Test File | Coverage |
|-----------|----------|
| [tests/test_validators.py](../tests/test_validators.py) | Validation functions |
| [tests/test_formatters.py](../tests/test_formatters.py) | Formatting functions |

---

## 📊 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        utils/                                │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                  validators.py                       │    │
│  ├─────────────────────────────────────────────────────┤    │
│  │                                                      │    │
│  │  Input                                               │    │
│  │    │                                                 │    │
│  │    ▼                                                 │    │
│  │  ┌─────────────────────────────────┐                │    │
│  │  │ validate_docx_file()            │                │    │
│  │  │ - Exists?                       │                │    │
│  │  │ - .docx extension?              │                │    │
│  │  │ - Valid size?                   │                │    │
│  │  │ - Valid ZIP header?             │                │    │
│  │  └─────────────────────────────────┘                │    │
│  │                                                      │    │
│  │  ┌─────────────────────────────────┐                │    │
│  │  │ validate_extraction_output()    │                │    │
│  │  │ - Metadata complete?            │                │    │
│  │  │ - Valid SOW types?              │                │    │
│  │  │ - Score ranges valid?           │                │    │
│  │  │ - Missing fields tracked?       │                │    │
│  │  └─────────────────────────────────┘                │    │
│  │                                                      │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                  formatters.py                       │    │
│  ├─────────────────────────────────────────────────────┤    │
│  │                                                      │    │
│  │  ExtractionOutput                                    │    │
│  │        │                                             │    │
│  │        ▼                                             │    │
│  │  ┌─────────────────────────────────┐                │    │
│  │  │ format_extraction_for_display() │                │    │
│  │  └─────────────────────────────────┘                │    │
│  │        │                                             │    │
│  │        ├──────────────────────────┐                 │    │
│  │        ▼                          ▼                 │    │
│  │  ┌───────────┐            ┌───────────┐            │    │
│  │  │ UI Display│            │ JSON File │            │    │
│  │  │ (Streamlit)            │ (Export)  │            │    │
│  │  └───────────┘            └───────────┘            │    │
│  │                                                      │    │
│  │  Formatting Helpers:                                │    │
│  │  - format_currency()   £1.50M                       │    │
│  │  - format_percentage() 25.5%                        │    │
│  │  - format_date()       15 January 2024              │    │
│  │  - format_confidence_badge() ✅ High (95%)          │    │
│  │                                                      │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 📚 Usage Examples

### File Validation

```python
from utils import validate_docx_file

# Validate before processing
validation = validate_docx_file("uploaded_file.docx")

if validation["valid"]:
    print(f"File OK: {validation['file_info']['size_mb']}MB")
    # Proceed with processing
else:
    for error in validation["errors"]:
        print(f"❌ {error}")
```

### Formatting for Display

```python
from utils import format_extraction_for_display

# Get display-ready data
display_data = format_extraction_for_display(extraction)

# Use in Streamlit
st.write(f"Account: {display_data['account_holder']}")
st.write(f"Net Worth: {display_data['net_worth']}")
st.progress(display_data['summary']['completeness_score'])

for source in display_data['sources']:
    st.subheader(f"{source['source_id']}: {source['source_type']}")
    st.write(f"Completeness: {source['completeness']}")
```

### JSON Export

```python
from utils import export_to_json, export_batch_to_json

# Single export
path = export_to_json(extraction, "outputs/case_01_output.json")

# Batch export
paths = export_batch_to_json(
    extractions,
    output_dir="outputs/"
)
```
