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
