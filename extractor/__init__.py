"""
Extractor Package - Document parsing utilities.

This package contains:
- Document parsing for .docx files

Note: SOW extraction is now handled by the agentic system in agents/.
"""

from extractor.document_parser import DocumentParser, parse_docx

__all__ = [
    "DocumentParser",
    "parse_docx",
]
