import streamlit as st
import os
import re
import json
import pandas as pd
import plotly.express as px
from datetime import datetime
from groq import Groq
from dotenv import load_dotenv
from sample_incidents import SRE_RUNBOOK, SAMPLE_LOGS

load_dotenv(override=True)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def filter_anomalies(raw_logs: str) -> dict:
    """Deterministic log parser: strips noisy INFO lines and extracts WARN/ERROR/CRITICAL spikes"""
    lines = [line.strip() for line in raw_logs.splitlines() if line.strip()]
    counts = {"INFO": 0, "WARN": 0, "ERROR": 0, "CRITICAL": 0}
    anomalies = []

    for line in lines:
        if "CRITICAL" in line:
            counts["CRITICAL"] += 1
            anomalies.append(line)
        elif "ERROR" in line or "FATAL" in line:
            counts["ERROR"] += 1
            anomalies.append(line)
        elif "WARN" in line:
            counts["WARN"] += 1
            anomalies.append(line)
        else:
            counts["INFO"] += 1

    # Fallback if user uploads plain traceback without standard severity tags
    if not anomalies:
        anomalies = lines[-30:]

    return {
        "total_lines": len(lines),
        "counts": counts,
        "filtered_logs": "\n".join(anomalies)
    }

def run_rca_agent(filtered_logs: str, runbook_text: str) -> dict:
    """Autonomous Root-Cause Analysis Agent: diagnoses logs against SRE Runbook and drafts fix"""
    system_prompt = """You are an Autonomous Site Reliability Engineering (SRE) & Incident Response Agent.
Analyze the filtered production error logs and cross-reference them against the provided SRE Runbook.

INSTRUCTIONS:
1. Identify the exact Incident ID from the runbook (or classify as "NEW-INCIDENT" if unlisted).
2. Explain the root cause in clear, plain English so both engineers and managers understand immediately.
3. Identify the exact failing service, file/line (if present), and severity (P1 Critical / P2 High / P3 Medium).
4. Draft concrete step-by-step terminal commands or code patches to fix the issue safely.

Return ONLY a valid JSON object with these exact keys:
{
  "incident_id": "INC-101",
  "severity": "P1 - Critical",
  "failing_service": "payment-service",
  "plain_english_summary": "2-sentence non-technical explanation of what broke and why.",
  "technical_root_cause": "Detailed technical breakdown referencing exact log lines and runbook rules.",
  "remediation_steps": ["Step 1...", "Step 2...", "Step 3..."],
  "proposed_patch_or_commands": "Exact bash commands or Python code fix ready for engineer approval"
}"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"SRE RUNBOOK:\n{runbook_text}\n\nFILTERED ANOMALY LOGS:\n{filtered_logs}"}
        ],
        temperature=0.1,
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)
def main():
    st.set_page_config(page_title="Autonomous DevOps Incident RCA Agent", layout="wide")
    st.title("🚨 Autonomous DevOps & Log Root-Cause Analysis (RCA) Agent")
    st.markdown("AI Night-Watchman that filters noisy server logs, diagnoses crashes against your SRE Runbook, and drafts safe remediation patches.")

    with st.sidebar:
        st.header("📂 Log & Runbook Source")
        mode = st.radio("Choose Input Mode:", ["Built-in Production Crash Scenarios", "Upload Your Own .log / .txt File"])
        
        if mode == "Built-in Production Crash Scenarios":
            selected_scenario = st.selectbox("Select Incident Scenario:", list(SAMPLE_LOGS.keys()))
            raw_logs = SAMPLE_LOGS[selected_scenario]
        else:
            uploaded_log = st.file_uploader("Upload server log file (.log or .txt)", type=["log", "txt"])
            raw_logs = uploaded_log.read().decode("utf-8", errors="ignore") if uploaded_log else ""

        st.divider()
        with st.expander("📘 View Active SRE Runbook", expanded=False):
            runbook_text = st.text_area("Edit or customize SRE Runbook:", value=SRE_RUNBOOK, height=250)

    if not raw_logs:
        st.info("👈 Upload a `.log` or `.txt` error file in the sidebar (or switch to Built-in Scenarios) to begin.")
        return

    st.subheader("1️⃣ Raw Server Logs Stream")
    st.code(raw_logs, language="log")

    if st.button("🔍 Run Autonomous RCA Investigation", type="primary"):
        st.session_state["fix_approved"] = False
        with st.spinner("Filtering log noise and cross-referencing SRE Runbook..."):
            parsed = filter_anomalies(raw_logs)
            diagnosis = run_rca_agent(parsed["filtered_logs"], runbook_text)
            st.session_state["parsed"] = parsed
            st.session_state["diagnosis"] = diagnosis

    if "diagnosis" in st.session_state:
        parsed = st.session_state["parsed"]
        diag = st.session_state["diagnosis"]

        st.divider()
        st.subheader("2️⃣ Log Telemetry & Noise Reduction")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Log Lines", parsed["total_lines"])
        c2.metric("Warnings", parsed["counts"]["WARN"])
        c3.metric("Errors / Fatals", parsed["counts"]["ERROR"])
        c4.metric("Critical Alerts", parsed["counts"]["CRITICAL"])

        df_counts = pd.DataFrame({
            "Severity": list(parsed["counts"].keys()),
            "Count": list(parsed["counts"].values())
        })
        fig = px.bar(df_counts, x="Severity", y="Count", color="Severity", title="Log Event Distribution", height=260)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader(f"3️⃣ Root-Cause Diagnosis ({diag.get('incident_id')} | {diag.get('severity')})")
        st.info(f"**Plain-English Summary:** {diag.get('plain_english_summary')}")
        st.markdown(f"**Failing Service:** `{diag.get('failing_service')}`")
        st.markdown(f"**Technical Root Cause:** {diag.get('technical_root_cause')}")

        st.markdown("**Recommended Remediation Steps:**")
        for step in diag.get("remediation_steps", []):
            st.markdown(f"- {step}")

        st.subheader("4️⃣ Proposed Fix & Human-in-the-Loop Approval")
        st.code(diag.get("proposed_patch_or_commands", ""), language="bash")

        col_approve, col_reject = st.columns([1, 4])
        with col_approve:
            if st.button("✅ Approve & Execute Fix", type="primary"):
                st.session_state["fix_approved"] = True
        with col_reject:
            if st.button("❌ Reject / Escalate to Senior SRE"):
                st.warning("Incident escalated to Senior On-Call Engineer with full RCA report attached.")

        if st.session_state.get("fix_approved"):
            st.success(f"🚀 Fix approved at {datetime.now().strftime('%H:%M:%S')}! Remediation script queued for `{diag.get('failing_service')}` and post-mortem ticket logged.")

if __name__ == "__main__":
    main()
