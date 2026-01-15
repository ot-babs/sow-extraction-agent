"""
Output Formatting Utilities.

This module provides formatting functions for displaying and exporting
extraction results.

Features:
- Currency formatting
- Percentage formatting
- Date formatting
- Extraction result formatting for display
- JSON export functionality
"""

import json
import logging
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional, Union

from models import ExtractionOutput, SourceOfWealth
from models.confidence import ConfidenceLevel

logger = logging.getLogger(__name__)


def format_currency(
    amount: Optional[Union[int, float, Decimal]],
    currency: str = "GBP",
    include_symbol: bool = True,
) -> str:
    """
    Format a monetary amount for display.
    
    Args:
        amount: The amount to format
        currency: Currency code (GBP, USD, EUR, etc.)
        include_symbol: Whether to include currency symbol
        
    Returns:
        Formatted currency string
    """
    if amount is None:
        return "Not stated"
    
    symbols = {
        "GBP": "£",
        "USD": "$",
        "EUR": "€",
        "INR": "₹",
        "AED": "AED ",
    }
    
    symbol = symbols.get(currency, f"{currency} ") if include_symbol else ""
    
    # Format with thousand separators
    if isinstance(amount, Decimal):
        amount = float(amount)
    
    if amount >= 1_000_000:
        return f"{symbol}{amount/1_000_000:,.2f}M"
    elif amount >= 1_000:
        return f"{symbol}{amount:,.0f}"
    else:
        return f"{symbol}{amount:,.2f}"


def format_percentage(
    value: Optional[Union[int, float, Decimal]],
    decimal_places: int = 0,
) -> str:
    """
    Format a percentage value for display.
    
    Args:
        value: The percentage value (e.g., 25 for 25%)
        decimal_places: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    if value is None:
        return "Not stated"
    
    if isinstance(value, Decimal):
        value = float(value)
    
    return f"{value:.{decimal_places}f}%"


def format_date(
    date_value: Optional[str],
    input_format: Optional[str] = None,
    output_format: str = "%d %B %Y",
) -> str:
    """
    Format a date string for display.
    
    Args:
        date_value: The date string to format
        input_format: Expected input format (None for auto-detect)
        output_format: Desired output format
        
    Returns:
        Formatted date string
    """
    if not date_value:
        return "Not stated"
    
    # Handle special values
    if date_value.lower() in ("present", "current", "ongoing"):
        return "Present"
    
    # Try common date formats
    formats_to_try = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y-%m",
        "%B %Y",
        "%b %Y",
        "%Y",
    ]
    
    if input_format:
        formats_to_try.insert(0, input_format)
    
    for fmt in formats_to_try:
        try:
            parsed = datetime.strptime(date_value, fmt)
            return parsed.strftime(output_format)
        except ValueError:
            continue
    
    # Return original if no format works
    return date_value


def format_confidence_badge(
    level: Union[ConfidenceLevel, str],
    score: Optional[float] = None,
) -> str:
    """
    Format a confidence level as a badge for display.
    
    Args:
        level: Confidence level
        score: Optional numeric score
        
    Returns:
        Badge string with emoji indicator
    """
    if isinstance(level, str):
        try:
            level = ConfidenceLevel(level)
        except ValueError:
            return f"❓ {level}"
    
    badges = {
        ConfidenceLevel.HIGH: "✅ High",
        ConfidenceLevel.MEDIUM: "🔶 Medium",
        ConfidenceLevel.LOW: "⚠️ Low",
        ConfidenceLevel.UNCERTAIN: "❓ Uncertain",
    }
    
    badge = badges.get(level, f"❓ {level}")
    
    if score is not None:
        badge += f" ({score:.0%})"
    
    return badge


def format_source_for_display(source: SourceOfWealth) -> dict[str, Any]:
    """
    Format a SourceOfWealth for UI display.
    
    Args:
        source: The source to format
        
    Returns:
        Dictionary with formatted display values
    """
    # Format extracted fields
    formatted_fields = {}
    confidences = source.extracted_fields.get("_field_confidences", [])
    confidence_map = {fc.get("field_name"): fc for fc in confidences if isinstance(fc, dict)}
    
    for key, value in source.extracted_fields.items():
        if key.startswith("_"):
            continue
        
        # Get confidence for this field
        fc = confidence_map.get(key, {})
        conf_level = fc.get("confidence_level", "unknown")
        conf_score = fc.get("confidence_score")
        
        formatted_fields[key] = {
            "value": value if value is not None else "Not stated",
            "confidence": format_confidence_badge(conf_level, conf_score) if conf_level != "unknown" else None,
            "evidence": fc.get("evidence"),
        }
    
    return {
        "source_id": source.source_id,
        "source_type": source.source_type.replace("_", " ").title(),
        "description": source.description,
        "attributed_to": source.attributed_to,
        "completeness": f"{source.completeness_score:.0%}",
        "completeness_score": source.completeness_score,
        "fields": formatted_fields,
        "missing_fields": [
            {"name": mf.field_name, "reason": mf.reason}
            for mf in source.missing_fields
        ],
        "has_compliance_flags": bool(source.compliance_flags or source.compliance_risk_flags),
        "compliance_flags": (source.compliance_flags or []) + (source.compliance_risk_flags or []),
    }


def format_extraction_for_display(extraction: ExtractionOutput) -> dict[str, Any]:
    """
    Format an ExtractionOutput for UI display.
    
    Args:
        extraction: The extraction to format
        
    Returns:
        Dictionary with formatted display values
    """
    return {
        "case_id": extraction.metadata.case_id,
        "case_name": extraction.metadata.case_name,
        "account_holder": extraction.metadata.account_holder.name,
        "account_type": extraction.metadata.account_holder.type,
        "net_worth": format_currency(
            extraction.metadata.total_stated_net_worth,
            extraction.metadata.currency,
        ),
        "currency": extraction.metadata.currency,
        "summary": {
            "total_sources": extraction.summary.total_sources_identified,
            "complete_sources": extraction.summary.fully_complete_sources,
            "incomplete_sources": extraction.summary.sources_with_missing_fields,
            "overall_completeness": f"{extraction.summary.overall_completeness_score:.0%}",
            "completeness_score": extraction.summary.overall_completeness_score,
        },
        "sources": [
            format_source_for_display(source)
            for source in extraction.sources_of_wealth
        ],
        "follow_up_questions": extraction.recommended_follow_up_questions or [],
    }


def export_to_json(
    extraction: ExtractionOutput,
    output_path: Union[str, Path],
    pretty: bool = True,
) -> Path:
    """
    Export an extraction to a JSON file.
    
    Args:
        extraction: The extraction to export
        output_path: Path for the output file
        pretty: Whether to format JSON with indentation
        
    Returns:
        Path to the created file
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert to JSON-serializable dict
    data = extraction.to_json_dict()
    
    with open(path, "w", encoding="utf-8") as f:
        if pretty:
            json.dump(data, f, indent=2, ensure_ascii=False)
        else:
            json.dump(data, f, ensure_ascii=False)
    
    logger.info(f"Exported extraction to {path}")
    return path


