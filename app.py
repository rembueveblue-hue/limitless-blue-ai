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

st.set_page_config(page_title="Limitless Blue AI", page_icon="🔷", layout="wide")

st.markdown("""
    <style>
    h1 { font-family: 'Helvetica Neue', sans-serif; font-weight: 700; }
    h3 { color: var(--text-color); font-weight: 400; opacity: 0.9; }
    h4 { color: var(--text-color); border-bottom: 2px solid #1d4ed8; padding-bottom: 6px; margin-top: 15px; }
    .stButton>button, .stDownloadButton>button { background-color: #1d4ed8; color: white; border-radius: 6px; width: 100%; height: 45px; font-weight: bold; border: none; }
    .metric-box { padding: 14px; background-color: rgba(78, 140, 255, 0.12); color: var(--text-color); border-radius: 8px; margin: 10px 0; border-left: 4px solid #4e8cff; font-size: 14px; line-height: 1.6; }
    .risk-box { padding: 14px; background-color: rgba(239, 68, 68, 0.12); color: var(--text-color); border-radius: 8px; margin: 10px 0; border-left: 4px solid #ef4444; font-size: 14px; line-height: 1.6; }
    </style>
""", unsafe_allow_html=True)

def clean_text(s):
    s = str(s).replace("\ufb01", "fi").replace("\ufb02", "fl")
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    kept = list()
    for ch in s:
        code = ord(ch)
        if 32 <= code <= 126:
            kept.append(ch)
        else:
            kept.append(" ")
    cleaned = re.sub(r'\s+', ' ', "".join(kept)).strip()
    for bad, good in (
        ("fi c", "fic"), ("fi l", "fil"), ("fi n", "fin"), ("fi r", "fir"), ("fi t", "fit"),
        ("fi d", "fid"), ("fi g", "fig"), ("fi e", "fie"), ("fi s", "fis"), ("fi v", "fiv"),
        ("fl u", "flu"), ("fl e", "fle"), ("fl o", "flo"), ("fl a", "fla"), ("fl i", "fli")
    ):
        cleaned = cleaned.replace(bad, good)
    cleaned = re.sub(r'^\d+\)\s*', '', cleaned)
    return cleaned.strip()

def build_report(fmt, name, fin_data, ops_data, rsk_data):
    if "txt" in fmt:
        rep = f"LIMITLESS BLUE SUMMARY:\n{clean_text(name).upper()}\n" + "=" * 50 + "\n\n"
        rep += "[KEY METRICS & FIGURES]\n" + "\n".join(f"- {clean_text(f)}" for f in fin_data) + "\n\n"
        rep += "[KEY DIRECTIVES & ACTIONS]\n" + "\n".join(f"- {clean_text(o)}" for o in ops_data) + "\n\n"
        rep += "[CRITICAL RISKS & COMPLIANCE]\n" + "\n".join(f"- {clean_text(r)}" for r in rsk_data)
        return rep.encode("utf-8")
    elif "docx" in fmt:
        doc = Document()
        doc.add_heading("Limitless Blue Executive Summary", 0)
        for title, dataset in (("Key Metrics & Figures", fin_data), ("Key Directives & Actions", ops_data), ("Critical Risks & Compliance", rsk_data)):
            doc.add_heading(title, level=1)
            for item in dataset:
                doc.add_paragraph(clean_text(item), style="List Bullet")
        out = io.BytesIO()
        doc.save(out)
        return out.getvalue()
    else:
        out = io.BytesIO()
        p_doc = SimpleDocTemplate(out, pagesize=letter, title="Limitless Blue Executive Report")
        t_st = ParagraphStyle("T", fontName="Helvetica-Bold", fontSize=20, leading=24, spaceAfter=12)
        h_st = ParagraphStyle("H", fontName="Helvetica-Bold", fontSize=14, leading=18, spaceBefore=10, spaceAfter=6)
        b_st = ParagraphStyle("B", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=4)

        ctx = list((Paragraph("<font color='#1d4ed8'><b>Limitless Blue Executive Report</b></font>", t_st), Spacer(1, 10)))
        for h, c, l in (("Key Metrics & Figures", "#1e3a8a", fin_data), ("Key Directives & Actions", "#1e3a8a", ops_data), ("Critical Risks & Compliance", "#7f1d1d", rsk_data)):
            ctx.append(Paragraph(f"<font color='{c}'><b>{h}</b></font>", h_st))
            for item in l:
                safe_txt = clean_text(item).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                ctx.append(Paragraph(f"- {safe_txt}", b_st))
            ctx.append(Spacer(1, 8))
        p_doc.build(ctx)
        return out.getvalue()

def read_file(f_obj, ext):
    if ext == "pdf":
        pages = list()
        for p in PdfReader(f_obj).pages:
            pages.append(p.extract_text() or "")
        return " ".join(pages)
    if ext == "docx":
        return docx2txt.process(f_obj)
    if ext == "txt":
        return f_obj.read().decode("utf-8", errors="ignore")
    return ""

st.markdown("# 🔷 Limitless Blue | Enterprise Document Intelligence Engine")
st.markdown("### Secure, localized data extraction for corporate and legal compliance evaluation.")
st.markdown("---")

