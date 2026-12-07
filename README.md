# 🚨 Autonomous DevOps & Log Root-Cause Analysis (RCA) Agent

**Live Demo:** [vishwa-devops-rca.streamlit.app](https://streamlit.app)

An AI Site Reliability Engineering (SRE) assistant that filters noisy production server logs, diagnoses outages against internal incident runbooks, and drafts remediation patches with human-in-the-loop approval.

## 🏗️ Architecture & Key Features

* **Deterministic Log Telemetry & Anomaly Filtering:** Parses raw server logs (`INFO`, `WARN`, `ERROR`, `CRITICAL`), strips out routine noise, visualizes severity spikes via **Plotly Express**, and isolates failure tracebacks.
* **Runbook-Grounded Root-Cause Analysis:** Uses Groq (`openai/gpt-oss-120b`) with structured JSON outputs to cross-reference error signatures against an SRE Runbook (`INC-101` to `INC-103` or novel crashes), generating both plain-English summaries and deep technical breakdowns.
* **Human-in-the-Loop Remediation:** Drafts exact terminal commands and Python code patches with an interactive engineer approval/escalation workflow.

## 🛠️ Tech Stack
* **Frontend & Cloud Hosting:** Streamlit, Streamlit Community Cloud
* **LLM Inference:** Groq API (`openai/gpt-oss-120b`) with structured JSON outputs
* **Data & Visualization:** Python, Pandas, Plotly Express
