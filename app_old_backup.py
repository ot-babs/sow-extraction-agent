"""
SOW Extraction Agent - Streamlit Application.

A web application for extracting Source of Wealth information from
client narratives using a knowledge-base driven reasoning agent.

Features:
- Single file upload and extraction
- Side-by-side view: Document LEFT, Results RIGHT (table format)
- Agent reasoning/thinking process displayed
- Per-field validation against Knowledge Base
- JSON export functionality
"""

import json
import logging
import io
import streamlit as st
import pandas as pd
import mammoth
from pathlib import Path
from typing import Optional, Dict, Any, List

from config import get_settings
from extractor import DocumentParser
from agents import SOWReasoningAgent, get_reasoning_agent, extract_sow
from models import AgentExtractionResult, get_kb

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="SOW Extraction Agent",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Custom CSS for better styling
st.markdown("""
<style>
    /* Main layout */
    .main .block-container {
        padding-top: 2rem;
        max-width: 100%;
    }
    
    /* Document panel */
    .document-panel {
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 15px;
        height: 100%;
        border: 1px solid #e9ecef;
    }
    
    /* Results panel */
    .results-panel {
        background-color: #ffffff;
        border-radius: 8px;
        padding: 15px;
    }
    
    /* Source cards */
    .source-complete {
        border-left: 4px solid #28a745 !important;
    }
    .source-partial {
        border-left: 4px solid #ffc107 !important;
    }
    .source-incomplete {
        border-left: 4px solid #dc3545 !important;
    }
    
    /* Reasoning steps */
    .reasoning-step {
        font-family: monospace;
        font-size: 0.85em;
        color: #495057;
        padding: 2px 0;
    }
    
    /* Field table */
    .field-table {
        width: 100%;
    }
    .field-present {
        color: #28a745;
    }
    .field-missing {
        color: #dc3545;
        font-style: italic;
    }
    
    /* Metrics */
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        margin: 5px 0;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    # Batch upload support - stores list of uploaded files
    if "uploaded_files" not in st.session_state:
        st.session_state.uploaded_files = []  # List of {name, bytes, narrative, result}
    if "active_file_index" not in st.session_state:
        st.session_state.active_file_index = 0
    # Legacy single-file support
    if "extraction_result" not in st.session_state:
        st.session_state.extraction_result = None
    if "narrative_text" not in st.session_state:
        st.session_state.narrative_text = None
    if "show_reasoning" not in st.session_state:
        st.session_state.show_reasoning = True


def render_header():
    """Render the application header."""
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.title("💰 SOW Extraction Agent")
        st.caption("Extract Source of Wealth information using AI-powered reasoning")
    
    with col2:
        settings = get_settings()
        if settings.validate_api_key():
            st.success("✅ API Connected")
        else:
            st.error("❌ API Key Missing")


def render_upload_section() -> Optional[str]:
    """Render the file upload section with batch support."""
    st.markdown("### 📤 Upload Documents")
    
    uploaded_files = st.file_uploader(
        "Upload SOW Narratives (.docx)",
        type=["docx"],
        accept_multiple_files=True,
        help="Upload one or more Word documents containing Source of Wealth narratives",
        label_visibility="collapsed",
    )
    
    if uploaded_files:
        parser = DocumentParser()
        
        # Process each uploaded file
        files_data = []
        for uploaded_file in uploaded_files:
            try:
                file_bytes = uploaded_file.getvalue()
                narrative = parser.parse_from_bytes(file_bytes)
                files_data.append({
                    "name": uploaded_file.name,
                    "bytes": file_bytes,
                    "narrative": narrative,
                    "result": None
                })
            except Exception as e:
                st.error(f"❌ Failed to parse {uploaded_file.name}: {e}")
        
        if files_data:
            st.session_state.uploaded_files = files_data
            
            # Show file count
            st.info(f"📁 {len(files_data)} file(s) loaded")
            
            # Extract all button
            if st.button("🚀 Extract All with AI Agent", type="primary", use_container_width=True):
                for i, file_data in enumerate(st.session_state.uploaded_files):
                    if file_data["result"] is None:  # Not yet processed
                        try:
                            case_id = Path(file_data["name"]).stem
                            
                            with st.status(f"🤖 Processing {file_data['name']} ({i+1}/{len(files_data)})...", expanded=True) as status:
                                steps_container = st.empty()
                                steps_list = []
                                
                                def on_step(step: str):
                                    steps_list.append(step)
                                    steps_container.markdown("\n\n".join(steps_list))
                                
                                agent = get_reasoning_agent()
                                result = agent.extract(file_data["narrative"], case_id, on_step=on_step)
                                
                                st.session_state.uploaded_files[i]["result"] = result
                                status.update(label=f"✅ {file_data['name']} complete!", state="complete", expanded=False)
                        
                        except Exception as e:
                            st.error(f"❌ Failed to extract {file_data['name']}: {e}")
                            logger.exception(f"Extraction error for {file_data['name']}")
                
                st.rerun()
            
            return files_data[0]["narrative"] if files_data else None
    
    return None


def render_document_panel(narrative: str, document_bytes: Optional[bytes] = None, key_prefix: str = "doc"):
    """Render the document preview panel (LEFT side)."""
    st.markdown("### 📄 Source Document")
    
    # Toggle between formatted and plain text view
    view_mode = st.radio(
        "View mode",
        ["📝 Formatted", "📄 Plain Text"],
        horizontal=True,
        label_visibility="collapsed",
        key=f"{key_prefix}_view_mode"
    )
    
    if view_mode == "📝 Formatted" and document_bytes:
        # Convert docx to HTML using mammoth
        try:
            result = mammoth.convert_to_html(io.BytesIO(document_bytes))
            html_content = result.value
            
            # Wrap in styled container
            styled_html = f"""
            <div style="
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                border: 1px solid #e0e0e0;
                max-height: 600px;
                overflow-y: auto;
                font-family: 'Georgia', serif;
                line-height: 1.6;
                color: #333;
            ">
                {html_content}
            </div>
            """
            st.markdown(styled_html, unsafe_allow_html=True)
        except Exception as e:
            st.warning(f"Could not render formatted view: {e}")
            st.text_area("Document Content", narrative, height=600, disabled=True, label_visibility="collapsed")
    else:
        # Plain text view
        st.text_area(
            "Document Content",
            narrative,
            height=600,
            disabled=True,
            label_visibility="collapsed",
        )
    
    # Document stats
    word_count = len(narrative.split())
    char_count = len(narrative)
    st.caption(f"📊 {word_count:,} words | {char_count:,} characters")


def render_results_panel(result: AgentExtractionResult):
    """Render the extraction results panel (RIGHT side)."""
    st.markdown("### 📊 Extraction Results")
    
    # Summary metrics
    summary = result.calculate_summary()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Sources Found", summary["total_sources"])
    with col2:
        st.metric("Complete", summary["complete_sources"])
    with col3:
        st.metric("Completeness", f"{summary['overall_completeness']:.0%}")
    
    # Progress bar
    st.progress(summary["overall_completeness"])
    
    st.divider()
    
    # Metadata section
    st.markdown("### 📋 Metadata")
    
    # Account holder info
    holder_name = result.account_holder.get('name', 'Unknown')
    holder_type = result.account_holder.get('type', 'individual')
    
    meta_col1, meta_col2 = st.columns(2)
    with meta_col1:
        st.markdown(f"**👤 Account Holder:** {holder_name}")
        st.caption(f"Type: {holder_type.title()}")
    
    with meta_col2:
        if result.total_stated_net_worth:
            formatted_worth = f"{result.currency} {result.total_stated_net_worth:,.0f}"
            st.markdown(f"**💰 Stated Net Worth:** {formatted_worth}")
        else:
            st.markdown("**💰 Stated Net Worth:** Not specified")
        st.caption(f"Currency: {result.currency}")
    
    st.divider()
    
    # Sources as tables
    st.markdown("### 💰 Sources of Wealth")
    
    for source in result.sources:
        render_source_table(source)
    
    # Follow-up questions
    if result.follow_up_questions:
        st.divider()
        st.markdown("### ❓ Recommended Follow-up Questions")
        for i, q in enumerate(result.follow_up_questions, 1):
            st.markdown(f"{i}. {q}")
    
    # Export
    st.divider()
    render_export_section(result)


def render_source_table(source):
    """Render a single source of wealth as a table validated against KB."""
    kb = get_kb()
    
    # Determine completeness styling
    if source.completeness_score == 1.0:
        status_icon = "✅"
        border_class = "source-complete"
    elif source.completeness_score >= 0.5:
        status_icon = "🔶"
        border_class = "source-partial"
    else:
        status_icon = "⚠️"
        border_class = "source-incomplete"
    
    display_name = kb.get_display_name(source.source_type)
    field_count = len(kb.get_field_names(source.source_type))
    filled_count = sum(1 for v in source.extracted_fields.values() if v is not None and v != "")
    
    # Expander for each source
    with st.expander(
        f"{status_icon} {source.source_id}: {display_name} ({filled_count}/{field_count} fields)",
        expanded=True
    ):
        st.caption(source.description)
        st.caption(f"📚 Validated against Knowledge Base • Completeness: {source.completeness_score:.0%}")
        
        # Build table data from KB required fields
        required_fields = kb.get_required_fields(source.source_type)
        
        table_data = []
        for field_name, field_def in required_fields.items():
            value = source.extracted_fields.get(field_name)
            confidence = source.field_confidences.get(field_name, 0.0)
            
            if value is not None and value != "":
                status = "✓"
                display_value = str(value)
            else:
                status = "✗"
                display_value = "Not stated"
            
            table_data.append({
                "Status": status,
                "Field": field_name.replace("_", " ").title(),
                "Value": display_value,
                "Required": field_def.get("description", "")[:50] + "...",
            })
        
        # Display as DataFrame
        df = pd.DataFrame(table_data)
        
        # Style the dataframe
        def style_status(val):
            if val == "✓":
                return "color: #28a745; font-weight: bold"
            else:
                return "color: #dc3545; font-weight: bold"
        
        def style_value(val):
            if val == "Not stated":
                return "color: #dc3545; font-style: italic"
            return ""
        
        styled_df = df.style.map(style_status, subset=["Status"]).map(style_value, subset=["Value"])
        
        st.dataframe(
            styled_df,
            hide_index=True,
            use_container_width=True,
        )
        
        # Missing fields summary
        if source.missing_fields:
            st.warning(f"⚠️ {len(source.missing_fields)} required fields missing")
        
        # Show reasoning if available and enabled
        if source.reasoning and st.session_state.show_reasoning:
            with st.expander("🧠 Agent Reasoning", expanded=False):
                for step in source.reasoning:
                    st.markdown(f"<div class='reasoning-step'>{step}</div>", unsafe_allow_html=True)


def render_reasoning_panel(result: AgentExtractionResult):
    """Render the agent's reasoning process."""
    st.markdown("### 🧠 Agent Reasoning Process")
    
    with st.expander("View Agent's Thinking Steps", expanded=False):
        for step in result.agent_reasoning_summary:
            if step.startswith("Step"):
                st.markdown(f"**{step}**")
            elif step.startswith("  →"):
                st.success(step)
            elif "⚠️" in step:
                st.warning(step)
            elif "✓" in step:
                st.success(step)
            else:
                st.text(step)


def render_export_section(result: AgentExtractionResult):
    """Render the export options."""
    st.markdown("### 📥 Export")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Standard JSON export (README format)
        json_output = result.to_output_json()
        json_str = json.dumps(json_output, indent=2, default=str)
        
        st.download_button(
            "⬇️ Download JSON",
            json_str,
            file_name=f"{result.case_id}_extraction.json",
            mime="application/json",
            use_container_width=True,
        )
    
    with col2:
        # View JSON
        if st.button("👁️ View JSON", use_container_width=True):
            st.json(json_output)


def render_sidebar():
    """Render sidebar with options."""
    with st.sidebar:
        st.title("⚙️ Options")
        
        st.session_state.show_reasoning = st.checkbox(
            "Show Agent Reasoning",
            value=True,
            help="Display the agent's thinking process for each source"
        )
        
        st.divider()
        
        # Knowledge Base info - SOURCE OF TRUTH
        st.markdown("### 📚 Knowledge Base")
        st.caption("**Source of Truth** for field requirements")
        
        kb = get_kb()
        st.info(f"✓ {len(kb.get_all_sow_types())} SOW types loaded from `sow_requirements.json`")
        
        with st.expander("View Required Fields by Type"):
            selected_type = st.selectbox(
                "Select SOW Type",
                options=kb.get_all_sow_types(),
                format_func=lambda x: kb.get_display_name(x),
                label_visibility="collapsed"
            )
            
            if selected_type:
                st.markdown(f"**{kb.get_display_name(selected_type)}**")
                st.caption(kb.get_description(selected_type))
                
                fields = kb.get_required_fields(selected_type)
                for field_name, field_def in fields.items():
                    st.markdown(f"• `{field_name}`")
                    st.caption(f"  {field_def.get('description', '')}")
        
        st.divider()
        
        # Reset button
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state.extraction_result = None
            st.session_state.narrative_text = None
            st.session_state.uploaded_files = []
            st.session_state.active_file_index = 0
            st.rerun()


def main():
    """Main application entry point."""
    # Initialize
    init_session_state()
    
    # Render header
    render_header()
    
    # Render sidebar
    render_sidebar()
    
    # Check if we have processed files (batch mode)
    processed_files = [f for f in st.session_state.uploaded_files if f.get("result") is not None]
    
    if processed_files:
        # BATCH RESULTS VIEW - Show tabs for each file
        
        # Create tabs for each file
        tab_names = [f"📄 {Path(f['name']).stem}" for f in processed_files]
        tabs = st.tabs(tab_names)
        
        for i, (tab, file_data) in enumerate(zip(tabs, processed_files)):
            with tab:
                result = file_data["result"]
                narrative = file_data["narrative"]
                document_bytes = file_data["bytes"]
                
                # Agent reasoning at top
                if st.session_state.show_reasoning:
                    render_reasoning_panel(result)
                
                st.divider()
                
                # Two-column layout: Document LEFT, Results RIGHT
                doc_col, results_col = st.columns([1, 1.5])
                
                with doc_col:
                    render_document_panel(narrative, document_bytes, key_prefix=f"doc_{i}")
                
                with results_col:
                    render_results_panel(result)
    
    elif st.session_state.extraction_result is not None:
        # SINGLE FILE LEGACY MODE
        result = st.session_state.extraction_result
        narrative = st.session_state.narrative_text
        
        # Agent reasoning at top
        if st.session_state.show_reasoning:
            render_reasoning_panel(result)
        
        st.divider()
        
        # Two-column layout: Document LEFT, Results RIGHT
        doc_col, results_col = st.columns([1, 1.5])
        
        with doc_col:
            render_document_panel(narrative, key_prefix="single")
        
        with results_col:
            render_results_panel(result)
    
    else:
        # UPLOAD VIEW
        render_upload_section()
        
        # Show sample preview if files loaded but not extracted
        if st.session_state.uploaded_files:
            with st.expander("📝 Document Previews", expanded=True):
                for file_data in st.session_state.uploaded_files[:3]:  # Show first 3
                    st.markdown(f"**{file_data['name']}**")
                    preview_text = file_data["narrative"][:500] + ("..." if len(file_data["narrative"]) > 500 else "")
                    st.caption(preview_text)
                    st.divider()


if __name__ == "__main__":
    main()
