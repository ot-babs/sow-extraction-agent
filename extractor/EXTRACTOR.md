# Extractor Package

## Overview

This package contains document parsing utilities for the SOW Extraction Agent.

**Note:** SOW extraction logic has been moved to the agentic system in `agents/`. This package now only handles document parsing.

## Files

| File | Purpose |
|------|---------|
| `document_parser.py` | Parse .docx files to extract text |

## Document Parser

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

### Features

- Parse .docx files using python-docx library
- Extract text from all paragraphs
- Handle uploaded files via `parse_from_bytes()`
- Proper error handling for invalid/corrupted files

### Tests

See `tests/test_document_parser.py` for test coverage.
