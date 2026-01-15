"""
Document Parser.

This module handles parsing of .docx files to extract text content
for SOW extraction.

Features:
- Parse .docx files using python-docx
- Extract all text content including tables
- Handle various document structures
- Preserve paragraph structure for context
"""

import logging
from pathlib import Path
from typing import Optional, Union

from docx import Document
from docx.opc.exceptions import PackageNotFoundError

logger = logging.getLogger(__name__)


class DocumentParser:
    """
    Parser for .docx documents.
    
    Extracts text content from Word documents for SOW extraction.
    Handles paragraphs, tables, and various document structures.
    
    Example:
        ```python
        parser = DocumentParser()
        text = parser.parse("path/to/document.docx")
        ```
    """
    
    def __init__(self, include_tables: bool = True):
        """
        Initialize the document parser.
        
        Args:
            include_tables: Whether to extract text from tables
        """
        self.include_tables = include_tables
    
    def parse(self, file_path: Union[str, Path]) -> str:
        """
        Parse a .docx file and extract text content.
        
        Args:
            file_path: Path to the .docx file
            
        Returns:
            Extracted text content
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not a valid .docx
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {path}")
        
        if path.suffix.lower() != ".docx":
            raise ValueError(f"Expected .docx file, got: {path.suffix}")
        
        logger.info(f"Parsing document: {path.name}")
        
        try:
            doc = Document(str(path))
        except PackageNotFoundError:
            raise ValueError(f"Invalid or corrupted .docx file: {path}")
        
        # Extract text from paragraphs
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        
        # Extract text from tables if enabled
        if self.include_tables:
            for table in doc.tables:
                table_text = self._extract_table_text(table)
                if table_text:
                    paragraphs.append(table_text)
        
        full_text = "\n\n".join(paragraphs)
        
        logger.info(f"Extracted {len(full_text)} characters from {path.name}")
        
        return full_text
    
    def _extract_table_text(self, table) -> str:
        """
        Extract text from a table.
        
        Args:
            table: python-docx Table object
            
        Returns:
            Formatted table text
        """
        rows = []
        
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    cells.append(cell_text)
            
            if cells:
                rows.append(" | ".join(cells))
        
        return "\n".join(rows)
    
    def parse_from_bytes(self, content: bytes) -> str:
        """
        Parse a .docx file from bytes content.
        
        Useful for handling uploaded files in Streamlit.
        
        Args:
            content: Bytes content of the .docx file
            
        Returns:
            Extracted text content
        """
        import io
        
        try:
            doc = Document(io.BytesIO(content))
        except Exception as e:
            raise ValueError(f"Failed to parse document: {e}")
        
        # Extract text from paragraphs
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        
        # Extract text from tables if enabled
        if self.include_tables:
            for table in doc.tables:
                table_text = self._extract_table_text(table)
                if table_text:
                    paragraphs.append(table_text)
        
        return "\n\n".join(paragraphs)
    
    def get_document_info(self, file_path: Union[str, Path]) -> dict:
        """
        Get metadata about a document.
        
        Args:
            file_path: Path to the .docx file
            
        Returns:
            Dictionary with document metadata
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {path}")
        
        doc = Document(str(path))
        
        # Count elements
        para_count = len(doc.paragraphs)
        table_count = len(doc.tables)
        
        # Get core properties if available
        core_props = doc.core_properties
        
        return {
            "file_name": path.name,
            "file_size_bytes": path.stat().st_size,
            "paragraph_count": para_count,
            "table_count": table_count,
            "author": core_props.author if core_props else None,
            "created": str(core_props.created) if core_props and core_props.created else None,
            "modified": str(core_props.modified) if core_props and core_props.modified else None,
        }


def parse_docx(
    file_path: Union[str, Path],
    include_tables: bool = True,
) -> str:
    """
    Convenience function to parse a .docx file.
    
    Args:
        file_path: Path to the .docx file
        include_tables: Whether to extract text from tables
        
    Returns:
        Extracted text content
    """
    parser = DocumentParser(include_tables=include_tables)
    return parser.parse(file_path)
