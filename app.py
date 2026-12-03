import streamlit as st
from pypdf import PdfReader
import docx2txt
import re
import io
import pandas as pd
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
import zipfile

st.set_page_config(page_title="Limitless Blue AI", page_icon="💎", layout="wide")

st.markdown("""
    <style>
    h1 { color: #4e8cff; font-family: 'Helvetica Neue', sans-serif; font-weight: 700; }
    h3 { color: var(--text-color); font-weight: 400; opacity: 0.8; }
    h4 { color: var(--text-color); border-bottom: 2px solid #1d4ed8; padding-bottom: 6px; margin-top: 15px; }
    .stButton>button { background-color: #1d4ed8; color: white; border-radius: 6px; width: 100%; height: 45px; font-weight: bold; border: none; }
    .metric-box { padding: 14px; background-color: rgba(78, 140, 255, 0.12); color: var(--text-color); border-radius: 8px; margin: 10px 0; border-left: 4px solid #4e8cff; font-size: 14px; line-height: 1.6; }
    .risk-box { padding: 14px; background-color: rgba(239, 68, 68, 0.12); color: var(--text-color); border-radius: 8px; margin: 10px 0; border-left: 4px solid #ef4444; font-size: 14px; line-height: 1.6; }
    </style>
""", unsafe_allow_html=True)

def clean_text(raw):
    bad_chars = ("\u25a0", "\u25aa", "\u25ab", "\u25cf", "\u2022", "\u25c6", "\uf0b7", "\x00")
    text = str(raw)
    for ch in bad_chars:
        text = text.replace(ch, "")
    text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def pdf_safe(text):
    cleaned = clean_text(text)
    return cleaned.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def discover_subject(txt):
    stop_words = {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has",
        "had", "will", "shall", "must", "may", "can", "could", "would", "should", "into", "onto",
        "upon", "under", "over", "between", "through", "during", "before", "after", "above", "below",
        "each", "every", "all", "any", "both", "such", "other", "than", "then", "also", "only",
        "which", "their", "there", "these", "those", "where", "when", "while", "being", "been",
        "not", "but", "per", "via", "against", "within", "without", "section", "page", "document",
        "report", "total", "including", "based", "related", "following", "accordance", "pursuant"
    }
    words = re.findall(r'\b[a-zA-Z]{4,}\b', txt.lower())
    counts = dict()
    for w in words:
        if w not in stop_words:
            counts[w] = counts.get(w, 0) + 1

    ranked = list()
    for w, c in counts.items():
        ranked.append((c, w))
    ranked.sort(reverse=True)

    top_terms = list()
    for _, w in ranked:
        top_terms.append(w.capitalize())
        if len(top_terms) == 2:
            break

    if len(top_terms) == 2:
        subject_label = " & ".join(top_terms)
    elif len(top_terms) == 1:
        subject_label = next(iter(top_terms))
    else:
        subject_label = "Enterprise"

    h1 = f"{subject_label} Metrics & Quantitative Data"
    h2 = f"{subject_label} Protocols & Mandatory Directives"
    h3 = f"{subject_label} Liabilities & Risk Assessment"
    return subject_label, (h1, h2, h3)

def build_report(fmt, name, subject, headers, fin_data, ops_data, rsk_data):
    h1, h2, h3 = headers
    if "txt" in fmt:
        rep = f"LIMITLESS BLUE INTELLIGENCE BRIEF | {subject.upper()}\nSource: {clean_text(name)}\n" + "=" * 55 + "\n\n"
        rep += f"[{h1.upper()}]\n" + "\n".join(f"- {clean_text(f)}" for f in fin_data) + "\n\n"
        rep += f"[{h2.upper()}]\n" + "\n".join(f"- {clean_text(o)}" for o in ops_data) + "\n\n"
        rep += f"[{h3.upper()}]\n" + "\n".join(f"- {clean_text(r)}" for r in rsk_data)
        return rep.encode("utf-8")

    if "docx" in fmt:
        doc = Document()
        doc.add_heading(f"Limitless Blue | {subject} Intelligence Report", 0)
        for title, dataset in ((h1, fin_data), (h2, ops_data), (h3, rsk_data)):
            doc.add_heading(title, level=1)
            for item in dataset:
                doc.add_paragraph(clean_text(item), style="List Bullet")
        out = io.BytesIO()
        doc.save(out)
        return out.getvalue()

    out = io.BytesIO()
    p_doc = SimpleDocTemplate(out, pagesize=letter, title="Limitless Blue Executive Report")
    title_style = ParagraphStyle("LBTitle", fontName="Helvetica-Bold", fontSize=19, leading=24, spaceAfter=6)
    sub_style = ParagraphStyle("LBSub", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=12)
    head_style = ParagraphStyle("LBHead", fontName="Helvetica-Bold", fontSize=13, leading=17, spaceBefore=10, spaceAfter=6)
    body_style = ParagraphStyle("LBBody", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=4)

    ctx = list()
    ctx.append(Paragraph("<font color='#1d4ed8'><b>Limitless Blue Executive Report</b></font>", title_style))
    ctx.append(Paragraph(f"<font color='#475569'>Subject Focus: {pdf_safe(subject)} | Source: {pdf_safe(name)}</font>", sub_style))
    ctx.append(Spacer(1, 6))
    for h, c, l in ((h1, "#1e3a8a", fin_data), (h2, "#1e3a8a", ops_data), (h3, "#7f1d1d", rsk_data)):
        ctx.append(Paragraph(f"<font color='{c}'><b>{pdf_safe(h)}</b></font>", head_style))
        for item in l:
            ctx.append(Paragraph(f"- {pdf_safe(item)}", body_style))
        ctx.append(Spacer(1, 8))
    p_doc.build(ctx)
    return out.getvalue()

