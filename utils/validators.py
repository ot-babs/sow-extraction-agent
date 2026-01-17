"""
Input Validation Utilities.

This module provides validation functions for inputs to the SOW
extraction system.

Features:
- File validation (.docx format)
- Extraction output validation
- SOW type validation
"""

import logging
from pathlib import Path
from typing import Any, Optional, Union

from models import ExtractionOutput, SOWType
from models.sow_types import get_required_fields

logger = logging.getLogger(__name__)


def validate_docx_file(
    file_path: Union[str, Path],
    max_size_mb: float = 10.0,
) -> dict[str, Any]:
    """
    Validate a .docx file for processing.
    
    Checks:
    - File exists
    - File has .docx extension
    - File is not empty
    - File is within size limit
    
    Args:
        file_path: Path to the file to validate
        max_size_mb: Maximum allowed file size in MB
        
    Returns:
        Dictionary with validation result and details
    """
    path = Path(file_path)
    errors = []
    warnings = []
    
    # Check existence
    if not path.exists():
        errors.append(f"File not found: {path}")
        return {
            "valid": False,
            "errors": errors,
            "warnings": warnings,
            "file_info": None,
        }
    
    # Check extension
    if path.suffix.lower() != ".docx":
        errors.append(f"Invalid file type: {path.suffix}. Expected .docx")
    
    # Check file size
    file_size = path.stat().st_size
    file_size_mb = file_size / (1024 * 1024)
    
    if file_size == 0:
        errors.append("File is empty")
    elif file_size_mb > max_size_mb:
        errors.append(f"File too large: {file_size_mb:.2f}MB (max: {max_size_mb}MB)")
    
    # Check if file is readable
    try:
        with open(path, "rb") as f:
            header = f.read(4)
            # Check for ZIP signature (docx files are ZIP archives)
            if header != b"PK\x03\x04":
                errors.append("File does not appear to be a valid .docx file")
    except IOError as e:
        errors.append(f"Cannot read file: {e}")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "file_info": {
            "path": str(path),
            "name": path.name,
            "size_bytes": file_size,
            "size_mb": round(file_size_mb, 2),
        },
    }


def validate_extraction_output(
    output: ExtractionOutput,
    strict: bool = False,
) -> dict[str, Any]:
    """
    Validate an extraction output for completeness and correctness.
    
    Checks:
    - Metadata is complete
    - All sources have valid types
    - Completeness scores are in valid range
    - Required fields are tracked correctly
    
    Args:
        output: The ExtractionOutput to validate
        strict: If True, require all fields to be present
        
    Returns:
        Dictionary with validation result and details
    """
    errors = []
    warnings = []
    
    # Validate metadata
    if not output.metadata.case_id:
        errors.append("Missing case_id in metadata")
    
    if not output.metadata.account_holder.name:
        warnings.append("Missing account holder name")
    
    # Validate sources
    for source in output.sources_of_wealth:
        # Check source type
        if not validate_sow_type(source.source_type)["valid"]:
            errors.append(f"Invalid source type: {source.source_type}")
            continue
        
        # Check source_id
        if not source.source_id:
            errors.append(f"Missing source_id for {source.source_type}")
        
        # Check completeness score range
        if not 0.0 <= source.completeness_score <= 1.0:
            errors.append(
                f"Invalid completeness score for {source.source_id}: "
                f"{source.completeness_score}"
            )
        
        # Validate required fields tracking
        if strict:
            required = get_required_fields(source.source_type)
            extracted = source.extracted_fields
            missing_names = [mf.field_name for mf in source.missing_fields]
            
            for field in required:
                value = extracted.get(field)
                is_missing = field in missing_names
                
                if value is None and not is_missing:
                    warnings.append(
                        f"{source.source_id}: Field '{field}' is null but "
                        f"not in missing_fields"
                    )
    
    # Validate summary
    if output.summary.total_sources_identified != len(output.sources_of_wealth):
        warnings.append(
            f"Summary count mismatch: {output.summary.total_sources_identified} "
            f"vs {len(output.sources_of_wealth)} actual sources"
        )
    
    if not 0.0 <= output.summary.overall_completeness_score <= 1.0:
        errors.append(
            f"Invalid overall completeness score: "
            f"{output.summary.overall_completeness_score}"
        )
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "source_count": len(output.sources_of_wealth),
        "overall_completeness": output.summary.overall_completeness_score,
    }


def validate_sow_type(sow_type: str) -> dict[str, Any]:
    """
    Validate a Source of Wealth type.
    
    Args:
        sow_type: The SOW type string to validate
        
    Returns:
        Dictionary with validation result and valid types
    """
    valid_types = [t.value for t in SOWType]
    
    is_valid = sow_type in valid_types
    
    return {
        "valid": is_valid,
        "sow_type": sow_type,
        "valid_types": valid_types,
        "suggestion": (
            None if is_valid 
            else _find_closest_type(sow_type, valid_types)
        ),
    }


def _find_closest_type(input_type: str, valid_types: list[str]) -> Optional[str]:
    """Find the closest matching valid type using simple string similarity."""
    input_lower = input_type.lower().replace(" ", "_").replace("-", "_")
    
    # Direct match check
    if input_lower in valid_types:
        return input_lower
    
    # Check for partial matches
    for valid in valid_types:
        if input_lower in valid or valid in input_lower:
            return valid
    
    return None


def validate_batch_input(
    file_paths: list[Union[str, Path]],
    max_batch_size: int = 10,
) -> dict[str, Any]:
    """
    Validate a batch of files for processing.
    
    Args:
        file_paths: List of file paths to validate
        max_batch_size: Maximum allowed batch size
        
    Returns:
        Dictionary with validation results for each file
    """
    if len(file_paths) > max_batch_size:
        return {
            "valid": False,
            "error": f"Batch size {len(file_paths)} exceeds maximum {max_batch_size}",
            "file_validations": [],
        }
    
    validations = []
    all_valid = True
    
    for path in file_paths:
        result = validate_docx_file(path)
        validations.append({
            "path": str(path),
            **result,
        })
        if not result["valid"]:
            all_valid = False
    
    return {
        "valid": all_valid,
        "total_files": len(file_paths),
        "valid_files": sum(1 for v in validations if v["valid"]),
        "invalid_files": sum(1 for v in validations if not v["valid"]),
        "file_validations": validations,
    }
