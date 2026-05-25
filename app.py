"""
app.py — Streamlit UI for the AI App Blueprint Generator
Run with: streamlit run app.py
"""

import streamlit as st
import json
import time
from pipeline import run_pipeline

# ── Page config ──────────────────────────────
st.set_page_config(
    page_title="AI App Generator",
    page_icon="🤖",
    layout="wide",
)

# ── Custom CSS ───────────────────────────────
st.markdown("""
<style>
    .stage-badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
        margin-right: 6px;
    }
    .badge-blue  { background: #DBEAFE; color: #1D4ED8; }
    .badge-green { background: #D1FAE5; color: #065F46; }
    .badge-red   { background: #FEE2E2; color: #991B1B; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Setup")
    api_key = st.text_input("Gemini API Key", type="password", placeholder="Paste your key here")

    st.markdown("---")
    st.markdown("## 🔄 Pipeline Stages")
    st.markdown("""
1. 🔍 **Intent Extraction**  
   Understand what the user wants  

2. 🏗️ **System Design**  
   Plan pages, APIs, DB, roles  

3. 📋 **Schema Generation**  
   Full JSON config output  

4. ✅ **Validation & Repair**  
   Detect & auto-fix issues  
""")

    st.markdown("---")
    st.markdown("## 💡 Example Prompts")
    examples = [
        "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins see analytics.",
        "Create an e-commerce store with product listings, shopping cart, checkout with Stripe, and admin panel.",
        "Build a project management tool like Trello with boards, cards, teams, and due dates.",
        "Make a job board where companies post jobs and candidates apply. Admins moderate listings.",
    ]
    for ex in examples:
        if st.button(ex[:60] + "...", key=ex, use_container_width=True):
            st.session_state["prompt"] = ex

# ── Main Area ────────────────────────────────
st.markdown("# 🤖 AI App Blueprint Generator")
st.markdown("Type what you want to build → get a complete, structured app config in seconds.")
st.markdown("---")

# Prompt input
prompt_val = st.session_state.get("prompt", "")
user_prompt = st.text_area(
    "📝 Describe your app",
    value=prompt_val,
    placeholder='e.g. "Build a CRM with login, contacts, dashboard, role-based access..."',
    height=120,
)

col1, col2, col3 = st.columns([1, 1, 4])
with col1:
    run_btn = st.button("🚀 Generate", type="primary", use_container_width=True)
with col2:
    clear_btn = st.button("🗑️ Clear", use_container_width=True)

if clear_btn:
    st.session_state["prompt"] = ""
    st.rerun()

# ── Run Pipeline ─────────────────────────────
if run_btn:
    if not api_key:
        st.error("⚠️ Please enter your Gemini API key in the sidebar.")
        st.stop()
    if not user_prompt.strip():
        st.error("⚠️ Please describe the app you want to build.")
        st.stop()

    st.markdown("---")

    # Show live progress
    progress_bar = st.progress(0)
    status_text = st.empty()

    stage_labels = [
        (0.25, "🔍 Stage 1: Extracting intent..."),
        (0.50, "🏗️ Stage 2: Designing system..."),
        (0.75, "📋 Stage 3: Generating schema..."),
        (0.95, "✅ Stage 4: Validating & repairing..."),
    ]

    # We'll run the pipeline and fake-update progress by time
    # (since pipeline is synchronous, we show progress after)
    status_text.markdown("⏳ Starting pipeline...")
    
    with st.spinner("Running 4-stage pipeline... (~30–60 seconds)"):
        start = time.time()
        results = run_pipeline(api_key, user_prompt)
        elapsed = time.time() - start

    progress_bar.progress(1.0)

    if results["metadata"]["success"]:
        status_text.markdown(f"✅ **Completed in {results['metadata']['total_latency_seconds']}s**")
        st.success(f"Pipeline ran successfully in {results['metadata']['total_latency_seconds']} seconds!")

        # ── Metrics row ─────────────────────────
        st.markdown("### 📊 Pipeline Metrics")
        m = results["metadata"]["latency_seconds"]
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Stage 1", f"{m.get('stage_1', '?')}s")
        c2.metric("Stage 2", f"{m.get('stage_2', '?')}s")
        c3.metric("Stage 3", f"{m.get('stage_3', '?')}s")
        c4.metric("Stage 4", f"{m.get('stage_4', '?')}s")
        c5.metric("Total", f"{results['metadata']['total_latency_seconds']}s")

        # ── Validation summary ──────────────────
        issues = results["validation"]["issues_found"]
        repaired = results["validation"]["was_repaired"]
        if issues:
            if repaired:
                st.warning(f"⚠️ {len(issues)} issue(s) found and **auto-repaired** ✅")
            else:
                st.error(f"❌ {len(issues)} issue(s) found but could not be repaired automatically.")
            with st.expander("View validation issues"):
                for i, issue in enumerate(issues, 1):
                    st.markdown(f"**{i}.** {issue}")
        else:
            st.success("✅ Validation passed — no issues found!")

        # ── Stage tabs ──────────────────────────
        st.markdown("### 🔍 Pipeline Output (Stage by Stage)")
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "🔍 Intent", "🏗️ Design", "📋 Schema", "✅ Validated", "📦 Full Output"
        ])

        with tab1:
            st.markdown("**What the system understood about your app:**")
            st.json(results["stages"].get("stage_1_intent", {}))

        with tab2:
            st.markdown("**High-level system architecture (pages, APIs, DB tables, roles):**")
            st.json(results["stages"].get("stage_2_design", {}))

        with tab3:
            st.markdown("**Detailed JSON schema (UI, API, DB, business logic):**")
            st.json(results["stages"].get("stage_3_schema", {}))

        with tab4:
            st.markdown("**Final schema after validation and repair:**")
            st.json(results["stages"].get("stage_4_validated", {}))

        with tab5:
            st.markdown("**Complete raw output from all stages:**")
            st.json(results)

        # ── Download button ──────────────────────
        st.markdown("---")
        st.download_button(
            label="⬇️ Download Full JSON Output",
            data=json.dumps(results, indent=2),
            file_name="app_blueprint.json",
            mime="application/json",
        )

    else:
        status_text.markdown("❌ **Pipeline failed**")
        st.error(f"Something went wrong: {results['metadata'].get('error', 'Unknown error')}")
        with st.expander("Debug info"):
            st.json(results)

# ── Evaluation Tab ───────────────────────────
st.markdown("---")
with st.expander("📊 Evaluation Framework (Run Multiple Prompts)"):
    st.markdown("""
    ### How to evaluate the system

    Run these 10 prompts and track results:
    
    **Standard Prompts:**
    1. Build a CRM with login, contacts, dashboard, role-based access, and payments.
    2. Create an e-commerce store with products, cart, checkout, and admin panel.
    3. Build a job board with company listings and candidate applications.
    4. Make a SaaS dashboard with subscription plans, user management, and analytics.
    5. Create a booking system for a gym with schedules, memberships, and payments.

    **Edge Cases (Vague / Conflicting / Incomplete):**
    6. Build an app. (extremely vague)
    7. Make a social media platform where users are also admins. (conflicting roles)
    8. Build something for my business. (no context)
    9. Create a login page. (incomplete — one feature only)
    10. Build an app with 50 different features including AI, blockchain, and AR. (overspecified)

    **Track for each:**
    - ✅ Did it succeed?
    - ⚠️ Were there validation issues?
    - 🔧 Were they repaired?
    - ⏱️ How long did it take?
    """)