uploaded_file = st.file_uploader("Upload Corporate Files (PDF, DOCX, TXT, or ZIP Archive)", type=list(("pdf", "docx", "txt", "zip")))

if "fin" not in st.session_state:
    st.session_state.fin = list()
    st.session_state.ops = list()
    st.session_state.rsk = list()
    st.session_state.active_fn = None

if not uploaded_file:
    st.session_state.fin = list()
    st.session_state.ops = list()
    st.session_state.rsk = list()
    st.session_state.active_fn = None

if uploaded_file:
    if st.session_state.active_fn != uploaded_file.name:
        txt = ""
        ext = uploaded_file.name.split(".").pop().lower()
        if ext == "zip":
            with zipfile.ZipFile(uploaded_file) as z:
                for info in z.infolist():
                    if not info.filename.startswith("__MACOSX/") and not info.is_dir():
                        inner_ext = info.filename.split(".").pop().lower()
                        raw_inner = z.read(info.filename)
                        txt += read_file(io.BytesIO(raw_inner), inner_ext) + " "
        else:
            txt = read_file(uploaded_file, ext)

        if txt.strip():
            merged = clean_text(txt)
            sentences = re.split(r'(?<=[\.!?])\s+', merged)

            k_fin = ("$", "€", "£", "¥", "zar", "aed", "%", "revenue", "profit", "expenditure", "cost", "margin", "budget", "fee", "tariff", "limit", "benefit", "premium", "valuat", "rent", "levy", "sla", "capacity", "rate", "benchmark", "index", "total", "amount", "data", "result", "metric")
            k_ops = ("protocol", "tenet", "must", "shall", "extract", "auth", "step", "schedul", "scrub", "mandatory", "rule", "notice", "deliverable", "guideline", "treatment", "zoning", "transfer", "pipeline", "schema", "workflow", "audit", "procedure", "require", "record", "plan")
            k_rsk = ("liabilit", "breach", "damage", "nondisclosure", "nda", "comply", "compliance", "restrict", "penalt", "exclus", "waiting period", "reject", "indemnit", "terminat", "arbitrat", "default", "encumbrance", "forfeit", "vulnerab", "downtime", "infract", "injunct", "limitation", "risk", "error", "loss", "fail")

            used = set()
            fin_l, ops_l, rsk_l = list(), list(), list()
            for raw_s in sentences:
                s = clean_text(raw_s)
                if "ABSTRACT " in s:
                    s = s.split("ABSTRACT ").pop().strip()
                if "|" in s or len(s) < 25 or len(s) > 420 or s in used:
                    continue
                low = s.lower()
                if any(k in low for k in k_rsk) and len(rsk_l) < 5:
                    rsk_l.append(s)
                    used.add(s)
                elif any(k in low for k in k_ops) and len(ops_l) < 5:
                    ops_l.append(s)
                    used.add(s)
                elif any(k in low for k in k_fin) and len(fin_l) < 5:
                    fin_l.append(s)
                    used.add(s)

            if not fin_l and not ops_l and not rsk_l:
                for raw_s in sentences:
                    s = clean_text(raw_s)
                    if "|" not in s and 25 <= len(s) <= 420 and s not in used:
                        fin_l.append(s)
                        used.add(s)
                        if len(fin_l) == 5:
                            break

            st.session_state.fin = fin_l
            st.session_state.ops = ops_l
            st.session_state.rsk = rsk_l
            st.session_state.active_fn = uploaded_file.name
            st.success(f"Successfully analyzed: {uploaded_file.name}")
        else:
            st.warning("No readable text discovered in file contents.")
            st.session_state.active_fn = None

    if st.session_state.active_fn:
        st.subheader("📋 Executive Intelligence Summary")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### Key Metrics & Figures")
            for i in st.session_state.fin:
                st.markdown(f"<div class='metric-box'><b>[METRIC]</b> {i}</div>", unsafe_allow_html=True)
            st.markdown("#### Key Directives & Actions")
            for i in st.session_state.ops:
                st.markdown(f"<div class='metric-box'><b>[DIRECTIVE]</b> {i}</div>", unsafe_allow_html=True)
        with c2:
            st.markdown("#### Critical Risks & Compliance")
            for i in st.session_state.rsk:
                st.markdown(f"<div class='risk-box'><b>[CRITICAL RISK]</b> {i}</div>", unsafe_allow_html=True)

        st.bar_chart(pd.DataFrame({"Metrics": list(("Metrics", "Directives", "Risks")), "Count": list((len(st.session_state.fin), len(st.session_state.ops), len(st.session_state.rsk)))}), x="Metrics", y="Count", use_container_width=True)
        st.markdown("---")

        st.subheader("📥 Export Intelligence Report Hub")
        fmt = st.selectbox("Select Export Format Preference:", list(("Portable Document Format (.pdf)", "Microsoft Word (.docx)", "Plain Text Document (.txt)")))
        ext_m = "pdf" if "pdf" in fmt else "docx" if "docx" in fmt else "txt"
        safe_name = uploaded_file.name.replace(".", "_")
