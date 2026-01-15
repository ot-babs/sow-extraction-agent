"""
Extractor Package - Core SOW extraction logic.

This package contains:
- Document parsing for .docx files
- Main SOW extraction orchestration
- Per-field extraction with confidence scoring
- Source chain resolution for inheritance/gifts
"""

from extractor.document_parser import DocumentParser, parse_docx
from extractor.sow_extractor import SOWExtractor, extract_sow
from extractor.field_extractor import FieldExtractor
from extractor.chain_resolver import ChainResolver

__all__ = [
    "DocumentParser",
    "parse_docx",
    "SOWExtractor",
    "extract_sow",
    "FieldExtractor",
    "ChainResolver",
]
