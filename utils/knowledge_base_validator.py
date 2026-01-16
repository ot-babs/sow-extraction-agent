"""
Knowledge Base Validator.

This module validates extracted SOW data against the knowledge base requirements
to ensure all required fields are present and correctly typed.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from models.output_schema import ExtractionOutput


class KnowledgeBaseValidator:
    """Validates extractions against knowledge base requirements."""
    
    def __init__(self):
        """Load SOW requirements from knowledge base."""
        kb_path = Path(__file__).parent.parent / "knowledge_base" / "sow_requirements.json"
        with open(kb_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.requirements = data.get("source_of_wealth_types", {})
    
    def validate_source(
        self,
        source: Dict[str, Any],
        sow_type: str
    ) -> Dict[str, Any]:
        """
        Validate a single source of wealth against its type requirements.
        
        Args:
            source: Extracted source data
            sow_type: Type of source (e.g., 'employment_income')
            
        Returns:
            Validation result with missing fields and coverage metrics
        """
        type_reqs = self.requirements.get(sow_type, {})
        if not type_reqs:
            return {
                "valid": False,
                "error": f"Unknown SOW type: {sow_type}",
                "missing_fields": [],
                "coverage": 0.0
            }
        
        required_fields = type_reqs.get("required_fields", {})
        extracted_fields = source.get("extracted_fields", {})
        
        # Check for missing or null required fields
        missing = []
        present = 0
        
        for field_name in required_fields.keys():
            value = extracted_fields.get(field_name)
            if value is None or value == "":
                missing.append({
                    "field_name": field_name,
                    "description": required_fields[field_name].get("description", ""),
                    "examples": required_fields[field_name].get("examples", [])[:2]
                })
            else:
                present += 1
        
        total = len(required_fields)
        coverage = present / total if total > 0 else 0.0
        
        return {
            "valid": len(missing) == 0,
            "sow_type": sow_type,
            "total_required_fields": total,
            "fields_present": present,
            "fields_missing": len(missing),
            "coverage": coverage,
            "missing_fields": missing
        }
    
    def validate_extraction(
        self,
        extraction: ExtractionOutput
    ) -> Dict[str, Any]:
        """
        Validate entire extraction output.
        
        Args:
            extraction: Complete extraction output
            
        Returns:
            Comprehensive validation report
        """
        results = []
        
        for source in extraction.sources_of_wealth:
            validation = self.validate_source(
                source.model_dump(),
                source.source_type
            )
            results.append(validation)
        
        # Calculate aggregate metrics
        total_sources = len(results)
        fully_complete = sum(1 for r in results if r["valid"])
        avg_coverage = sum(r["coverage"] for r in results) / total_sources if total_sources > 0 else 0.0
        
        return {
            "total_sources": total_sources,
            "fully_complete_sources": fully_complete,
            "partially_complete_sources": total_sources - fully_complete,
            "average_coverage": avg_coverage,
            "source_validations": results,
            "overall_valid": fully_complete == total_sources
        }
    
    def get_missing_fields_summary(
        self,
        validation_result: Dict[str, Any]
    ) -> List[str]:
        """
        Generate human-readable summary of missing fields.
        
        Args:
            validation_result: Result from validate_extraction()
            
        Returns:
            List of formatted missing field messages
        """
        messages = []
        
        for source_val in validation_result["source_validations"]:
            if not source_val["valid"]:
                sow_type = source_val["sow_type"]
                missing = source_val["missing_fields"]
                
                messages.append(
                    f"\n{sow_type.upper()} - Missing {len(missing)} field(s):"
                )
                
                for field in missing:
                    name = field["field_name"]
                    desc = field["description"]
                    examples = field.get("examples", [])
                    
                    messages.append(f"  • {name}: {desc}")
                    if examples:
                        messages.append(f"    Examples: {', '.join(examples)}")
        
        return messages
    
    def get_required_fields(self, sow_type: str) -> List[str]:
        """
        Get list of required field names for a SOW type.
        
        Args:
            sow_type: Source of wealth type
            
        Returns:
            List of required field names
        """
        type_reqs = self.requirements.get(sow_type, {})
        required_fields = type_reqs.get("required_fields", {})
        return list(required_fields.keys())
    
    def get_field_info(self, sow_type: str, field_name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific field.
        
        Args:
            sow_type: Source of wealth type
            field_name: Name of the field
            
        Returns:
            Field information or None if not found
        """
        type_reqs = self.requirements.get(sow_type, {})
        required_fields = type_reqs.get("required_fields", {})
        return required_fields.get(field_name)
