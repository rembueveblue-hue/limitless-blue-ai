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
    bad = ("\u25a0", "\u25aa", "\u25ab", "\u25cf", "\u2022", "\u25c6", "\uf0b7", "\x00")
    t = str(raw)
    for ch in bad:
        t = t.replace(ch, "")
    t = t.replace("\u2013", "-").replace("\u2014", "-").replace("\u2018", "'").replace("\u2019", "'")
    return re.sub(r'\s+', ' ', t).strip()

def pdf_safe(t):
    return clean_text(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def discover_subject(txt):
    skip = {"the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "will", "shall", "must", "may", "can", "into", "under", "over", "between", "through", "during", "each", "all", "any", "such", "other", "than", "also", "only", "which", "their", "there", "these", "those", "where", "when", "not", "but", "per", "via", "within", "without", "section", "page", "document", "report", "total", "including", "based"}
    counts = dict()
    for w in re.findall(r'\b[a-zA-Z]{4,}\b', txt.lower()):
        if w not in skip:
            counts[w] = counts.get(w, 0) + 1
    ranked = sorted(((c, w) for w, c in counts.items()), reverse=True)
    top = list()
    for _, w in ranked:
        top.append(w.capitalize())
        if len(top) == 2:
            break
    subj = " & ".join(top) if top else "Enterprise"
    return subj, (f"{subj} Metrics & Quantitative Data", f"{subj} Protocols & Mandatory Directives", f"{subj} Liabilities & Risk Assessment")

def build_report(fmt, name, subj, hdrs, fin, ops, rsk):
    h1, h2, h3 = hdrs
    if "txt" in fmt:
        rep = f"LIMITLESS BLUE BRIEF | {subj.upper()}\nSource: {clean_text(name)}\n" + "=" * 50 + "\n\n"
        rep += f"({h1})\n" + "\n".join(f"- {clean_text(x)}" for x in fin) + "\n\n"
        rep += f"({h2})\n" + "\n".join(f"- {clean_text(x)}" for x in ops) + "\n\n"
        rep += f"({h3})\n" + "\n".join(f"- {clean_text(x)}" for x in rsk)
        return rep.encode("utf-8")
    if "docx" in fmt:
        doc = Document()
        doc.add_heading(f"Limitless Blue | {subj} Executive Report", 0)
        for title, items in ((h1, fin), (h2, ops), (h3, rsk)):
            doc.add_heading(title, level=1)
            for item in items:
                doc.add_paragraph(clean_text(item), style="List Bullet")
        out = io.BytesIO()
        doc.save(out)
        return out.getvalue()
    out = io.BytesIO()
    p_doc = SimpleDocTemplate(out, pagesize=letter, title="Limitless Blue Report")
    t_st = ParagraphStyle("T", fontName="Helvetica-Bold", fontSize=18, leading=22, spaceAfter=6)
    s_st = ParagraphStyle("S", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=10)
    h_st = ParagraphStyle("H", fontName="Helvetica-Bold", fontSize=13, leading=17, spaceBefore=8, spaceAfter=4)
    b_st = ParagraphStyle("B", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=4)
    ctx = list((Paragraph("<font color='#1d4ed8'><b>Limitless Blue Executive Report</b></font>", t_st), Paragraph(f"<font color='#475569'>Subject: {pdf_safe(subj)} | File: {pdf_safe(name)}</font>", s_st)))
    for h, c, items in ((h1, "#1e3a8a", fin), (h2, "#1e3a8a", ops), (h3, "#7f1d1d", rsk)):
        ctx.append(Paragraph(f"<font color='{c}'><b>{pdf_safe(h)}</b></font>", h_st))
        for item in items:
            ctx.append(Paragraph(f"- {pdf_safe(item)}", b_st))
        ctx.append(Spacer(1, 8))
    p_doc.build(ctx)
    return out.getvalue()

def read_file(f_obj, ext):
    if ext == "pdf":
        return "\n".join(p.extract_text() or "" for p in PdfReader(f_obj).pages)
    if ext == "docx":
        return docx2txt.process(f_obj)
    if ext == "txt":
        return f_obj.read().decode("utf-8", errors="ignore")
    return ""

def analyze_doc(txt):
    seen = set()
    cands = list()
    for s in re.split(r'(?<=[\.!?])\s+|\n+', txt):
        sc = clean_text(s)
        if 15 < len(sc) < 500:
            key = re.sub(r'\W+', '', sc.lower())
            if key not in seen:
                seen.add(key)
                cands.append(sc)
    num_re = re.compile(r'(\d[\d,\.]*\s?(%|percent|million|billion|usd|zar|eur|gbp|jpy|aed|gb|tb|days|hours)|[$€£¥]\s?\d)', re.IGNORECASE)
    k_rsk = ("liabilit", "breach", "damage", "nda", "comply", "compliance", "restrict", "penalt", "exclus", "reject", "indemnit", "terminat", "arbitrat", "default", "forfeit", "vulnerab", "downtime", "violat", "hazard", "dispute", "risk", "fail")
    k_dir = ("must", "shall", "protocol", "mandat", "requir", "authoriz", "authenticat", "procedur", "schedul", "guideline", "obligat", "deliver", "notice", "instruct", "verif", "audit", "govern", "policy", "tenet", "adhere", "step", "process")
    k_val = ("revenue", "profit", "expenditure", "cost", "margin", "budget", "fee", "tariff", "limit", "benefit", "premium", "valuat", "rent", "levy", "sla", "capacity", "output", "yield", "rate", "benchmark", "index", "projected", "total", "balance", "metric", "kpi", "amount")
    fin, ops, rsk = list(), list(), list()
    for s in cands:
        low = s.lower()
        rs = sum(2 for k in k_rsk if k in low)
        ds = sum(2 for k in k_dir if k in low)
        vs = sum(1 for k in k_val if k in low) + (3 if num_re.search(s) else 0)
        top = max(rs, ds, vs)
        if top == 0:
            continue
        if rs == top and len(rsk) < 5:
            rsk.append(s)
        elif ds == top and len(ops) < 5:
            ops.append(s)
        elif len(fin) < 5:
            fin.append(s)
    if not fin and not ops and not rsk:
        for s in cands:
            fin.append(s)
            if len(fin) == 5:
                break
    return fin, ops, rsk

st.markdown("# 💎 Limitless Blue | Enterprise Document Intelligence Engine")
st.markdown("### Secure, localized data extraction for corporate and legal compliance evaluation.")
st.markdown("---")

uploaded = st.file_uploader("Upload Corporate File (PDF, DOCX, TXT, or ZIP)")

if "fin" not in st.session_state:
    st.session_state.fin, st.session_state.ops, st.session_state.rsk, st.session_state.active_fn = list(), list(), list(), None
    st.session_state.subj = "Enterprise"
    st.session_state.hdrs = ("Key Metrics & Quantitative Data", "Operational & Mandatory Directives", "Critical Liabilities & Risk Assessment")

if uploaded:
    if st.session_state.active_fn != uploaded.name:
        ext = uploaded.name.split(".").pop().lower()
        txt = ""
        if ext == "zip":
            with zipfile.ZipFile(uploaded) as z:
                for info in z.infolist():
                    if not info.filename.startswith("__MACOSX/") and not info.is_dir():
                        ie = info.filename.split(".").pop().lower()
                        txt += read_file(io.BytesIO(z.read(info.filename)), ie) + "\n"
        else:
            txt = read_file(uploaded, ext)
        if txt.strip():
            st.session_state.subj, st.session_state.hdrs = discover_subject(txt)
            st.session_state.fin, st.session_state.ops, st.session_state.rsk = analyze_doc(txt)
            st.session_state.active_fn = uploaded.name
            st.success(f"Successfully analyzed: {uploaded.name} | Subject Focus: {st.session_state.subj}")
        else:
            st.warning("No readable text found (this PDF may be a scanned image without a text layer).")
            st.session_state.active_fn = None

    if st.session_state.active_fn:
        h1, h2, h3 = st.session_state.hdrs
        st.subheader(f"📋 Executive Intelligence Summary ({st.session_state.subj})")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"#### {h1}")
            for i in st.session_state.fin:
                st.markdown(f"<div class='metric-box'><b>(METRIC)</b> {i}</div>", unsafe_allow_html=True)
            st.markdown(f"#### {h2}")
            for i in st.session_state.ops:
                st.markdown(f"<div class='metric-box'><b>(DIRECTIVE)</b> {i}</div>", unsafe_allow_html=True)
        with c2:
            st.markdown(f"#### {h3}")
            for i in st.session_state.rsk:
                st.markdown(f"<div class='risk-box'><b>(CRITICAL RISK)</b> {i}</div>", unsafe_allow_html=True)
        st.bar_chart(pd.DataFrame({"Metrics": list(("Metrics", "Directives", "Risks")), "Count": list((len(st.session_state.fin), len(st.session_state.ops), len(st.session_state.rsk)))}), x="Metrics", y="Count", use_container_width=True)
        st.markdown("---")
        st.subheader("📥 Export Intelligence Report Hub")
        fmt = st.selectbox("Select Export Format Preference:", list(("Portable Document Format (.pdf)", "Microsoft Word (.docx)", "Plain Text Document (.txt)")))
        em = "pdf" if "pdf" in fmt else "docx" if "docx" in fmt else "txt"
