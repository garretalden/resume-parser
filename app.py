import hashlib
import re
from datetime import date
from io import BytesIO
from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from parser import extract_text
from providers import active_model, active_provider_name, extract_candidate_profile
from schema import Candidate, Education, Experience

TIERS = {
    "Fast/cheap extraction": None,
    "Higher-quality extraction": "claude-sonnet-4-6",
}

CANDIDATES_COLUMNS = [
    "candidate_id", "last_name", "first_name", "email", "phone",
    "current_title", "current_company", "total_years_experience",
    "degree_type", "degree_field", "year_of_attainment",
    "summary", "resume_file",
]

SUMMARY_MAX_WORDS = 15
EXPERIENCE_COLUMNS = [
    "candidate_id", "candidate_name", "company", "title",
    "start_date", "end_date", "description",
]
WARNINGS_COLUMNS = ["resume_file", "level", "message"]


def _candidate_id(content: bytes) -> str:
    return "c-" + hashlib.sha256(content).hexdigest()[:8]


def _is_minor_entry(e: Education) -> bool:
    if e.is_minor is True:
        return True
    text = " ".join(filter(None, (e.degree, e.field_of_study))).lower()
    return "minor" in text


def _most_recent_education(education_list: List[Education]):
    primary = [e for e in education_list if not _is_minor_entry(e)]
    if not primary:
        return None, None, None

    def year_of(e: Education):
        return e.end_year or e.start_year

    years = [year_of(e) for e in primary if year_of(e) is not None]
    if years:
        max_year = max(years)
        same_year = [e for e in primary if year_of(e) == max_year]
    else:
        same_year = [primary[0]]
        max_year = None

    degree_type = same_year[0].degree
    degree_field = ", ".join(filter(None, (e.field_of_study for e in same_year))) or None
    return degree_type, degree_field, max_year


_EXTRACURRICULAR_MARKERS = (
    "fraternity", "sorority",
    "student government", "student council", "student union", "student body",
)
_GREEK_LETTERS = {
    "alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta",
    "iota", "kappa", "lambda", "mu", "nu", "xi", "omicron", "pi", "rho",
    "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega",
}


def _is_greek_society(name: Optional[str]) -> bool:
    # Catches bare Greek-letter society names (e.g., "Sigma Nu", "Pi Beta Phi")
    # that lack the explicit "fraternity"/"sorority" suffix.
    if not name:
        return False
    words = name.lower().replace("-", " ").split()
    return 2 <= len(words) <= 3 and all(w in _GREEK_LETTERS for w in words)


def _is_professional(e: Experience) -> bool:
    if e.is_professional is not None:
        return e.is_professional
    if _is_greek_society(e.company):
        return False
    text = " ".join(filter(None, (e.company, e.title, e.description))).lower()
    return not any(m in text for m in _EXTRACURRICULAR_MARKERS)


def _professional_experience(experience_list: List[Experience]) -> List[Experience]:
    return [e for e in experience_list if _is_professional(e)]


_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
_ONGOING_TOKENS = {"present", "current", "now", "ongoing"}


def _parse_year_month(s: Optional[str]) -> Optional[date]:
    """Parse free-form date strings to a date with day=1 when day is unspecified.

    Returns None for empty/ongoing/unparseable input — caller decides how to handle it.
    """
    if not s:
        return None
    s = s.strip()
    if s.lower() in _ONGOING_TOKENS:
        return None

    m = re.match(r"^(\d{4})(?:[-/](\d{1,2}))?(?:[-/](\d{1,2}))?$", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1))
        except ValueError:
            return None

    m = re.match(r"^([A-Za-z\.]+)\s+(\d{4})$", s)
    if m:
        mo = _MONTHS.get(m.group(1).lower().rstrip("."))
        if mo:
            return date(int(m.group(2)), mo, 1)

    m = re.match(r"^(\d{1,2})/(\d{4})$", s)
    if m:
        try:
            return date(int(m.group(2)), int(m.group(1)), 1)
        except ValueError:
            return None

    m = re.search(r"\b(\d{4})\b", s)
    if m:
        try:
            return date(int(m.group(1)), 1, 1)
        except ValueError:
            return None
    return None


