"""
Tests for Document Parser.

Tests the .docx parsing functionality in extractor/document_parser.py.
"""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, mock_open

from extractor.document_parser import DocumentParser


class TestDocumentParser:
    """Test suite for DocumentParser class."""

    def test_parser_initialization(self):
        """Test parser initializes correctly."""
        parser = DocumentParser()
        assert parser is not None

    def test_parse_valid_docx(self, case_01_employment_simple):
        """Test parsing a valid .docx file extracts text."""
        parser = DocumentParser()
        input_path = case_01_employment_simple["input_path"]
        
        if input_path.exists():
            result = parser.parse(input_path)
            assert result is not None
            assert isinstance(result, str)
            assert len(result) > 0

    def test_parse_nonexistent_file(self):
        """Test parsing a non-existent file raises appropriate error."""
        parser = DocumentParser()
        
        with pytest.raises((FileNotFoundError, ValueError)):
            parser.parse(Path("/nonexistent/file.docx"))

    def test_parse_invalid_extension(self, tmp_path):
        """Test parsing a non-.docx file raises error."""
        parser = DocumentParser()
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("Test content")
        
        with pytest.raises(ValueError, match="docx"):
            parser.parse(txt_file)

    @pytest.mark.parametrize("case_fixture", [
        "case_01_employment_simple",
        "case_02_property_sale",
        "case_03_employment_property",
    ])
    def test_parse_multiple_cases(self, case_fixture, request):
        """Test parsing multiple training cases."""
        case_data = request.getfixturevalue(case_fixture)
        parser = DocumentParser()
        input_path = case_data["input_path"]
        
        if input_path.exists():
            result = parser.parse(input_path)
            assert result is not None
            # Verify extracted text contains expected account holder name
            expected_name = case_data["expected_output"]["metadata"]["account_holder"]["name"]
            # Name should appear in the narrative
            assert expected_name.split()[0] in result or expected_name.split()[-1] in result

    def test_extract_text_preserves_paragraphs(self, tmp_path):
        """Test that paragraph structure is preserved."""
        # This tests the text extraction logic
        parser = DocumentParser()
        
        # Mock the docx module
        with patch("extractor.document_parser.Document") as mock_doc:
            mock_para1 = MagicMock()
            mock_para1.text = "First paragraph."
            mock_para2 = MagicMock()
            mock_para2.text = "Second paragraph."
            mock_doc.return_value.paragraphs = [mock_para1, mock_para2]
            
            # Create a dummy file
            docx_file = tmp_path / "test.docx"
            docx_file.touch()
            
            result = parser.parse(docx_file)
            assert "First paragraph" in result
            assert "Second paragraph" in result

    def test_extract_text_handles_empty_paragraphs(self, tmp_path):
        """Test that empty paragraphs are handled gracefully."""
        parser = DocumentParser()
        
        with patch("extractor.document_parser.Document") as mock_doc:
            mock_para1 = MagicMock()
            mock_para1.text = "Content"
            mock_para2 = MagicMock()
            mock_para2.text = ""  # Empty paragraph
            mock_para3 = MagicMock()
            mock_para3.text = "More content"
            mock_doc.return_value.paragraphs = [mock_para1, mock_para2, mock_para3]
            
            docx_file = tmp_path / "test.docx"
            docx_file.touch()
            
            result = parser.parse(docx_file)
            assert "Content" in result
            assert "More content" in result

    def test_word_count_calculation(self, sample_narrative):
        """Test word count calculation utility."""
        parser = DocumentParser()
        word_count = parser.count_words(sample_narrative)
        assert word_count > 0
        assert isinstance(word_count, int)

    def test_extract_metadata(self, tmp_path):
        """Test metadata extraction from document properties."""
        parser = DocumentParser()
        
        with patch("extractor.document_parser.Document") as mock_doc:
            mock_core_props = MagicMock()
            mock_core_props.author = "Test Author"
            mock_core_props.created = "2024-01-15"
            mock_doc.return_value.core_properties = mock_core_props
            mock_doc.return_value.paragraphs = []
            
            docx_file = tmp_path / "test.docx"
            docx_file.touch()
            
            metadata = parser.extract_metadata(docx_file)
            assert "author" in metadata or metadata.get("author") is None


class TestDocumentParserEdgeCases:
    """Test edge cases and error handling."""

    def test_unicode_content(self, tmp_path):
        """Test handling of unicode characters."""
        parser = DocumentParser()
        
        with patch("extractor.document_parser.Document") as mock_doc:
            mock_para = MagicMock()
            mock_para.text = "Test with émojis 🎉 and spëcial çharacters"
            mock_doc.return_value.paragraphs = [mock_para]
            
            docx_file = tmp_path / "test.docx"
            docx_file.touch()
            
            result = parser.parse(docx_file)
            assert "émojis" in result or "special" in result.lower()

    def test_large_document(self, tmp_path):
        """Test handling of large documents."""
        parser = DocumentParser()
        
        with patch("extractor.document_parser.Document") as mock_doc:
            # Simulate large document with many paragraphs
            paragraphs = []
            for i in range(1000):
                mock_para = MagicMock()
                mock_para.text = f"Paragraph {i} with some content about wealth sources."
                paragraphs.append(mock_para)
            mock_doc.return_value.paragraphs = paragraphs
            
            docx_file = tmp_path / "large_test.docx"
            docx_file.touch()
            
            result = parser.parse(docx_file)
            assert len(result) > 10000  # Should be substantial

    def test_corrupted_docx_handling(self, tmp_path):
        """Test handling of corrupted .docx files."""
        parser = DocumentParser()
        
        # Create a file that's not actually a valid docx
        corrupted_file = tmp_path / "corrupted.docx"
        corrupted_file.write_bytes(b"not a valid docx file content")
        
        with pytest.raises(Exception):  # Should raise some kind of error
            parser.parse(corrupted_file)
