"""
SOW Extraction Agent - Streamlit Application.

A web application for extracting Source of Wealth information from
client narratives using GPT-4.1.

Features:
- Single file upload and extraction
- Batch processing for multiple documents
- Side-by-side comparison view
- Per-field confidence highlighting
- JSON export functionality
- **NEW: Agentic extraction with parallel agents and chain-of-thought**
"""

import json
import logging
import streamlit as st
from pathlib import Path
from typing import Optional

from config import get_settings
from extractor import SOWExtractor, DocumentParser
from models import ExtractionOutput
from utils import (
    validate_docx_file,
    format_extraction_for_display,
    format_currency,
    format_confidence_badge,
    export_to_json,
)
from utils.knowledge_base_validator import KnowledgeBaseValidator

# Try to import agentic components (optional)
try:
    from agents import ExtractionOrchestrator
    AGENTIC_AVAILABLE = True
except ImportError:
    AGENTIC_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="SOW Extraction Agent",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .source-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
        border-left: 4px solid #4CAF50;
    }
    .missing-field {
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
    }
    .compliance-flag {
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
    }
    .confidence-high { color: #28a745; }
    .confidence-medium { color: #ffc107; }
    .confidence-low { color: #dc3545; }
    .stProgress > div > div > div { background-color: #4CAF50; }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "extraction_result" not in st.session_state:
        st.session_state.extraction_result = None
    if "narrative_text" not in st.session_state:
        st.session_state.narrative_text = None
    if "batch_results" not in st.session_state:
        st.session_state.batch_results = []
    if "current_view" not in st.session_state:
        st.session_state.current_view = "single"
    if "is_agentic_result" not in st.session_state:
        st.session_state.is_agentic_result = False


def render_sidebar():
    """Render the sidebar with configuration options."""
    st.sidebar.title("⚙️ Configuration")
    
    settings = get_settings()
    
    # API Key status
    if settings.validate_api_key():
        st.sidebar.success("✅ API Key Configured")
    else:
        st.sidebar.error("❌ API Key Missing")
        st.sidebar.info("Set OPENAI_API_KEY in .env file")
    
    st.sidebar.divider()
    
    # Extraction mode
    st.sidebar.subheader("Extraction Mode")
    
    if AGENTIC_AVAILABLE:
        extraction_mode = st.sidebar.radio(
            "Select Mode",
            options=["pipeline", "agentic"],
            format_func=lambda x: {
                "pipeline": "📊 Pipeline (Classic)",
                "agentic": "🤖 Agentic (Parallel + COT)",
            }[x],
            help="Agentic mode uses parallel agents with chain-of-thought reasoning",
        )
    else:
        extraction_mode = "pipeline"
        st.sidebar.info("🔒 Agentic mode requires LangChain")
    
    st.sidebar.divider()
    
    # Processing options
    st.sidebar.subheader("Processing Options")
    
    use_cache = st.sidebar.checkbox(
        "Enable Response Caching",
        value=True,
        help="Cache LLM responses to reduce API costs"
    )
    
    resolve_chains = st.sidebar.checkbox(
        "Resolve Source Chains",
        value=True,
        help="Trace inheritance/gift sources to their origin"
    )
    
    calculate_confidence = st.sidebar.checkbox(
        "Calculate Confidence Scores",
        value=True,
        help="Add per-field confidence scoring"
    )
    
    st.sidebar.divider()
    
    # View selection
    st.sidebar.subheader("View Mode")
    view_mode = st.sidebar.radio(
        "Select Mode",
        options=["single", "batch", "comparison"],
        format_func=lambda x: {
            "single": "📄 Single Document",
            "batch": "📚 Batch Processing",
            "comparison": "🔍 Side-by-Side View",
        }[x],
    )
    st.session_state.current_view = view_mode
    
    return {
        "use_cache": use_cache,
        "resolve_chains": resolve_chains,
        "calculate_confidence": calculate_confidence,
        "extraction_mode": extraction_mode,
    }


def render_single_upload(options: dict):
    """Render the single document upload and extraction view."""
    st.header("📄 Single Document Extraction")
    
    uploaded_file = st.file_uploader(
        "Upload SOW Narrative (.docx)",
        type=["docx"],
        help="Upload a Word document containing the Source of Wealth narrative",
    )
    
    if uploaded_file:
        # Parse document
        parser = DocumentParser()
        try:
            narrative = parser.parse_from_bytes(uploaded_file.getvalue())
            st.session_state.narrative_text = narrative
            
            # Show preview
            with st.expander("📝 Document Preview", expanded=False):
                st.text_area(
                    "Narrative Content",
                    narrative[:2000] + ("..." if len(narrative) > 2000 else ""),
                    height=200,
                    disabled=True,
                )
            
            # Extract button
            col1, col2 = st.columns([1, 3])
            with col1:
                extract_btn = st.button(
                    "🚀 Extract SOW",
                    type="primary",
                    use_container_width=True,
                )
            
            if extract_btn:
                with st.spinner("Extracting Source of Wealth information..."):
                    try:
                        case_id = Path(uploaded_file.name).stem
                        
                        if options["extraction_mode"] == "agentic" and AGENTIC_AVAILABLE:
                            # Use agentic extraction with parallel agents
                            st.info("🤖 Using Agentic Extraction (Parallel + Chain-of-Thought)")
                            
                            orchestrator = ExtractionOrchestrator(
                                max_workers=5,
                                confidence_threshold=0.7,
                                completeness_threshold=0.8,
                            )
                            
                            result = orchestrator.extract(narrative, case_id)
                            
                            # Convert to legacy format for display compatibility
                            st.session_state.extraction_result = result
                            st.session_state.is_agentic_result = True
                        else:
                            # Use classic pipeline extraction
                            extractor = SOWExtractor(
                                use_cache=options["use_cache"],
                                resolve_chains=options["resolve_chains"],
                                calculate_confidence=options["calculate_confidence"],
                            )
                            
                            result = extractor.extract_from_text(narrative, case_id)
                            st.session_state.extraction_result = result
                            st.session_state.is_agentic_result = False
                        
                        st.success("✅ Extraction complete!")
                        
                    except Exception as e:
                        st.error(f"❌ Extraction failed: {e}")
                        logger.exception("Extraction error")
        
        except Exception as e:
            st.error(f"❌ Failed to parse document: {e}")
    
    # Display results
    if st.session_state.extraction_result:
        if st.session_state.is_agentic_result:
            render_agentic_results(st.session_state.extraction_result)
        else:
            render_extraction_results(st.session_state.extraction_result)


def render_agentic_results(result):
    """Render results from agentic extraction (AgenticExtractionOutput from agents)."""
    st.divider()
    st.header("📊 Agentic Extraction Results")
    st.caption("🤖 Extracted using parallel agents with chain-of-thought reasoning")
    
    # Knowledge Base Validation (convert to ExtractionOutput format for validation)
    validator = KnowledgeBaseValidator()
    
    # Show validation for each source
    with st.expander("🔍 Knowledge Base Field Coverage", expanded=False):
        for source in result.sources:
            source_dict = {
                "source_type": source.source_type if isinstance(source.source_type, str) else source.source_type.value,
                "extracted_fields": source.extracted_fields or {}
            }
            validation = validator.validate_source(source_dict, source_dict["source_type"])
            
            coverage_pct = validation["coverage"] * 100
            coverage_color = "🟢" if validation["valid"] else "🟡" if coverage_pct > 70 else "🔴"
            
            st.write(
                f"{coverage_color} **{source.source_id}** ({source_dict['source_type']}): "
                f"{validation['fields_present']}/{validation['total_required_fields']} fields "
                f"({coverage_pct:.0f}% coverage)"
            )
            
            if validation["missing_fields"]:
                for field in validation["missing_fields"]:
                    st.caption(f"  • Missing: **{field['field_name']}** - {field['description']}")
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Sources", len(result.sources))
    
    with col2:
        # Count sources that have no missing fields (complete sources)
        complete = sum(1 for s in result.sources if not s.missing_fields)
        st.metric("Complete Sources", complete)
    
    with col3:
        # Total missing fields across all sources
        total_missing = sum(len(s.missing_fields) for s in result.sources)
        st.metric("Missing Fields", total_missing)
    
    with col4:
        # overall_confidence is now a string
        confidence_val = result.overall_confidence if isinstance(result.overall_confidence, str) else result.overall_confidence.value
        st.metric("Confidence", confidence_val.title())
    
    # Sources of Wealth
    st.subheader("💰 Sources of Wealth")
    
    for source in result.sources:
        render_agentic_source_card(source, result.missing_fields)
    
    # Origin chains
    sources_with_chains = [s for s in result.sources if s.origin_chain]
    if sources_with_chains:
        st.subheader("🔗 Origin Chain Traces")
        for source in sources_with_chains:
            if source.origin_chain:
                source_type_display = source.source_type if isinstance(source.source_type, str) else source.source_type.value
                st.markdown(f"**{source.source_id} - {source_type_display}**")
                for level in source.origin_chain:
                    st.write(f"  └─ Level {level.get('level', '?')}: {level.get('description', level.get('source', 'N/A'))}")
    
    # Extraction notes
    if result.extraction_notes:
        st.subheader("📝 Extraction Notes")
        for note in result.extraction_notes:
            st.write(f"- {note}")
    
    # Export options
    st.divider()
    st.subheader("📥 Export")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Build JSON export
        export_data = {
            "case_id": result.case_id,
            "overall_confidence": result.overall_confidence if isinstance(result.overall_confidence, str) else result.overall_confidence.value,
            "sources": [
                {
                    "source_id": s.source_id,
                    "source_type": s.source_type if isinstance(s.source_type, str) else s.source_type.value,
                    "description": s.description,
                    "confidence": s.confidence if isinstance(s.confidence, str) else (s.confidence.value if s.confidence else None),
                    "extracted_fields": s.extracted_fields,
                    "origin_chain": s.origin_chain,
                }
                for s in result.sources
            ],
            "missing_fields": [
                {"field_name": mf.field_name, "source_id": mf.source_id, "reason": mf.reason}
                for mf in (result.missing_fields or [])
            ],
            "extraction_notes": result.extraction_notes,
        }
        json_str = json.dumps(export_data, indent=2)
        st.download_button(
            "⬇️ Download JSON",
            json_str,
            file_name=f"{result.case_id}_agentic_output.json",
            mime="application/json",
        )


def render_agentic_source_card(source, all_missing_fields=None):
    """Render a source card for agentic extraction results."""
    from models import ConfidenceLevel
    
    # Get confidence as string
    confidence_str = source.confidence if isinstance(source.confidence, str) else (source.confidence.value if source.confidence else "LOW")
    
    # Determine card style based on confidence
    if confidence_str == "HIGH":
        border_color = "#28a745"
        icon = "✅"
    elif confidence_str == "MEDIUM":
        border_color = "#ffc107"
        icon = "🔶"
    else:
        border_color = "#dc3545"
        icon = "⚠️"
    
    # Get source type as string
    source_type_str = source.source_type if isinstance(source.source_type, str) else source.source_type.value
    
    with st.container():
        st.markdown(
            f"""
            <div style="border-left: 4px solid {border_color}; padding-left: 15px; margin: 10px 0;">
            """,
            unsafe_allow_html=True,
        )
        
        # Header
        header_col1, header_col2 = st.columns([3, 1])
        with header_col1:
            st.markdown(f"### {icon} {source.source_id}: {source_type_str.replace('_', ' ').title()}")
        with header_col2:
            st.markdown(f"**Confidence: {confidence_str.title()}**")
        
        st.caption(source.description)
        
        # Extracted fields
        if source.extracted_fields:
            st.markdown("**Extracted Fields:**")
            for key, value in source.extracted_fields.items():
                if key.startswith("_"):
                    continue
                display_value = value if value is not None else "*Not stated*"
                st.write(f"- **{key.replace('_', ' ').title()}:** {display_value}")
        
        # Missing fields - use source.missing_fields directly (each source has its own)
        if source.missing_fields:
            st.markdown("**⚠️ Missing Fields:**")
            for mf in source.missing_fields:
                st.write(f"- {mf.field_name}: *{mf.reason}*")
        
        # Origin chain preview
        if source.origin_chain:
            st.markdown("**🔗 Origin Traced:**")
            st.caption(f"{len(source.origin_chain)} levels traced to terminal source")
        
        st.markdown("</div>", unsafe_allow_html=True)
        st.divider()


def render_batch_upload(options: dict):
    """Render the batch processing view."""
    st.header("📚 Batch Processing")
    
    uploaded_files = st.file_uploader(
        "Upload Multiple SOW Narratives (.docx)",
        type=["docx"],
        accept_multiple_files=True,
        help="Upload multiple Word documents for batch processing",
    )
    
    if uploaded_files:
        st.info(f"📁 {len(uploaded_files)} files selected")
        
        # Show file list
        with st.expander("📋 File List", expanded=False):
            for f in uploaded_files:
                st.write(f"- {f.name}")
        
        # Process button
        if st.button("🚀 Process All", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            results = []
            parser = DocumentParser()
            extractor = SOWExtractor(
                use_cache=options["use_cache"],
                resolve_chains=options["resolve_chains"],
                calculate_confidence=options["calculate_confidence"],
            )
            
            for i, file in enumerate(uploaded_files):
                status_text.text(f"Processing {file.name}...")
                
                try:
                    narrative = parser.parse_from_bytes(file.getvalue())
                    case_id = Path(file.name).stem
                    result = extractor.extract_from_text(narrative, case_id)
                    results.append({"file": file.name, "result": result, "error": None})
                except Exception as e:
                    results.append({"file": file.name, "result": None, "error": str(e)})
                
                progress_bar.progress((i + 1) / len(uploaded_files))
            
            st.session_state.batch_results = results
            status_text.text("✅ Batch processing complete!")
    
    # Display batch results
    if st.session_state.batch_results:
        render_batch_results(st.session_state.batch_results)


def render_comparison_view(options: dict):
    """Render the side-by-side comparison view."""
    st.header("🔍 Side-by-Side Comparison")
    
    if not st.session_state.extraction_result or not st.session_state.narrative_text:
        st.info("👆 Upload and extract a document first to see the comparison view")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📝 Original Narrative")
        st.text_area(
            "Narrative",
            st.session_state.narrative_text,
            height=600,
            disabled=True,
            label_visibility="collapsed",
        )
    
    with col2:
        st.subheader("📊 Extracted Information")
        result = st.session_state.extraction_result
        
        # Summary metrics
        mcol1, mcol2, mcol3 = st.columns(3)
        with mcol1:
            st.metric("Sources Found", result.summary.total_sources_identified)
        with mcol2:
            st.metric("Complete", result.summary.fully_complete_sources)
        with mcol3:
            st.metric("Completeness", f"{result.summary.overall_completeness_score:.0%}")
        
        # Sources
        for source in result.sources_of_wealth:
            with st.container():
                st.markdown(f"**{source.source_id}**: {source.source_type.replace('_', ' ').title()}")
                st.caption(source.description)
                
                # Fields
                for key, value in source.extracted_fields.items():
                    if not key.startswith("_"):
                        display_value = value if value is not None else "❓ Not stated"
                        st.write(f"- **{key.replace('_', ' ').title()}**: {display_value}")
                
                st.divider()


def render_extraction_results(result: ExtractionOutput):
    """Render the extraction results."""
    st.divider()
    st.header("📊 Extraction Results")
    
    # Knowledge Base Validation
    validator = KnowledgeBaseValidator()
    validation_result = validator.validate_extraction(result)
    
    # Show validation status
    if not validation_result["overall_valid"]:
        with st.expander("⚠️ Knowledge Base Validation - Missing Required Fields", expanded=False):
            st.warning(
                f"**{validation_result['partially_complete_sources']} of {validation_result['total_sources']} sources** "
                f"are missing required fields from the knowledge base."
            )
            
            missing_summary = validator.get_missing_fields_summary(validation_result)
            for msg in missing_summary:
                if msg.startswith("\n"):
                    st.markdown(f"**{msg.strip()}**")
                else:
                    st.write(msg)
    else:
        st.success("✅ All required fields validated against knowledge base")
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Sources",
            result.summary.total_sources_identified,
        )
    
    with col2:
        st.metric(
            "Complete Sources",
            result.summary.fully_complete_sources,
        )
    
    with col3:
        st.metric(
            "Incomplete Sources",
            result.summary.sources_with_missing_fields,
        )
    
    with col4:
        completeness = result.summary.overall_completeness_score
        st.metric(
            "Overall Completeness",
            f"{completeness:.0%}",
        )
    
    # Progress bar for completeness
    st.progress(result.summary.overall_completeness_score)
    
    # Account holder info
    st.subheader("👤 Account Holder")
    acol1, acol2, acol3 = st.columns(3)
    with acol1:
        st.write(f"**Name:** {result.metadata.account_holder.name}")
    with acol2:
        st.write(f"**Type:** {result.metadata.account_holder.type}")
    with acol3:
        net_worth = format_currency(
            result.metadata.total_stated_net_worth,
            result.metadata.currency,
        )
        st.write(f"**Net Worth:** {net_worth}")
    
    # Sources of Wealth
    st.subheader("💰 Sources of Wealth")
    
    for source in result.sources_of_wealth:
        render_source_card(source)
    
    # Follow-up questions
    if result.recommended_follow_up_questions:
        st.subheader("❓ Recommended Follow-up Questions")
        for i, question in enumerate(result.recommended_follow_up_questions, 1):
            st.write(f"{i}. {question}")
    
    # Export options
    st.divider()
    st.subheader("📥 Export")
    
    col1, col2 = st.columns(2)
    
    with col1:
        json_str = json.dumps(result.to_json_dict(), indent=2)
        st.download_button(
            "⬇️ Download JSON",
            json_str,
            file_name=f"{result.metadata.case_id}_output.json",
            mime="application/json",
        )
    
    with col2:
        if st.button("📋 Copy to Clipboard"):
            st.code(json_str, language="json")


def render_source_card(source):
    """Render a source of wealth card."""
    # Determine card style based on completeness
    completeness = source.completeness_score
    if completeness == 1.0:
        border_color = "#28a745"
        icon = "✅"
    elif completeness >= 0.7:
        border_color = "#ffc107"
        icon = "🔶"
    else:
        border_color = "#dc3545"
        icon = "⚠️"
    
    with st.container():
        st.markdown(
            f"""
            <div style="border-left: 4px solid {border_color}; padding-left: 15px; margin: 10px 0;">
            """,
            unsafe_allow_html=True,
        )
        
        # Header
        header_col1, header_col2 = st.columns([3, 1])
        with header_col1:
            st.markdown(f"### {icon} {source.source_id}: {source.source_type.replace('_', ' ').title()}")
        with header_col2:
            st.markdown(f"**Completeness: {completeness:.0%}**")
        
        st.caption(source.description)
        
        if source.attributed_to:
            st.write(f"**Attributed to:** {source.attributed_to}")
        
        # Extracted fields
        st.markdown("**Extracted Fields:**")
        
        # Get confidence data if available
        confidences = source.extracted_fields.get("_field_confidences", [])
        confidence_map = {
            fc.get("field_name"): fc 
            for fc in confidences 
            if isinstance(fc, dict)
        }
        
        for key, value in source.extracted_fields.items():
            if key.startswith("_"):
                continue
            
            fc = confidence_map.get(key, {})
            conf_level = fc.get("confidence_level")
            conf_score = fc.get("confidence_score")
            
            display_value = value if value is not None else "*Not stated*"
            
            if conf_level:
                badge = format_confidence_badge(conf_level, conf_score)
                st.write(f"- **{key.replace('_', ' ').title()}:** {display_value} {badge}")
            else:
                st.write(f"- **{key.replace('_', ' ').title()}:** {display_value}")
        
        # Missing fields
        if source.missing_fields:
            st.markdown("**⚠️ Missing Fields:**")
            for mf in source.missing_fields:
                st.write(f"- {mf.field_name}: *{mf.reason}*")
        
        # Compliance flags
        all_flags = (source.compliance_flags or []) + (source.compliance_risk_flags or [])
        if all_flags:
            st.markdown("**🚨 Compliance Flags:**")
            for flag in all_flags:
                st.warning(flag)
        
        st.markdown("</div>", unsafe_allow_html=True)
        st.divider()


def render_batch_results(results: list):
    """Render batch processing results."""
    st.divider()
    st.header("📊 Batch Results")
    
    # Summary
    successful = sum(1 for r in results if r["result"] is not None)
    failed = len(results) - successful
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Successful", successful)
    with col2:
        st.metric("Failed", failed)
    
    # Results table
    st.subheader("Results Summary")
    
    for r in results:
        if r["result"]:
            result = r["result"]
            st.write(
                f"✅ **{r['file']}**: "
                f"{result.summary.total_sources_identified} sources, "
                f"{result.summary.overall_completeness_score:.0%} complete"
            )
        else:
            st.write(f"❌ **{r['file']}**: {r['error']}")
    
    # Batch export
    st.divider()
    if st.button("⬇️ Export All as JSON"):
        all_results = {}
        for r in results:
            if r["result"]:
                all_results[r["file"]] = r["result"].to_json_dict()
        
        json_str = json.dumps(all_results, indent=2)
        st.download_button(
            "Download Batch Results",
            json_str,
            file_name="batch_extraction_results.json",
            mime="application/json",
        )


def main():
    """Main application entry point."""
    # Initialize
    init_session_state()
    
    # Title
    st.title("💰 SOW Extraction Agent")
    st.caption("Extract Source of Wealth information from client narratives using AI")
    
    # Sidebar
    options = render_sidebar()
    
    # Main content based on view mode
    if st.session_state.current_view == "single":
        render_single_upload(options)
    elif st.session_state.current_view == "batch":
        render_batch_upload(options)
    elif st.session_state.current_view == "comparison":
        render_comparison_view(options)


if __name__ == "__main__":
    main()
