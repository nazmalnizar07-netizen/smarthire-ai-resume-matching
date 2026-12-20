import streamlit as st
import plotly.graph_objects as go
from pathlib import Path

from smarthire.parsers import extract_resume_text, clean_text
from smarthire.analysis import analyze_match, recommend_roles
from smarthire.report import build_report

st.set_page_config(page_title="SmartHire AI", page_icon="🎯", layout="wide")

st.markdown("""
<style>
:root { --ink:#172033; --muted:#64748b; }
.block-container { padding-top: 2rem; max-width: 1240px; }
.hero { padding: 2rem 2.2rem; border-radius: 22px; color: white;
        background: linear-gradient(120deg,#172554,#4338ca 58%,#7c3aed); margin-bottom:1.5rem; }
.hero h1 { color:white; font-size:2.5rem; margin-bottom:.25rem; }
.hero p { color:#e0e7ff; font-size:1.05rem; margin:0; }
.metric-card { background:#f8fafc; border:1px solid #e2e8f0; padding:1rem;
               border-radius:14px; min-height:105px; }
.metric-label { color:#64748b; font-size:.85rem; }
.metric-value { color:#172033; font-size:1.8rem; font-weight:750; }
.section-note { color:#64748b; font-size:.92rem; }
div[data-testid="stMetric"] { background:#f8fafc; padding:14px; border-radius:12px; }
</style>
<div class="hero">
  <h1>🎯 SmartHire AI</h1>
  <p>Beyond keywords. Towards better careers. Understand your fit, close skill gaps, and discover your next opportunity.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("SmartHire AI")
    st.caption("Resume intelligence workspace")
    page = st.radio("Navigate", ["Match analyzer", "Career recommendations", "About"])
    st.divider()
    st.caption("Privacy first: files are processed in this session and are not saved by this app.")

if page == "About":
    st.title("About SmartHire AI")
    st.write("SmartHire AI is an open-source resume and job-description analysis demo. It combines transparent skill matching with semantic similarity to help people understand alignment and improve their applications.")
    st.info("Scores are estimates for guidance, not hiring decisions or predictions of interview success. Always review results with human judgment.")
    st.subheader("What it does")
    st.markdown("- Extracts text from PDF, DOCX and TXT resumes.\n- Compares resume content with a job description.\n- Highlights matched and missing skills.\n- Produces explainable score components and improvement suggestions.\n- Recommends example job families from a candidate profile.")
    st.subheader("Technology")
    st.write("Python · Streamlit · spaCy · Sentence Transformers · scikit-learn · Plotly")

elif page == "Career recommendations":
    st.title("Career recommendations")
    st.write("Paste a resume or profile summary to discover role families that may fit your skills.")
    profile = st.text_area("Candidate profile", height=220, placeholder="Example: Python, SQL, data analysis, NLP, stakeholder communication, project coordination...")
    if st.button("Find suitable roles", type="primary", disabled=not profile.strip()):
        with st.spinner("Analyzing your profile..."):
            roles = recommend_roles(profile)
        if not roles:
            st.warning("Add more skills or experience details and try again.")
        for role in roles:
            st.markdown(f"### {role['title']}  ·  {role['score']}%")
            st.write(role["reason"])
            st.progress(role["score"] / 100)

elif page == "Match analyzer":
    st.title("Resume-job match analyzer")
    st.markdown('<p class="section-note">Upload a resume and paste the target vacancy. Your analysis runs locally in this app session.</p>', unsafe_allow_html=True)
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("1. Candidate resume")
        uploaded = st.file_uploader("Upload PDF, DOCX or TXT", type=["pdf", "docx", "txt"])
        resume_text = ""
        if uploaded:
            try:
                resume_text = extract_resume_text(uploaded)
                st.success(f"Resume loaded · {len(resume_text.split())} words extracted")
                with st.expander("Preview extracted text"):
                    st.text(resume_text[:6000])
            except Exception as exc:
                st.error(f"Could not read this file: {exc}")
        manual_text = st.text_area("Or paste resume text", height=180, placeholder="Paste your resume text here...")
        if manual_text.strip():
            resume_text = manual_text
    with right:
        st.subheader("2. Target job description")
        job_text = st.text_area("Paste job description", height=330, placeholder="Paste the responsibilities, requirements and qualifications...")
    run = st.button("Analyze compatibility", type="primary", use_container_width=True,
                    disabled=not (resume_text.strip() and job_text.strip()))

    if run:
        with st.spinner("Comparing skills and meaning... first model run may take a little longer."):
            result = analyze_match(resume_text, job_text)
        st.session_state["last_result"] = result
        st.session_state["last_resume"] = resume_text
        st.session_state["last_job"] = job_text

    result = st.session_state.get("last_result")
    if result:
        st.divider()
        st.subheader("3. Your match report")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Overall match", f"{result['overall_score']}%")
        c2.metric("Skill coverage", f"{result['skill_score']}%")
        c3.metric("Semantic similarity", f"{result['semantic_score']}%")
        c4.metric("Experience signal", f"{result['experience_score']}%")
        chart_col, summary_col = st.columns([1, 1])
        with chart_col:
            fig = go.Figure(go.Indicator(
                mode="gauge+number", value=result["overall_score"],
                number={"suffix":"%"},
                title={"text":"Resume-job compatibility"},
                gauge={"axis":{"range":[0,100]}, "bar":{"color":"#4f46e5"},
                       "steps":[{"range":[0,40],"color":"#fee2e2"},
                                {"range":[40,70],"color":"#fef3c7"},
                                {"range":[70,100],"color":"#dcfce7"}]}
            ))
            fig.update_layout(height=280, margin=dict(l=25,r=25,t=55,b=15))
            st.plotly_chart(fig, use_container_width=True)
        with summary_col:
            st.markdown("#### Score interpretation")
            st.write(result["interpretation"])
            st.caption("The score is a heuristic estimate, not an actual ATS score or a probability of being hired.")
            st.markdown("#### Experience evidence")
            st.write(result["experience_note"])

        matched_col, missing_col = st.columns(2)
        with matched_col:
            st.markdown("#### Matched skills")
            if result["matched_skills"]:
                for skill in result["matched_skills"]:
                    st.markdown(f"- ✅ {skill}")
            else:
                st.write("No clear matches detected.")
        with missing_col:
            st.markdown("#### Potential skill gaps")
            if result["missing_skills"]:
                for skill in result["missing_skills"]:
                    st.markdown(f"- ⚠️ {skill}")
            else:
                st.write("No missing skills detected from the current skill dictionary.")

        st.markdown("#### Actionable recommendations")
        for item in result["recommendations"]:
            st.markdown(f"- {item}")

        report_bytes = build_report(result)
        st.download_button("Download analysis report (TXT)", report_bytes,
                           file_name="smarthire_match_report.txt", mime="text/plain")
