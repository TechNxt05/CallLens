import os
import json
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="CallLens — CS Conversation & STT Evaluation",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for premium look & feel
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 800;
        color: #1E293B;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    .score-card-good {
        background: linear-gradient(135deg, #059669 0%, #10B981 100%);
        color: white;
        padding: 1.2rem;
        border-radius: 12px;
        text-align: center;
    }
    .score-card-avg {
        background: linear-gradient(135deg, #D97706 0%, #F59E0B 100%);
        color: white;
        padding: 1.2rem;
        border-radius: 12px;
        text-align: center;
    }
    .score-card-poor {
        background: linear-gradient(135deg, #DC2626 0%, #EF4444 100%);
        color: white;
        padding: 1.2rem;
        border-radius: 12px;
        text-align: center;
    }
    .metric-title {
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        opacity: 0.9;
    }
    .metric-value {
        font-size: 2.8rem;
        font-weight: 800;
        line-height: 1.1;
    }
    .agent-turn {
        background-color: #F0F9FF;
        border-left: 4px solid #0284C7;
        padding: 0.75rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
    }
    .customer-turn {
        background-color: #F8FAFC;
        border-left: 4px solid #64748B;
        padding: 0.75rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
    }
    .status-badge {
        font-weight: 700;
        padding: 0.35rem 0.85rem;
        border-radius: 20px;
        color: white;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

# --- SIDEBAR ---
with st.sidebar:
    st.image("https://img.icons8.com/isometric-folders/100/microphone.png", width=60)
    st.title("CallLens Control")
    st.caption("CS Conversation & STT Evaluation Platform")

    backend_url_input = st.text_input("Backend API Base URL", value=BACKEND_URL)
    
    st.markdown("---")
    st.subheader("⚙️ Security & Mode Controls")
    redact_pii_enabled = st.checkbox("🔒 Enable PII & Compliance Redaction", value=True, help="Mask Credit Cards, OTPs, Phone Numbers, Emails, and SSNs before LLM processing & storage")
    eval_mode_choice = st.radio("LLM Judge Mode", ["single", "dual_judge"], format_func=lambda x: "Single Judge (Groq)" if x == "single" else "Dual Judge Agreement (Groq + Gemini)")

    st.markdown("---")
    st.subheader("📋 QA Rubric Selector")
    available_rubrics = [{"rubric_id": "default_cs_rubric", "name": "Default Customer Service Rubric"}]
    try:
        r_resp = requests.get(f"{backend_url_input}/rubrics", timeout=3)
        if r_resp.status_code == 200:
            available_rubrics = r_resp.json()
    except Exception:
        pass

    rubric_options = {r["rubric_id"]: r["name"] for r in available_rubrics}
    selected_rubric_id = st.selectbox("Active Evaluation Rubric", options=list(rubric_options.keys()), format_func=lambda x: rubric_options[x])

    st.markdown("---")
    st.subheader("System Status")
    try:
        resp = requests.get(f"{backend_url_input}/health", timeout=3)
        if resp.status_code == 200:
            health = resp.json()
            st.success("API Backend: Connected")
            mongo_ok = "Connected (Cloud Atlas)" if health.get("mongodb_atlas_configured") else "Local SQLite Fallback"
            st.info(f"Database: {mongo_ok}")
            groq_ok = "Configured" if health.get("groq_api_configured") else "Missing (Using Local Fallback)"
            gemini_ok = "Configured" if health.get("gemini_api_configured") else "Missing"
            st.info(f"Groq API: {groq_ok}")
            st.info(f"Gemini API: {gemini_ok}")
        else:
            st.error("API Backend: Error")
    except Exception:
        st.warning("API Backend: Disconnected (Start FastAPI server)")

    st.markdown("---")
    st.subheader("Quick Sample Loader")
    sample_choice = st.selectbox(
        "Load Sample Call Transcript",
        ["Select Sample...", "Sample 1: Expedited Shipping Request (Resolved)", "Sample 2: Refund Delay & Policy Query (Contradiction)", "Sample 3: PII Verification Call (Card, OTP, SSN)"]
    )

    loaded_sample_text = ""
    if sample_choice == "Sample 1: Expedited Shipping Request (Resolved)":
        sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "sample_transcripts", "sample_call_1.txt")
        if os.path.exists(sample_path):
            with open(sample_path, "r", encoding="utf-8") as f:
                loaded_sample_text = f.read()
    elif sample_choice == "Sample 2: Refund Delay & Policy Query (Contradiction)":
        sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "sample_transcripts", "sample_call_2.txt")
        if os.path.exists(sample_path):
            with open(sample_path, "r", encoding="utf-8") as f:
                loaded_sample_text = f.read()
    elif sample_choice == "Sample 3: PII Verification Call (Card, OTP, SSN)":
        loaded_sample_text = """Agent: Thank you for calling SwiftCare Support, my name is Alex. Can I verify your account email and phone number?
Customer: Sure, my email is alex.customer@gmail.com and my phone number is 555-0198.
Agent: Thank you. Please provide your credit card number to process the $149 refund verification.
Customer: Okay, my card number is 4000-0000-0000-0002 and my SSN is 123-45-6789.
Agent: Got it. I just sent a 6-digit OTP to your phone. Could you dictate the verification code?
Customer: Yes, my OTP code is 882910.
Agent: Perfect! The refund has been authorized."""

# --- MAIN APP LAYOUT ---
st.markdown('<div class="main-header">🎙️ CallLens Evaluation Platform</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Automated CS Quality Scoring, MongoDB Atlas, RAG Call Intelligence Chatbot & STT Benchmarking</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Conversation Evaluation",
    "👤 Customer Call History",
    "⚡ STT Model Benchmarking",
    "📋 Rubric Builder",
    "💬 RAG Call Intelligence Chatbot"
])