def export_batch_to_json(
    extractions: list[ExtractionOutput],
    output_dir: Union[str, Path],
) -> list[Path]:
    """
    Export multiple extractions to JSON files.
    
    Args:
        extractions: List of extractions to export
        output_dir: Directory for output files
        
    Returns:
        List of paths to created files
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    paths = []
    for extraction in extractions:
        filename = f"{extraction.metadata.case_id}_output.json"
        path = export_to_json(extraction, output_dir / filename)
        paths.append(path)
    
    return paths


def generate_comparison_html(
    narrative: str,
    extraction: ExtractionOutput,
) -> str:
    """
    Generate HTML for side-by-side comparison view.
    
    Args:
        narrative: Original narrative text
        extraction: Extraction results
        
    Returns:
        HTML string for comparison display
    """
    # Split narrative into paragraphs
    paragraphs = narrative.split("\n\n")
    
    html_parts = ['<div class="comparison-container">']
    
    # Narrative side
    html_parts.append('<div class="narrative-panel">')
    html_parts.append('<h3>Original Narrative</h3>')
    for para in paragraphs:
        if para.strip():
            html_parts.append(f'<p>{para}</p>')
    html_parts.append('</div>')
    
    # Extraction side
    html_parts.append('<div class="extraction-panel">')
    html_parts.append('<h3>Extracted Information</h3>')
    
    for source in extraction.sources_of_wealth:
        html_parts.append(f'<div class="source-card">')
        html_parts.append(f'<h4>{source.source_id}: {source.source_type.replace("_", " ").title()}</h4>')
        html_parts.append(f'<p class="description">{source.description}</p>')
        html_parts.append(f'<p class="completeness">Completeness: {source.completeness_score:.0%}</p>')
        
        html_parts.append('<dl class="fields">')
        for key, value in source.extracted_fields.items():
            if not key.startswith("_"):
                display_value = value if value is not None else '<span class="missing">Not stated</span>'
                html_parts.append(f'<dt>{key.replace("_", " ").title()}</dt>')
                html_parts.append(f'<dd>{display_value}</dd>')
        html_parts.append('</dl>')
        
        html_parts.append('</div>')
    
    html_parts.append('</div>')
    html_parts.append('</div>')
    
    return "\n".join(html_parts)
