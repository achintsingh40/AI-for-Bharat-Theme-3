import streamlit as st
import pandas as pd
from pdf_parser import extract_text_from_pdf
from extractor import extract_criteria, extract_bidder_info, evaluate

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="TenderAI — CRPF Procurement",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@300;400;500&display=swap');

/* ── Reset & Base ── */
*, *::before, *::after { box-sizing: border-box; }

html, body, [data-testid="stAppViewContainer"] {
    background: #080c14 !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
}

[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(ellipse 80% 50% at 20% 10%, rgba(0,168,255,0.06) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 80%, rgba(99,255,180,0.04) 0%, transparent 60%),
        #080c14 !important;
}

[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stSidebar"] { background: #0d1117 !important; }
.block-container { padding: 2rem 3rem !important; max-width: 1400px !important; }

/* ── Hero Header ── */
.hero {
    text-align: center;
    padding: 3.5rem 2rem 2.5rem;
    position: relative;
}
.hero-tag {
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #00a8ff;
    background: rgba(0,168,255,0.08);
    border: 1px solid rgba(0,168,255,0.2);
    padding: 0.3rem 1rem;
    border-radius: 2px;
    margin-bottom: 1.2rem;
}
.hero h1 {
    font-family: 'Syne', sans-serif !important;
    font-size: clamp(2.2rem, 5vw, 3.8rem) !important;
    font-weight: 800 !important;
    line-height: 1.1 !important;
    color: #f0f6ff !important;
    letter-spacing: -0.02em !important;
    margin: 0 0 0.8rem !important;
}
.hero h1 span { color: #00a8ff; }
.hero p {
    font-size: 1rem;
    color: #64748b;
    font-weight: 300;
    letter-spacing: 0.01em;
    margin: 0;
}
.hero-line {
    width: 60px;
    height: 2px;
    background: linear-gradient(90deg, #00a8ff, transparent);
    margin: 1.5rem auto 0;
}

/* ── Upload Zone ── */
.upload-section {
    background: rgba(255,255,255,0.02);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 12px;
    padding: 2rem;
    margin-bottom: 1rem;
    transition: border-color 0.3s;
}
.upload-section:hover { border-color: rgba(0,168,255,0.2); }
.upload-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: #00a8ff;
    margin-bottom: 0.5rem;
    display: block;
}

/* ── Run Button ── */
.stButton > button {
    width: 100% !important;
    background: linear-gradient(135deg, #00a8ff 0%, #0066cc 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.9rem 2rem !important;
    font-family: 'Syne', sans-serif !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.05em !important;
    cursor: pointer !important;
    transition: all 0.2s !important;
    margin-top: 1rem !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 30px rgba(0,168,255,0.3) !important;
}

/* ── Verdict Cards ── */
.verdict-card {
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin: 1.5rem 0;
    display: flex;
    align-items: center;
    gap: 1rem;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.1rem;
    border: 1px solid;
}
.verdict-eligible {
    background: rgba(16,185,129,0.08);
    border-color: rgba(16,185,129,0.3);
    color: #10b981;
}
.verdict-ineligible {
    background: rgba(239,68,68,0.08);
    border-color: rgba(239,68,68,0.3);
    color: #ef4444;
}
.verdict-review {
    background: rgba(245,158,11,0.08);
    border-color: rgba(245,158,11,0.3);
    color: #f59e0b;
}
.verdict-icon { font-size: 1.5rem; }

/* ── Criteria Pills ── */
.criteria-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-top: 0.5rem;
}
.criteria-pill {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    background: rgba(0,168,255,0.07);
    border: 1px solid rgba(0,168,255,0.15);
    color: #93c5fd;
    padding: 0.3rem 0.75rem;
    border-radius: 4px;
}
.criteria-pill.mandatory { border-color: rgba(239,68,68,0.3); color: #fca5a5; background: rgba(239,68,68,0.06); }

/* ── Bidder Header ── */
.bidder-header {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 1.5rem 0 0.5rem;
    border-top: 1px solid rgba(255,255,255,0.06);
    margin-top: 2rem;
}
.bidder-icon {
    width: 42px; height: 42px;
    background: rgba(0,168,255,0.1);
    border: 1px solid rgba(0,168,255,0.2);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.2rem;
}
.bidder-name {
    font-family: 'Syne', sans-serif;
    font-size: 1.2rem;
    font-weight: 700;
    color: #f0f6ff;
}
.bidder-sub {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    color: #475569;
    letter-spacing: 0.1em;
}

/* ── Criterion Row ── */
.criterion-row {
    background: rgba(255,255,255,0.02);
    border: 1px solid rgba(255,255,255,0.05);
    border-radius: 10px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 0.75rem;
    border-left: 3px solid;
}
.criterion-row.pass { border-left-color: #10b981; }
.criterion-row.fail { border-left-color: #ef4444; }
.criterion-row.review { border-left-color: #f59e0b; }

.criterion-title {
    font-family: 'Syne', sans-serif;
    font-weight: 600;
    font-size: 0.95rem;
    color: #e2e8f0;
    margin-bottom: 0.5rem;
}
.criterion-meta {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: #64748b;
    line-height: 1.8;
}
.criterion-meta strong { color: #94a3b8; }
.criterion-quote {
    font-style: italic;
    color: #475569;
    font-size: 0.75rem;
    margin-top: 0.4rem;
    padding-left: 0.75rem;
    border-left: 2px solid rgba(255,255,255,0.08);
}

/* ── Status Badge ── */
.badge {
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    font-weight: 500;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    padding: 0.2rem 0.6rem;
    border-radius: 3px;
}
.badge-pass { background: rgba(16,185,129,0.15); color: #10b981; }
.badge-fail { background: rgba(239,68,68,0.15); color: #ef4444; }
.badge-review { background: rgba(245,158,11,0.15); color: #f59e0b; }

/* ── Dataframe ── */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(255,255,255,0.06) !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}

/* ── Divider ── */
hr { border-color: rgba(255,255,255,0.05) !important; }

/* ── Expander ── */
[data-testid="stExpander"] {
    background: rgba(255,255,255,0.02) !important;
    border: 1px solid rgba(255,255,255,0.06) !important;
    border-radius: 10px !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] { color: #00a8ff !important; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: rgba(255,255,255,0.02) !important;
    border: 1px dashed rgba(0,168,255,0.2) !important;
    border-radius: 10px !important;
}

/* ── Stats row ── */
.stats-row {
    display: flex;
    gap: 1rem;
    margin: 1rem 0;
}
.stat-box {
    flex: 1;
    background: rgba(255,255,255,0.02);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 10px;
    padding: 1rem 1.2rem;
    text-align: center;
}
.stat-number {
    font-family: 'Syne', sans-serif;
    font-size: 1.8rem;
    font-weight: 800;
    color: #00a8ff;
    line-height: 1;
}
.stat-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    color: #475569;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-top: 0.3rem;
}
</style>
""", unsafe_allow_html=True)

# ── Hero ──────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-tag">⚖ CRPF · Government Procurement · AI Evaluation</div>
    <h1>Tender<span>AI</span></h1>
    <p>Automated eligibility analysis for government procurement bids</p>
    <div class="hero-line"></div>
</div>
""", unsafe_allow_html=True)

# ── Upload Section ────────────────────────────────────────────
col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown('<span class="upload-label">01 — Tender Document</span>', unsafe_allow_html=True)
    tender_file = st.file_uploader("Upload the official tender PDF",
                                    type=["pdf"], key="tender",
                                    label_visibility="collapsed")
    if tender_file:
        st.markdown(f'<div style="font-family:IBM Plex Mono,monospace;font-size:0.75rem;color:#10b981;margin-top:0.5rem;">✓ {tender_file.name}</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<span class="upload-label">02 — Bidder Submissions</span>', unsafe_allow_html=True)
    bidder_files = st.file_uploader("Upload one or more bidder PDFs",
                                     type=["pdf"], accept_multiple_files=True,
                                     key="bidders", label_visibility="collapsed")
    if bidder_files:
        st.markdown(f'<div style="font-family:IBM Plex Mono,monospace;font-size:0.75rem;color:#10b981;margin-top:0.5rem;">✓ {len(bidder_files)} document(s) loaded</div>', unsafe_allow_html=True)

# ── Run Button ────────────────────────────────────────────────
_, btn_col, _ = st.columns([1, 2, 1])
with btn_col:
    run = st.button("⚡ Run Evaluation", use_container_width=True)

# ── Evaluation ────────────────────────────────────────────────
if run:
    if not tender_file or not bidder_files:
        st.error("Please upload both a tender document and at least one bidder PDF.")
        st.stop()

    # Extract criteria
    with st.spinner("Parsing tender document and extracting eligibility criteria..."):
        tender_text = extract_text_from_pdf(tender_file)
        criteria = extract_criteria(tender_text)

    if not criteria:
        st.error("No criteria could be extracted. Check if the PDF is readable.")
        st.stop()

    # Criteria summary
    mandatory_count = sum(1 for c in criteria if c.get("mandatory"))
    optional_count = len(criteria) - mandatory_count

    st.markdown(f"""
    <div class="stats-row">
        <div class="stat-box">
            <div class="stat-number">{len(criteria)}</div>
            <div class="stat-label">Total Criteria</div>
        </div>
        <div class="stat-box">
            <div class="stat-number" style="color:#ef4444">{mandatory_count}</div>
            <div class="stat-label">Mandatory</div>
        </div>
        <div class="stat-box">
            <div class="stat-number" style="color:#f59e0b">{optional_count}</div>
            <div class="stat-label">Optional</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{len(bidder_files)}</div>
            <div class="stat-label">Bidders</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("📋 View All Extracted Criteria"):
        pills_html = '<div class="criteria-grid">'
        for c in criteria:
            cls = "mandatory" if c.get("mandatory") else ""
            pills_html += f'<span class="criteria-pill {cls}">{c.get("name","").replace("_"," ")}</span>'
        pills_html += "</div>"
        st.markdown(pills_html, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        for c in criteria:
            tag = "🔴 Mandatory" if c.get("mandatory") else "🟡 Optional"
            st.markdown(f'<div class="criterion-meta"><strong>{c.get("name")}</strong> · {tag}<br>{c.get("description","")}</div><br>', unsafe_allow_html=True)

    # Evaluate each bidder
    eligible_count = 0
    ineligible_count = 0
    review_count = 0

    for bidder in bidder_files:
        name = bidder.name.replace(".pdf", "")

        st.markdown(f"""
        <div class="bidder-header">
            <div class="bidder-icon">🏢</div>
            <div>
                <div class="bidder-name">{name}</div>
                <div class="bidder-sub">BID SUBMISSION · EVALUATING {len(criteria)} CRITERIA</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.spinner(f"Evaluating {name}..."):
            bidder_text = extract_text_from_pdf(bidder)
            bidder_info = extract_bidder_info(bidder_text)
            results = evaluate(criteria, bidder_info)

        status = results["overall_status"]

        # Track counts
        if status == "Eligible": eligible_count += 1
        elif status == "Not Eligible": ineligible_count += 1
        else: review_count += 1

        # Verdict card
        if status == "Eligible":
            st.markdown('<div class="verdict-card verdict-eligible"><span class="verdict-icon">✅</span> ELIGIBLE — All mandatory criteria satisfied</div>', unsafe_allow_html=True)
        elif status == "Not Eligible":
            failed = [r for r in results["details"] if r["status"] == "Fail" and r["mandatory"]]
            st.markdown(f'<div class="verdict-card verdict-ineligible"><span class="verdict-icon">❌</span> NOT ELIGIBLE — Failed {len(failed)} mandatory criterion/criteria</div>', unsafe_allow_html=True)
        else:
            review = [r for r in results["details"] if r["status"] == "Review" and r["mandatory"]]
            st.markdown(f'<div class="verdict-card verdict-review"><span class="verdict-icon">⚠️</span> MANUAL REVIEW REQUIRED — {len(review)} mandatory criterion/criteria need human verification</div>', unsafe_allow_html=True)

        # Detailed breakdown
        with st.expander("🔍 Criterion-by-Criterion Breakdown"):
            for row in results["details"]:
                css_class = row["status"].lower()
                badge_class = f"badge-{css_class}"
                mandatory_label = '· mandatory' if row['mandatory'] else '· optional'
                st.markdown(f"""
<div class="criterion-row {css_class}">
    <div class="criterion-title">
        {row['criterion']}
        &nbsp;<span class="badge {badge_class}">{row['status']}</span>
        &nbsp;<span style="font-size:0.7rem;color:#475569">{mandatory_label}</span>
    </div>
    <div class="criterion-meta">
        <strong>Criterion:</strong> {row['description']}<br>
        <strong>Required:</strong> {row['expected'] or '—'} &nbsp;|&nbsp;
        <strong>Found:</strong> {row['actual'] or 'not found'}<br>
        <strong>Reason:</strong> {row['reason']}
    </div>
    {f'<div class="criterion-quote">"{row["source"]}"</div>' if row.get("source") else ''}
</div>
""", unsafe_allow_html=True)

    # Final summary across all bidders
    st.divider()
    st.markdown(f"""
    <div style="text-align:center;padding:2rem 0 1rem;">
        <div style="font-family:IBM Plex Mono,monospace;font-size:0.7rem;letter-spacing:0.2em;color:#475569;text-transform:uppercase;margin-bottom:1rem;">Evaluation Complete</div>
        <div class="stats-row" style="max-width:500px;margin:0 auto;">
            <div class="stat-box">
                <div class="stat-number" style="color:#10b981">{eligible_count}</div>
                <div class="stat-label">Eligible</div>
            </div>
            <div class="stat-box">
                <div class="stat-number" style="color:#ef4444">{ineligible_count}</div>
                <div class="stat-label">Not Eligible</div>
            </div>
            <div class="stat-box">
                <div class="stat-number" style="color:#f59e0b">{review_count}</div>
                <div class="stat-label">Need Review</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)