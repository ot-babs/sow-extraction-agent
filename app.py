"""
SOW Extraction Agent - Streamlit Application.

A web application for extracting Source of Wealth information from
client narratives using a knowledge-base driven reasoning agent.

Features:
- Batch file upload and extraction
- Side-by-side view: Document LEFT, Results RIGHT (table format)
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
    page_title="Source of Wealth Extraction",
    page_icon=":material/account_balance:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Professional CSS styling
st.markdown("""
<style>
    /* Clean professional layout */
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1rem;
        max-width: 100%;
    }
    
    /* Header styling */
    .app-header {
        background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    
    .app-header h1 {
        margin: 0;
        font-size: 1.75rem;
        font-weight: 600;
    }
    
    .app-header p {
        margin: 0.5rem 0 0 0;
        opacity: 0.9;
        font-size: 0.95rem;
    }
    
    /* Document panel */
    .document-container {
        background-color: #ffffff;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #e5e7eb;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    
    /* Results panel */
    .results-container {
        background-color: #ffffff;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #e5e7eb;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    
    /* Source cards */
    .source-header {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-weight: 600;
    }
    
    /* Metrics cards */
    [data-testid="stMetric"] {
        background-color: #f8fafc;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #e5e7eb;
    }
    
    /* Progress bar */
    .stProgress > div > div {
        background-color: #10b981;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Professional text styling */
    .section-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #1e293b;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    /* Status indicators */
    .status-complete { color: #10b981; }
    .status-partial { color: #f59e0b; }
    .status-incomplete { color: #ef4444; }
    
    /* Missing value styling */
    .missing-value {
        color: #dc2626 !important;
        font-style: italic;
        font-weight: 500;
    }
    
    /* Clean buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
    }
    
    /* File uploader */
    [data-testid="stFileUploader"] {
        border: 2px dashed #d1d5db;
        border-radius: 12px;
        padding: 2rem;
        background: #fafafa;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #f1f5f9;
        border-radius: 8px 8px 0 0;
        padding: 0.5rem 1.5rem;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #1e3a5f;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "uploaded_files" not in st.session_state:
        st.session_state.uploaded_files = []
    if "active_file_index" not in st.session_state:
        st.session_state.active_file_index = 0
    if "extraction_result" not in st.session_state:
        st.session_state.extraction_result = None
    if "narrative_text" not in st.session_state:
        st.session_state.narrative_text = None
    if "show_reasoning" not in st.session_state:
        st.session_state.show_reasoning = False  # Hidden by default for end users


def render_header():
    """Render the application header."""
    st.markdown("""
    <div class="app-header">
        <h1>Source of Wealth Extraction</h1>
        <p>AI-powered extraction and validation of wealth source documentation</p>
    </div>
    """, unsafe_allow_html=True)


def render_upload_section() -> Optional[str]:
    """Render the file upload section with batch support."""
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("#### :material/upload_file: Upload Documents")
        
        uploaded_files = st.file_uploader(
            "Upload SOW Narratives",
            type=["docx"],
            accept_multiple_files=True,
            help="Upload one or more Word documents (.docx) containing Source of Wealth narratives",
            label_visibility="collapsed",
        )
        
        if uploaded_files:
            parser = DocumentParser()
            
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
                    st.error(f"Failed to parse {uploaded_file.name}: {e}")
            
            if files_data:
                st.session_state.uploaded_files = files_data
                
                st.info(f":material/folder: {len(files_data)} document(s) ready for processing")
                
                if st.button(
                    ":material/play_arrow: Extract All",
                    type="primary",
                    use_container_width=True
                ):
                    for i, file_data in enumerate(st.session_state.uploaded_files):
                        if file_data["result"] is None:
                            file_name = file_data['name']
                            
                            with st.status(
                                f":material/psychology: Analyzing {file_name}...",
                                expanded=False
                            ) as status:
                                reasoning_steps = []
                                
                                def on_step(step: str):
                                    """Callback to update status with each reasoning step."""
                                    reasoning_steps.append(step)
                                    status.update(label=f":material/psychology: {step[:60]}...")
                                    st.write(f":material/chevron_right: {step}")
                                
                                try:
                                    case_id = Path(file_name).stem
                                    agent = get_reasoning_agent()
                                    result = agent.extract(
                                        file_data["narrative"], 
                                        case_id,
                                        on_step=on_step
                                    )
                                    
                                    st.session_state.uploaded_files[i]["result"] = result
                                    st.session_state.uploaded_files[i]["reasoning_steps"] = reasoning_steps
                                    
                                    status.update(
                                        label=f":material/check_circle: {file_name} — Complete",
                                        state="complete",
                                        expanded=False
                                    )
                                    
                                except Exception as e:
                                    status.update(
                                        label=f":material/error: {file_name} — Failed",
                                        state="error"
                                    )
                                    st.error(f"Error: {e}")
                                    logger.exception(f"Extraction error for {file_name}")
                    
                    st.rerun()
                
                return files_data[0]["narrative"] if files_data else None
    
    return None


def render_document_panel(narrative: str, document_bytes: Optional[bytes] = None, key_prefix: str = "doc"):
    """Render the document preview panel."""
    st.markdown("#### :material/description: Source Document")
    
    view_mode = st.radio(
        "View mode",
        ["Formatted", "Plain Text"],
        horizontal=True,
        label_visibility="collapsed",
        key=f"{key_prefix}_view_mode"
    )
    
    if view_mode == "Formatted" and document_bytes:
        try:
            result = mammoth.convert_to_html(io.BytesIO(document_bytes))
            html_content = result.value
            
            styled_html = f"""
            <div style="
                background-color: #ffffff;
                padding: 1.5rem;
                border-radius: 8px;
                border: 1px solid #e5e7eb;
                max-height: 550px;
                overflow-y: auto;
                font-family: 'Georgia', serif;
                line-height: 1.7;
                color: #374151;
            ">
                {html_content}
            </div>
            """
            st.markdown(styled_html, unsafe_allow_html=True)
        except Exception as e:
            st.text_area("Document Content", narrative, height=550, disabled=True, label_visibility="collapsed")
    else:
        st.text_area(
            "Document Content",
            narrative,
            height=550,
            disabled=True,
            label_visibility="collapsed",
        )
    
    word_count = len(narrative.split())
    st.caption(f"{word_count:,} words")


def render_results_panel(result: AgentExtractionResult, key_prefix: str = "result"):
    """Render the extraction results panel."""
    st.markdown("#### :material/analytics: Extraction Results")
    
    summary = result.calculate_summary()
    
    # Metrics row
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Sources Identified", summary["total_sources"])
    with col2:
        st.metric("Complete", summary["complete_sources"])
    with col3:
        st.metric("Completeness", f"{summary['overall_completeness']:.0%}")
    
    st.progress(summary["overall_completeness"])
    
    st.divider()
    
    # Account holder info
    st.markdown("#### :material/person: Account Holder")
    
    holder_name = result.account_holder.get('name', 'Unknown')
    holder_type = result.account_holder.get('type', 'individual')
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**{holder_name}**")
        st.caption(holder_type.title())
    
    with col2:
        if result.total_stated_net_worth:
            formatted_worth = f"{result.currency} {result.total_stated_net_worth:,.0f}"
            st.markdown(f"**{formatted_worth}**")
            st.caption("Stated Net Worth")
        else:
            st.markdown("**Not specified**")
            st.caption("Stated Net Worth")
    
    st.divider()
    
    # Sources
    st.markdown("#### :material/account_balance_wallet: Wealth Sources")
    
    for source in result.sources:
        render_source_table(source)
    
    # Follow-up questions
    if result.follow_up_questions:
        st.divider()
        st.markdown("#### :material/help: Recommended Follow-up")
        for i, q in enumerate(result.follow_up_questions, 1):
            st.markdown(f"{i}. {q}")
    
    st.divider()
    render_export_section(result, key_prefix=key_prefix)


def render_source_table(source):
    """Render a single source of wealth as a table."""
    kb = get_kb()
    
    # Status icon based on completeness
    if source.completeness_score == 1.0:
        status = ":material/check_circle:"
        status_class = "status-complete"
    elif source.completeness_score >= 0.5:
        status = ":material/warning:"
        status_class = "status-partial"
    else:
        status = ":material/error:"
        status_class = "status-incomplete"
    
    display_name = kb.get_display_name(source.source_type)
    field_count = len(kb.get_field_names(source.source_type))
    filled_count = sum(1 for v in source.extracted_fields.values() if v is not None and v != "")
    
    with st.expander(
        f"{status} {display_name} ({filled_count}/{field_count} fields) — {source.completeness_score:.0%}",
        expanded=True
    ):
        st.caption(source.description)
        
        required_fields = kb.get_required_fields(source.source_type)
        
        table_data = []
        for field_name, field_def in required_fields.items():
            value = source.extracted_fields.get(field_name)
            confidence = source.field_confidences.get(field_name, 0.0)
            
            if value is not None and value != "":
                status_mark = "✓"
                display_value = str(value)
                is_missing = False
                conf_display = f"{confidence:.0%}" if confidence > 0 else "—"
            else:
                status_mark = "✗"
                display_value = "Missing"
                is_missing = True
                conf_display = "—"
            
            table_data.append({
                "": status_mark,
                "Field": field_name.replace("_", " ").title(),
                "Value": display_value,
                "Confidence": conf_display,
                "_missing": is_missing
            })
        
        df = pd.DataFrame(table_data)
        
        def style_status(val):
            if val == "✓":
                return "color: #10b981; font-weight: bold"
            return "color: #dc2626; font-weight: bold"  # Red for missing
        
        def style_value(val):
            if val == "Missing":
                return "color: #dc2626; font-style: italic; font-weight: 500"  # Red for missing
            return "color: #1e293b"
        
        def style_confidence(val):
            if val == "—":
                return "color: #9ca3af"
            try:
                conf_val = int(val.replace("%", "")) / 100
                if conf_val >= 0.8:
                    return "color: #10b981; font-weight: 500"  # Green for high
                elif conf_val >= 0.5:
                    return "color: #f59e0b; font-weight: 500"  # Amber for medium
                else:
                    return "color: #dc2626; font-weight: 500"  # Red for low
            except:
                return "color: #9ca3af"
        
        # Hide the _missing helper column
        display_df = df[["", "Field", "Value", "Confidence"]]
        styled_df = display_df.style.map(style_status, subset=[""]).map(style_value, subset=["Value"]).map(style_confidence, subset=["Confidence"])
        
        st.dataframe(
            styled_df,
            hide_index=True,
            use_container_width=True,
        )
        
        if source.missing_fields:
            st.caption(f":material/info: {len(source.missing_fields)} required field(s) not found in document")


def render_export_section(result: AgentExtractionResult, key_prefix: str = "export"):
    """Render the export options."""
    st.markdown("#### :material/download: Export")
    
    json_output = result.to_output_json()
    json_str = json.dumps(json_output, indent=2, default=str)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.download_button(
            ":material/download: Download JSON",
            json_str,
            file_name=f"{result.case_id}_extraction.json",
            mime="application/json",
            key=f"{key_prefix}_download",
        )
    
    with col2:
        if st.button(":material/visibility: Preview JSON", key=f"{key_prefix}_preview"):
            st.json(json_output)


def render_sidebar():
    """Render sidebar with options."""
    with st.sidebar:
        st.markdown("### :material/settings: Settings")
        
        st.session_state.show_reasoning = st.checkbox(
            "Developer Mode",
            value=False,
            help="Show agent reasoning steps (for debugging)"
        )
        
        st.divider()
        
        kb = get_kb()
        st.markdown("### :material/library_books: Reference")
        st.caption(f"{len(kb.get_all_sow_types())} wealth source types supported")
        
        with st.expander("View Field Requirements"):
            selected_type = st.selectbox(
                "Select Type",
                options=kb.get_all_sow_types(),
                format_func=lambda x: kb.get_display_name(x),
                label_visibility="collapsed"
            )
            
            if selected_type:
                st.markdown(f"**{kb.get_display_name(selected_type)}**")
                fields = kb.get_required_fields(selected_type)
                for field_name in fields.keys():
                    st.markdown(f"• {field_name.replace('_', ' ').title()}")
        
        st.divider()
        
        if st.button(":material/refresh: New Extraction", use_container_width=True):
            st.session_state.extraction_result = None
            st.session_state.narrative_text = None
            st.session_state.uploaded_files = []
            st.session_state.active_file_index = 0
            st.rerun()


def render_reasoning_panel(result: AgentExtractionResult, reasoning_steps: list = None):
    """Render the agent's reasoning process."""
    steps = reasoning_steps or result.agent_reasoning_summary or []
    
    if not steps:
        return
    
    with st.expander(":material/psychology: View Agent Reasoning", expanded=False):
        for i, step in enumerate(steps, 1):
            st.markdown(f"**Step {i}:** {step}")


def main():
    """Main application entry point."""
    init_session_state()
    render_header()
    render_sidebar()
    
    processed_files = [f for f in st.session_state.uploaded_files if f.get("result") is not None]
    
    if processed_files:
        # Batch results with tabs
        tab_names = [f":material/description: {Path(f['name']).stem}" for f in processed_files]
        tabs = st.tabs(tab_names)
        
        for i, (tab, file_data) in enumerate(zip(tabs, processed_files)):
            with tab:
                result = file_data["result"]
                narrative = file_data["narrative"]
                document_bytes = file_data["bytes"]
                reasoning_steps = file_data.get("reasoning_steps", [])
                
                # Always show reasoning panel (collapsed by default)
                render_reasoning_panel(result, reasoning_steps)
                
                doc_col, results_col = st.columns([1, 1.5])
                
                with doc_col:
                    render_document_panel(narrative, document_bytes, key_prefix=f"doc_{i}")
                
                with results_col:
                    render_results_panel(result, key_prefix=f"result_{i}")
    
    elif st.session_state.extraction_result is not None:
        # Single file mode
        result = st.session_state.extraction_result
        narrative = st.session_state.narrative_text
        
        # Always show reasoning panel (collapsed by default)
        render_reasoning_panel(result)
        
        doc_col, results_col = st.columns([1, 1.5])
        
        with doc_col:
            render_document_panel(narrative, key_prefix="single")
        
        with results_col:
            render_results_panel(result, key_prefix="single_result")
    
    else:
        # Upload view
        render_upload_section()
        
        if st.session_state.uploaded_files:
            with st.expander(":material/preview: Document Previews", expanded=True):
                for file_data in st.session_state.uploaded_files[:3]:
                    st.markdown(f"**{file_data['name']}**")
                    preview_text = file_data["narrative"][:400] + "..."
                    st.caption(preview_text)
                    st.divider()


if __name__ == "__main__":
    main()