def extract_text(raw_bytes, ext):
    if ext == "pdf":
        parts = list()
        for p in PdfReader(io.BytesIO(raw_bytes)).pages:
            parts.append(p.extract_text() or "")
        return "\n".join(parts)
    if ext == "docx":
        return docx2txt.process(io.BytesIO(raw_bytes))
    if ext == "txt":
        return raw_bytes.decode("utf-8", errors="ignore")
    return ""

def top_five(scored_list):
    scored_list.sort(reverse=True)
    out = list()
    for _, sentence in scored_list:
        out.append(sentence)
        if len(out) == 5:
            break
    return out

def analyze_limitless(txt):
    raw_sentences = re.split(r'(?<=[\.!?])\s+|\n+', txt)
    candidates = list()
    seen_norm = set()

    for s in raw_sentences:
        s_clean = clean_text(s)
        words = s_clean.split()
        if len(words) < 6 or len(s_clean) > 480:
            continue
        norm = re.sub(r'\W+', '', s_clean.lower())
        if norm not in seen_norm:
            seen_norm.add(norm)
            candidates.append(s_clean)

    num_re = re.compile(r'(\d[\d,\.]*\s?(%|percent|million|billion|usd|zar|eur|gbp|jpy|aed|cad|aud|chf|cny|inr|ngn|kes|gb|tb|mb|kg|tons|hours|days)|[$€£¥₹₦]\s?\d)', re.IGNORECASE)
    risk_keys = ("liabilit", "breach", "damage", "nondisclosure", "nda", "comply", "compliance", "restrict", "penalt", "exclus", "waiting period", "reject", "indemnit", "terminat", "arbitrat", "default", "encumbrance", "forfeit", "vulnerab", "downtime", "infract", "injunct", "violat", "hazard", "dispute", "prohibit", "expos", "risk", "fail")
    dir_keys = ("must", "shall", "protocol", "mandat", "requir", "authoriz", "authenticat", "procedur", "schedul", "guideline", "obligat", "deliver", "notice", "instruct", "verif", "audit", "govern", "standard", "policy", "tenet", "adhere", "cross-reference", "extract", "step", "process")
    val_keys = ("revenue", "profit", "expenditure", "cost", "margin", "budget", "fee", "tariff", "limit", "benefit", "premium", "valuat", "rent", "levy", "sla", "capacity", "output", "yield", "rate", "benchmark", "index", "projected", "total", "balance", "metric", "kpi", "amount", "volume", "target")

    scored_rsk = list()
    scored_dir = list()
    scored_val = list()

    for s in candidates:
        low = s.lower()
        r_score = sum(2 for k in risk_keys if k in low)
        d_score = sum(2 for k in dir_keys if k in low)
        v_score = sum(1 for k in val_keys if k in low)
        if num_re.search(s):
            v_score += 3

        top = max(r_score, d_score, v_score)
        if top == 0:
            continue
        if r_score == top:
            scored_rsk.append((r_score, s))
        elif d_score == top:
            scored_dir.append((d_score, s))
        else:
            scored_val.append((v_score, s))

    return top_five(scored_val), top_five(scored_dir), top_five(scored_rsk)

st.markdown("# 💎 Limitless Blue | Enterprise Document Intelligence Engine")
st.markdown("### Secure, localized data extraction for corporate and legal compliance evaluation.")
st.markdown("---")

uploaded_file = st.file_uploader("Upload Corporate File (PDF, DOCX, TXT, or ZIP)")

if "fin" not in st.session_state:
    st.session_state.fin = list()
    st.session_state.ops = list()
    st.session_state.rsk = list()
    st.session_state.active_fn = None
    st.session_state.subject = "Enterprise"
    st.session_state.headers = ("Key Metrics & Quantitative Data", "Operational & Mandatory Directives", "Critical Liabilities & Risk Assessment")

if uploaded_file:
    if st.session_state.active_fn != uploaded_file.name:
        file_bytes = uploaded_file.getvalue()
        txt = ""
        ext = uploaded_file.name.split(".").pop().lower()
        if ext == "zip":
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
                for info in z.infolist():
                    if not info.filename.startswith("__MACOSX/") and not info.is_dir():
                        inner_ext = info.filename.split(".").pop().lower()
                        with z.open(info) as f:
                            txt += extract_text(f.read(), inner_ext) + "\n"
        else:
            txt = extract_text(file_bytes, ext)

        if txt.strip():
            subj, hdrs = discover_subject(txt)
            fin_res, ops_res, rsk_res = analyze_limitless(txt)
            st.session_state.fin = fin_res