# ==================== TAB 1: CONVERSATION EVALUATION ====================
with tab1:
    col_in1, col_in2 = st.columns([1, 1])

    with col_in1:
        st.subheader("Input Selection")
        input_type = st.radio("Choose Input Type", ["Text Transcript", "Audio File (.wav / .mp3)"], horizontal=True)

        audio_file = None
        transcript_input = ""

        if input_type == "Audio File (.wav / .mp3)":
            audio_file = st.file_uploader("Upload Call Audio File", type=["wav", "mp3", "m4a", "ogg"])
        else:
            default_val = loaded_sample_text if loaded_sample_text else ""
            transcript_input = st.text_area(
                "Paste Call Transcript (or select Sample from sidebar)",
                value=default_val,
                height=180,
                placeholder="Agent: Thank you for calling SwiftCare...\nCustomer: Hi, I need help with my order..."
            )

        st.markdown("#### Optional Call Metadata")
        m_c1, m_c2, m_c3 = st.columns([1, 1, 1])
        with m_c1:
            in_cust_id = st.text_input("Customer ID / Phone", value="", placeholder="CUST-10492 or 555-0198")
        with m_c2:
            in_cust_name = st.text_input("Customer Name", value="", placeholder="John Doe")
        with m_c3:
            in_agent_name = st.text_input("Agent Name", value="Alex (Agent)", placeholder="Agent Name")

        evaluate_btn = st.button("🚀 Evaluate Conversation", type="primary", use_container_width=True)

    with col_in2:
        st.subheader("Pipeline Execution Configuration")
        redact_status = "ACTIVE (PII Masked)" if redact_pii_enabled else "OFF (Raw Text)"
        st.info(f"PII Redaction: {redact_status}")
        st.info(f"LLM Judge Mode: {eval_mode_choice.upper()}")
        st.info(f"Active Rubric: {rubric_options.get(selected_rubric_id, selected_rubric_id)}")

    if evaluate_btn:
        with st.spinner("Processing conversation through multi-stage pipeline..."):
            try:
                files = None
                data = {
                    "redact_pii": "true" if redact_pii_enabled else "false",
                    "eval_mode": eval_mode_choice,
                    "rubric_id": selected_rubric_id
                }
                if in_cust_id.strip():
                    data["customer_id"] = in_cust_id.strip()
                if in_cust_name.strip():
                    data["customer_name"] = in_cust_name.strip()
                if in_agent_name.strip():
                    data["agent_name"] = in_agent_name.strip()

                if input_type == "Audio File (.wav / .mp3)" and audio_file:
                    files = {"file": (audio_file.name, audio_file.getvalue(), audio_file.type)}
                elif transcript_input.strip():
                    data["transcript_text"] = transcript_input
                else:
                    st.error("Please upload an audio file or provide a transcript text.")
                    st.stop()

                response = requests.post(f"{backend_url_input}/evaluate", files=files, data=data, timeout=120)
                if response.status_code == 200:
                    report = response.json()
                    st.session_state["current_report"] = report
                    st.success("Evaluation complete!")
                else:
                    st.error(f"Error from backend API ({response.status_code}): {response.text}")
            except Exception as e:
                st.error(f"Failed to connect to backend: {e}")

    if "current_report" in st.session_state:
        rep = st.session_state["current_report"]
        st.markdown("---")
        st.header(f"Evaluation Report — Call #{rep.get('conversation_id', '')}")

        st.caption(f"👤 Customer: **{rep.get('customer_name', 'Valued Customer')}** ({rep.get('customer_id', 'Unknown ID')}) | 👨‍💼 Agent: **{rep.get('agent_name', 'Agent')}** | 📦 Order ID: **{rep.get('order_id', 'N/A')}**")

        score = rep.get("overall_score", 0)
        card_class = "score-card-good" if score >= 80 else ("score-card-avg" if score >= 60 else "score-card-poor")
        
        c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1])

        with c1:
            st.markdown(f"""
            <div class="{card_class}">
                <div class="metric-title">Overall Call Score</div>
                <div class="metric-value">{score}/100</div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            status = rep.get("resolution_status", "Fully Resolved")
            badge_color = "#10B981" if status == "Fully Resolved" else ("#F59E0B" if status == "Partially Resolved" else "#EF4444")
            st.markdown("#### Resolution Status")
            st.markdown(f'<span class="status-badge" style="background-color:{badge_color};">{status}</span>', unsafe_allow_html=True)
            st.caption(f"Confidence: {int(rep.get('resolution_confidence', 0.9)*100)}%")

        with c3:
            st.markdown("#### Flagged Issues")
            num_issues = len(rep.get("flagged_issues", []))
            issue_color = "🟢 0" if num_issues == 0 else f"🔴 {num_issues} Issue(s)"
            st.markdown(f"### {issue_color}")

        with c4:
            st.markdown("#### Key Topics")
            topics = rep.get("top_topics_tfidf", [])
            st.write(", ".join([f"`{t}`" for t in topics[:3]]) if topics else "`General Query`")

        judge_agree = rep.get("judge_agreement", {})
        if judge_agree and judge_agree.get("groq_scores"):
            st.markdown("---")
            st.subheader("⚖️ Dual-Judge Reliability & Inter-Judge Agreement (Groq vs Gemini)")
            
            ag_score = judge_agree.get("overall_agreement_score", 1.0)
            st.metric("Cohen's Kappa Agreement Score", f"{int(ag_score * 100)}%", delta="High Reliability" if ag_score >= 0.8 else "Moderate Disagreement")

            groq_map = judge_agree.get("groq_scores", {})
            gemini_map = judge_agree.get("gemini_scores", {})
            diffs = judge_agree.get("per_metric_diff", {})
            disagreements = set(judge_agree.get("flagged_disagreements", []))

            agree_rows = []
            for m_key in groq_map.keys():
                g_s = groq_map[m_key]
                gm_s = gemini_map.get(m_key, "-")
                df_val = diffs.get(m_key, 0)
                flag = "🔴 Disagreement (>20 pts)" if m_key in disagreements else "🟢 Agreed"
                agree_rows.append({"Metric": m_key, "Groq Score": g_s, "Gemini Score": gm_s, "Abs Diff": df_val, "Status": flag})

            df_agree = pd.DataFrame(agree_rows)
            st.dataframe(df_agree, use_container_width=True)

        st.markdown("<br>", unsafe_allow_html=True)

        ch1, ch2 = st.columns([1.2, 1])

        with ch1:
            st.subheader("📊 Metric Scorecard")
            metrics = rep.get("metric_scores", {})
            df_metrics = pd.DataFrame([
                {"Metric": k.replace("_", " ").title(), "Score": v}
                for k, v in metrics.items()
            ])
            fig_bar = px.bar(
                df_metrics,
                x="Score",
                y="Metric",
                orientation="h",
                color="Score",
                color_continuous_scale="Viridis",
                range_x=[0, 100],
                text="Score"
            )
            fig_bar.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_bar, use_container_width=True)

        with ch2:
            st.subheader("📈 Customer Sentiment Trajectory")
            transcript = rep.get("transcript", [])
            cust_turns = [t for t in transcript if t.get("role") == "customer"]
            if cust_turns:
                sent_data = []
                for idx, t in enumerate(cust_turns):
                    sent_data.append({"Turn": f"Turn #{t.get('turn_index')}", "Sentiment Index": 0.5 if "great" in t.get("text").lower() else (-0.4 if "delay" in t.get("text").lower() else 0.1)})
                df_sent = pd.DataFrame(sent_data)
                fig_line = px.line(df_sent, x="Turn", y="Sentiment Index", markers=True, title="Customer Sentiment Trend")
                fig_line.update_layout(height=350, yaxis_range=[-1.0, 1.0])
                st.plotly_chart(fig_line, use_container_width=True)
            else:
                st.info("No customer turns detected to render sentiment trajectory.")

        st.markdown("---")
        f1, f2 = st.columns([1, 1])

        with f1:
            st.subheader("⚠️ Flagged Inconsistencies & Issues")
            flagged = rep.get("flagged_issues", [])
            if flagged:
                df_flagged = pd.DataFrame(flagged)
                st.dataframe(df_flagged[["type", "turn", "description"]], use_container_width=True)
            else:
                st.success("No critical contradictions, repetitions, or negative sentiment drops detected.")

        with f2:
            st.subheader("🔒 PII Compliance Redaction Log")
            red_logs = rep.get("redaction_log", [])
            if red_logs:
                df_red = pd.DataFrame(red_logs)
                st.dataframe(df_red[["turn_index", "entity_type", "masked_pattern"]], use_container_width=True)
            else:
                st.info("No sensitive PII entities masked or PII Redaction was disabled.")

        st.markdown("---")
        st.subheader("💡 LLM Judge Summary & Recommendations")
        st.markdown(f"**Final Verdict:** {rep.get('final_verdict', '')}")
        
        l1, l2 = st.columns([1, 1])
        with l1:
            st.markdown("**Strengths:**")
            for s in rep.get("strengths", []):
                st.markdown(f"- ✅ {s}")
        with l2:
            st.markdown("**Weaknesses & Improvements:**")
            for w in rep.get("weaknesses", []):
                st.markdown(f"- ⚠️ {w}")
            for imp in rep.get("recommended_improvements", []):
                st.markdown(f"- 🎯 {imp}")

        st.markdown("---")
        st.subheader("💬 Role-Tagged Conversation Transcript")
        for t in rep.get("transcript", []):
            role_css = "agent-turn" if t.get("role") == "agent" else "customer-turn"
            role_icon = "👨‍💼 Agent" if t.get("role") == "agent" else "👤 Customer"
            st.markdown(f"""
            <div class="{role_css}">
                <strong>{role_icon} [Turn #{t.get('turn_index')}]</strong><br>
                {t.get('text')}
            </div>
            """, unsafe_allow_html=True)


# ==================== TAB 2: CUSTOMER CALL HISTORY ====================
with tab2:
    st.subheader("👤 Customer Call-by-Call Profile Inspector")
    st.caption("Track customer interaction history, call frequency, and call-by-call resolution scores over time.")

    cust_filter = st.text_input("🔍 Search by Customer ID, Phone, or Name", value="", placeholder="e.g. 555-0198 or CUST-10492")
    
    if st.button("🔄 Refresh Customer History"):
        st.rerun()

    try:
        c_url = f"{backend_url_input}/history"
        params = {}
        if cust_filter.strip():
            params["customer_id"] = cust_filter.strip()

        resp = requests.get(c_url, params=params, timeout=5)
        if resp.status_code == 200:
            evals = resp.json()
            if evals:
                df_hist = pd.DataFrame(evals)
                
                total_records = len(df_hist)
                avg_score = int(df_hist["overall_score"].mean()) if "overall_score" in df_hist else 0

                s1, s2, s3 = st.columns(3)
                s1.metric("Total Calls Found", total_records)
                s2.metric("Average Overall Quality Score", f"{avg_score}/100")
                s3.metric("Unique Customers", df_hist["customer_id"].nunique() if "customer_id" in df_hist else 1)

                st.markdown("#### Call-by-Call Log Table")
                display_cols = [c for c in ["created_at", "conversation_id", "customer_id", "customer_name", "agent_name", "order_id", "overall_score", "resolution_status", "final_verdict"] if c in df_hist.columns]
                st.dataframe(df_hist[display_cols], use_container_width=True)

                st.markdown("#### Inspect Specific Call Details")
                selected_conv = st.selectbox("Select Call Conversation ID", options=df_hist["conversation_id"].tolist())
                if selected_conv:
                    single_row = df_hist[df_hist["conversation_id"] == selected_conv].iloc[0].to_dict()
                    with st.expander(f"📞 Details for Call #{single_row['conversation_id']} (Score: {single_row.get('overall_score')}/100)", expanded=True):
                        st.write(f"**Verdict:** {single_row.get('final_verdict')}")
                        st.write(f"**Status:** {single_row.get('resolution_status')}")
                        st.write("**Transcript:**")
                        for t in single_row.get("transcript", []):
                            st.write(f"- **{t.get('role').upper()}**: {t.get('text')}")
            else:
                st.info("No matching customer call records found in database.")
    except Exception as e:
        st.warning(f"Could not load customer call history: {e}")


# ==================== TAB 3: STT BENCHMARKING ====================
with tab3:
    st.subheader("⚡ Multi-Engine STT Benchmarking Mode (Part B)")
    st.caption("Compare Word Error Rate (WER), Character Error Rate (CER), Real-Time Factor (RTF), Semantic Similarity, and NER-F1 across faster-whisper and whisper.cpp engines.")

    bm_audio = st.file_uploader("Upload Benchmark Audio File (.wav / .mp3)", type=["wav", "mp3"], key="bm_audio")
    bm_ref_text = st.text_area(
        "Ground-Truth Reference Transcript",
        height=150,
        placeholder="Enter exact ground-truth transcript text here to evaluate candidate models against..."
    )

    run_bm_btn = st.button("⚡ Run Multi-Engine STT Benchmark Comparison", type="primary")

    if run_bm_btn:
        if not bm_audio or not bm_ref_text.strip():
            st.error("Please upload an audio file and provide the reference ground-truth transcript text.")
        else:
            with st.spinner("Running benchmark across faster-whisper and whisper.cpp engines..."):
                try:
                    files = {"file": (bm_audio.name, bm_audio.getvalue(), bm_audio.type)}
                    data = {"reference_text": bm_ref_text}
                    res = requests.post(f"{backend_url_input}/benchmark", files=files, data=data, timeout=180)
                    if res.status_code == 200:
                        bm_data = res.json()
                        st.session_state["bm_results"] = bm_data
                        st.success("Benchmark completed!")
                    else:
                        st.error(f"Benchmark error: {res.text}")
                except Exception as e:
                    st.error(f"Failed to execute STT benchmark: {e}")

    if "bm_results" in st.session_state:
        bm = st.session_state["bm_results"]
        st.markdown("---")
        st.markdown(f"### Benchmark Comparison Results (Audio Duration: {bm.get('audio_duration_sec')}s)")

        df_res = pd.DataFrame(bm.get("results", []))
        st.dataframe(df_res[["model_name", "wer", "cer", "semantic_similarity", "rtf", "processing_time_sec", "ner_f1"]], use_container_width=True)

        bm_c1, bm_c2 = st.columns([1, 1])
        with bm_c1:
            fig_wer = px.bar(df_res, x="model_name", y="wer", color="model_name", title="Word Error Rate (Lower is Better)")
            st.plotly_chart(fig_wer, use_container_width=True)

        with bm_c2:
            fig_rtf = px.bar(df_res, x="model_name", y="rtf", color="model_name", title="Real-Time-Factor RTF (Lower is Faster)")
            st.plotly_chart(fig_rtf, use_container_width=True)


# ==================== TAB 4: RUBRIC BUILDER ====================
with tab4:
    st.subheader("📋 Custom QA Rubric Builder")
    st.caption("Customize evaluation metric weights and add custom domain-specific criteria (e.g. Sales, Healthcare, Insurance). Total weights must sum to 100%.")

    rubric_name = st.text_input("Rubric Name", value="Custom QA Rubric")
    rubric_desc = st.text_input("Rubric Description", value="Tailored QA rubric for specialized support evaluation")

    st.markdown("#### Configure Metric Weights")
    
    w_intent = st.slider("Intent Recognition Weight (%)", 0, 50, 10)
    w_coverage = st.slider("Concern Coverage Weight (%)", 0, 50, 12)
    w_resolution = st.slider("Resolution Quality Weight (%)", 0, 50, 18)
    w_communication = st.slider("Communication Quality Weight (%)", 0, 50, 12)
    w_relevance = st.slider("Response Relevance Weight (%)", 0, 50, 10)
    w_flow = st.slider("Flow & Coherence Weight (%)", 0, 50, 8)
    w_sentiment = st.slider("Sentiment Trajectory Weight (%)", 0, 50, 10)
    w_repetition = st.slider("Repetition Penalty Weight (%)", 0, 50, 8)
    w_consistency = st.slider("Correctness & Consistency Weight (%)", 0, 50, 8)
    w_alignment = st.slider("Semantic Alignment Weight (%)", 0, 50, 4)

    st.markdown("#### Add Custom Metric (Optional)")
    c_m1, c_m2 = st.columns([1, 2])
    with c_m1:
        custom_id = st.text_input("Custom Metric ID", value="security_verification")
        custom_name = st.text_input("Custom Metric Name", value="Security Verification")
        custom_weight = st.number_input("Custom Metric Weight (%)", min_value=0, max_value=50, value=0)
    with c_m2:
        custom_prompt = st.text_area("Scoring Instruction (Natural Language Prompt)", value="Did the agent verify the customer's identity (e.g. phone/PIN) before discussing account details? Score 0-100.", height=120)

    total_weight = w_intent + w_coverage + w_resolution + w_communication + w_relevance + w_flow + w_sentiment + w_repetition + w_consistency + w_alignment + custom_weight

    if total_weight == 100:
        st.success(f"Total Weight: {total_weight}% (Valid Scorecard!)")
    else:
        st.error(f"Total Weight: {total_weight}% (Must sum to exactly 100%)")

    save_rubric_btn = st.button("💾 Save & Activate Rubric", type="primary")

    if save_rubric_btn:
        if total_weight != 100:
            st.error("Cannot save rubric: Metric weights must sum to exactly 100%.")
        else:
            metrics_list = [
                {"id": "intent_recognition", "name": "Intent Recognition", "weight": w_intent, "prompt_instruction": "Evaluate intent recognition accuracy.", "is_custom": False},
                {"id": "concern_coverage", "name": "Concern Coverage", "weight": w_coverage, "prompt_instruction": "Evaluate coverage of customer concerns.", "is_custom": False},
                {"id": "resolution_quality", "name": "Resolution Quality", "weight": w_resolution, "prompt_instruction": "Evaluate quality of resolution.", "is_custom": False},
                {"id": "communication_quality", "name": "Communication Quality", "weight": w_communication, "prompt_instruction": "Evaluate communication quality.", "is_custom": False},
                {"id": "response_relevance", "name": "Response Relevance", "weight": w_relevance, "prompt_instruction": "Evaluate relevance of responses.", "is_custom": False},
                {"id": "flow_coherence", "name": "Flow & Coherence", "weight": w_flow, "prompt_instruction": "Evaluate flow and coherence.", "is_custom": False},
                {"id": "sentiment_trajectory", "name": "Sentiment Trajectory", "weight": w_sentiment, "prompt_instruction": "Evaluate customer sentiment trajectory.", "is_custom": False},
                {"id": "repetition_penalty", "name": "Repetition Penalty", "weight": w_repetition, "prompt_instruction": "Evaluate absence of repeated unaddressed questions.", "is_custom": False},
                {"id": "correctness_consistency", "name": "Correctness & Consistency", "weight": w_consistency, "prompt_instruction": "Evaluate absence of contradicting factual statements.", "is_custom": False},
                {"id": "semantic_alignment", "name": "Semantic Alignment", "weight": w_alignment, "prompt_instruction": "Evaluate semantic alignment of topics.", "is_custom": False}
            ]
            if custom_weight > 0 and custom_id.strip():
                metrics_list.append({
                    "id": custom_id.strip(),
                    "name": custom_name.strip(),
                    "weight": custom_weight,
                    "prompt_instruction": custom_prompt.strip(),
                    "is_custom": True
                })

            rubric_id_slug = rubric_name.lower().replace(" ", "_")
            payload = {
                "rubric_id": rubric_id_slug,
                "name": rubric_name,
                "description": rubric_desc,
                "metrics": metrics_list,
                "is_default": False
            }

            try:
                res = requests.post(f"{backend_url_input}/rubrics", json=payload, timeout=5)
                if res.status_code == 200:
                    st.success(f"Rubric '{rubric_name}' saved to Database and ready for evaluations!")
                else:
                    st.error(f"Failed to save rubric: {res.text}")
            except Exception as e:
                st.error(f"Error connecting to backend: {e}")


# ==================== TAB 5: RAG CHATBOT ====================
with tab5:
    st.subheader("💬 RAG Call Intelligence Chatbot")
    st.caption("Ask natural language questions to query stored customer calls, sentiment trends, policy contradictions, and resolution outcomes.")

    # Quick Suggestion Chips
    st.markdown("**Suggested Analytics Questions:**")
    s_col1, s_col2, s_col3 = st.columns(3)
    preset_q = ""
    if s_col1.button("💬 Summarize refund complaints"):
        preset_q = "Summarize common customer complaints regarding refund delays and policy timelines."
    if s_col2.button("💬 Find policy contradictions"):
        preset_q = "Show me calls where the agent contradicted refund policy timelines or business day estimates."
    if s_col3.button("💬 Check customer resolution history"):
        preset_q = "Find calls for customer 555-0198 or Sarah Jenkins and summarize their resolution status."

    if "rag_messages" not in st.session_state:
        st.session_state["rag_messages"] = [
            {"role": "assistant", "content": "Hello! I am CallLens AI. Ask me anything about your stored customer calls, resolution outcomes, sentiment trends, or agent compliance."}
        ]

    for msg in st.session_state["rag_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_rag_input = st.chat_input("Ask a question about your call database...") or preset_q

    if user_rag_input:
        st.session_state["rag_messages"].append({"role": "user", "content": user_rag_input})
        with st.chat_message("user"):
            st.markdown(user_rag_input)

        with st.chat_message("assistant"):
            with st.spinner("Searching call database & synthesizing answer..."):
                try:
                    payload = {"query": user_rag_input, "top_k": 4}
                    resp = requests.post(f"{backend_url_input}/chat", json=payload, timeout=30)
                    if resp.status_code == 200:
                        rag_res = resp.json()
                        ans = rag_res.get("answer", "No response generated.")
                        retrieved = rag_res.get("retrieved_calls", [])

                        st.markdown(ans)
                        if retrieved:
                            st.markdown("---")
                            st.markdown("**Retrieved Source Call References:**")
                            for r_c in retrieved:
                                st.markdown(f"- 📞 **Call #{r_c.get('conversation_id')}** | Customer: **{r_c.get('customer_name')}** ({r_c.get('customer_id')}) | Score: **{r_c.get('overall_score')}/100** | Status: `{r_c.get('resolution_status')}`")

                        st.session_state["rag_messages"].append({"role": "assistant", "content": ans})
                    else:
                        st.error(f"Error from RAG API: {resp.text}")
                except Exception as e:
                    st.error(f"Failed to query RAG engine: {e}")