def _compute_total_years(experience: List[Experience]) -> Optional[float]:
    intervals: List[Tuple[date, date]] = []
    for e in experience:
        start = _parse_year_month(e.start_date)
        if not start:
            continue
        end = _parse_year_month(e.end_date) or date.today()
        if end < start:
            continue
        intervals.append((start, end))

    if not intervals:
        return None

    intervals.sort()
    merged = [intervals[0]]
    for cur_start, cur_end in intervals[1:]:
        prev_start, prev_end = merged[-1]
        if cur_start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, cur_end))
        else:
            merged.append((cur_start, cur_end))

    total_days = sum((end - start).days for start, end in merged)
    return round(total_days / 365.25, 1)


def _normalize_phone(p: Optional[str]) -> Optional[str]:
    if not p:
        return p
    digits = re.sub(r"\D", "", p)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    return p  # unexpected shape; return original rather than mangling


_NAME_TITLE_RE = re.compile(r"^(Dr|Mr|Mrs|Ms|Prof|Sir|Dame)\.?\s+", re.IGNORECASE)
_NAME_SUFFIX_RE = re.compile(r"\s+(Jr|Sr|II|III|IV|Esq)\.?$", re.IGNORECASE)


def _split_name(name: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Return (last_name, first_name). Handles 'First Last', 'First Middle Last',
    'Last, First' comma form, common titles (Dr., Mr.) and suffixes (Jr., III)."""
    if not name:
        return None, None
    name = name.strip()
    if not name:
        return None, None

    if "," in name:
        last, first = [p.strip() for p in name.split(",", 1)]
        return (last or None), (first or None)

    name = _NAME_TITLE_RE.sub("", name)
    name = _NAME_SUFFIX_RE.sub("", name)

    tokens = name.split()
    if len(tokens) == 1:
        return None, tokens[0]
    return tokens[-1], " ".join(tokens[:-1])


def _normalize_degree_type(d: Optional[str]) -> Optional[str]:
    """Strip periods used in degree abbreviations: 'M.S.' -> 'MS', 'Ph.D.' -> 'PhD'."""
    if not d:
        return d
    cleaned = d.replace(".", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or None


def _condense_summary(summary: Optional[str], max_words: int = SUMMARY_MAX_WORDS) -> Optional[str]:
    if not summary:
        return summary
    words = summary.split()
    if len(words) <= max_words:
        return summary
    return " ".join(words[:max_words]) + "..."


def _candidate_row(candidate_id: str, cand: Candidate, resume_file: str) -> dict:
    professional = _professional_experience(cand.experience)
    current = professional[0] if professional else None
    degree_type, degree_field, year_of_attainment = _most_recent_education(cand.education)
    last_name, first_name = _split_name(cand.name)
    return {
        "candidate_id": candidate_id,
        "last_name": last_name,
        "first_name": first_name,
        "email": cand.email,
        "phone": _normalize_phone(cand.phone),
        "current_title": current.title if current else None,
        "current_company": current.company if current else None,
        "total_years_experience": _compute_total_years(professional),
        "degree_type": _normalize_degree_type(degree_type),
        "degree_field": degree_field,
        "year_of_attainment": year_of_attainment,
        "summary": _condense_summary(cand.summary),
        "resume_file": resume_file,
    }


def _experience_rows(candidate_id: str, cand: Candidate) -> List[dict]:
    return [
        {
            "candidate_id": candidate_id,
            "candidate_name": cand.name,
            "company": exp.company,
            "title": exp.title,
            "start_date": _parse_year_month(exp.start_date),
            "end_date": _parse_year_month(exp.end_date),
            "description": exp.description,
        }
        for exp in _professional_experience(cand.experience)
    ]


def _build_xlsx(candidates: Dict[str, dict], warnings: List[dict]) -> bytes:
    cand_rows: List[dict] = []
    exp_rows: List[dict] = []
    for entry in candidates.values():
        cid = entry["candidate_id"]
        cand: Candidate = entry["candidate"]
        cand_rows.append(_candidate_row(cid, cand, entry["resume_file"]))
        exp_rows.extend(_experience_rows(cid, cand))

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pd.DataFrame(cand_rows, columns=CANDIDATES_COLUMNS).to_excel(
            writer, sheet_name="Candidates", index=False
        )
        pd.DataFrame(exp_rows, columns=EXPERIENCE_COLUMNS).to_excel(
            writer, sheet_name="Experience", index=False
        )
        pd.DataFrame(warnings, columns=WARNINGS_COLUMNS).to_excel(
            writer, sheet_name="Parsing_Warnings", index=False
        )
    return buf.getvalue()


if "candidates" not in st.session_state:
    st.session_state.candidates = {}
if "warnings" not in st.session_state:
    st.session_state.warnings = []

st.set_page_config(page_title="Resume Parser", layout="wide")
st.title("Resume Parser")
st.caption("Upload one or more PDF resumes. Results accumulate across uploads and export as a single Excel workbook.")

with st.sidebar:
    st.subheader("LLM")
    st.write(f"**Provider:** {active_provider_name()}")
    tier = st.selectbox("Extraction tier", list(TIERS.keys()))
    selected_model = TIERS[tier]
    st.write(f"**Model:** `{active_model(selected_model)}`")
    st.caption("`Fast/cheap` uses `ANTHROPIC_MODEL` from `.env` (default: Haiku).")
    st.divider()

uploaded_files = st.file_uploader(
    "Resumes (PDF)",
    type=["pdf"],
    accept_multiple_files=True,
)

if uploaded_files:
    for f in uploaded_files:
        content = f.getvalue()
        cid = _candidate_id(content)
        if cid in st.session_state.candidates:
            continue

        with st.spinner(f"Processing {f.name}..."):
            try:
                text = extract_text(content)
            except Exception as e:
                st.session_state.warnings.append({
                    "resume_file": f.name,
                    "level": "error",
                    "message": f"PDF text extraction failed: {e}",
                })
                continue

            if not text:
                st.session_state.warnings.append({
                    "resume_file": f.name,
                    "level": "error",
                    "message": "No text could be extracted (scanned/image-only PDF?).",
                })
                continue

            try:
                cand = extract_candidate_profile(text, model=selected_model)
            except Exception as e:
                st.session_state.warnings.append({
                    "resume_file": f.name,
                    "level": "error",
                    "message": f"LLM extraction failed: {e}",
                })
                continue

            missing = [k for k in ("name", "email", "phone") if not getattr(cand, k)]
            if missing:
                st.session_state.warnings.append({
                    "resume_file": f.name,
                    "level": "warning",
                    "message": f"Missing fields: {', '.join(missing)}",
                })

            st.session_state.candidates[cid] = {
                "candidate_id": cid,
                "candidate": cand,
                "resume_file": f.name,
            }

# Counters render AFTER processing so the displayed counts reflect the current run.
with st.sidebar:
    st.write(f"Candidates in session: **{len(st.session_state.candidates)}**")
    st.write(f"Warnings: **{len(st.session_state.warnings)}**")
    if st.button("Clear all"):
        st.session_state.candidates = {}
        st.session_state.warnings = []
        st.rerun()

if st.session_state.candidates:
    st.subheader(f"Candidates ({len(st.session_state.candidates)})")
    summary_df = pd.DataFrame(
        [
            _candidate_row(e["candidate_id"], e["candidate"], e["resume_file"])
            for e in st.session_state.candidates.values()
        ],
        columns=CANDIDATES_COLUMNS,
    )
    st.dataframe(summary_df, use_container_width=True)

    for cid, entry in st.session_state.candidates.items():
        label = entry["candidate"].name or entry["resume_file"]
        with st.expander(f"{cid} — {label}"):
            st.json(entry["candidate"].model_dump())

    st.download_button(
        label="Download candidate_tracker_export.xlsx",
        data=_build_xlsx(st.session_state.candidates, st.session_state.warnings),
        file_name="candidate_tracker_export.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

if st.session_state.warnings:
    st.subheader("Parsing warnings")
    st.dataframe(
        pd.DataFrame(st.session_state.warnings, columns=WARNINGS_COLUMNS),
        use_container_width=True,
    )
