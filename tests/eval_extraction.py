"""Basic end-to-end evaluation against the synthetic resumes.

Requires `ANTHROPIC_API_KEY` in `.env`. Each resume makes one LLM call.

Run from project root:
    .venv/bin/python tests/eval_extraction.py
"""

import logging
import sys
from pathlib import Path

# Silence Streamlit's "no ScriptRunContext" warnings emitted when importing app.py
# outside of `streamlit run`.
logging.getLogger("streamlit").setLevel(logging.ERROR)

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from app import _candidate_row
from parser import extract_text
from providers import extract_candidate_profile

TESTS_DIR = Path(__file__).parent


def _check(label: str, actual, expected) -> bool:
    if isinstance(expected, dict) and "contains" in expected:
        ok = actual is not None and all(t.lower() in str(actual).lower() for t in expected["contains"])
        detail = f"got={actual!r}; expected to contain {expected['contains']}"
    elif isinstance(expected, dict) and "not_contains" in expected:
        ok = actual is not None and not any(t.lower() in str(actual).lower() for t in expected["not_contains"])
        detail = f"got={actual!r}; expected NOT to contain {expected['not_contains']}"
    elif isinstance(expected, dict) and "range" in expected:
        lo, hi = expected["range"]
        ok = actual is not None and lo <= actual <= hi
        detail = f"got={actual}; expected in [{lo}, {hi}]"
    else:
        ok = actual == expected
        detail = f"got={actual!r}; expected={expected!r}"
    status = "PASS" if ok else "FAIL"
    print(f"  [{status}] {label}" + ("" if ok else f" -- {detail}"))
    return ok


# Each entry: pdf filename -> dict of (Candidates-row-field -> expected).
# "contains" / "not_contains" / "range" supported for fuzzy assertions.
EXPECTATIONS = {
    "01_standard_engineer.pdf": {
        "last_name": "Carter",
        "first_name": "Alex",
        "email": "alex.carter@samplemail.test",
        "phone": "512-555-1032",
        "current_company": "Datapipe Industries",
        "current_title": {"contains": ["Staff", "Engineer"]},
        # Degree type should be normalized (no dots): B.S. -> BS
        "degree_type": "BS",
        "degree_field": {"contains": ["Computer Science"]},
        "year_of_attainment": 2017,
        "total_years_experience": {"range": [7.5, 10.0]},
    },
    "02_recent_graduate.pdf": {
        "last_name": "Morgan",
        "first_name": "Riley",
        "email": "riley.morgan@samplemail.test",
        "phone": "650-555-7821",
        "current_company": "Quantum Labs",
        "current_title": {"contains": ["Intern"]},
        "degree_type": "BS",
        "degree_field": {"contains": ["Computer Science"]},
        "year_of_attainment": 2024,
        "total_years_experience": {"range": [0.2, 0.6]},
    },
    "03_dual_degree_with_minor.pdf": {
        "last_name": "Lee",
        "first_name": "Jordan",
        "email": "jordan.lee@samplemail.test",
        "phone": "312-555-4419",
        "current_company": "Meridian Capital",
        "degree_type": "BA",
        "degree_field": {"contains": ["Mathematics", "Computer Science"]},
        # Economics is a minor; should be excluded:
        "_also_degree_field": {"not_contains": ["Economics"]},
        "year_of_attainment": 2019,
        "total_years_experience": {"range": [6.0, 8.0]},
    },
    "04_career_changer.pdf": {
        "last_name": "Patel",
        "first_name": "Sam",
        "email": "sam.patel@samplemail.test",
        "phone": "212-555-9931",
        "current_company": "Apex Retail",
        "degree_type": {"contains": ["MBA"]},
        "degree_field": {"contains": ["Marketing"]},
        "year_of_attainment": 2010,
        # Sam has 4 stints; Apex advisory overlaps Vertex and should be merged out:
        "total_years_experience": {"range": [14.0, 17.5]},
    },
}


def main() -> int:
    total_failures = 0
    total_checks = 0

    for pdf_name, checks in EXPECTATIONS.items():
        print(f"\n=== {pdf_name} ===")
        text = extract_text((TESTS_DIR / pdf_name).read_bytes())
        candidate = extract_candidate_profile(text)
        row = _candidate_row("c-eval", candidate, pdf_name)

        for label, expected in checks.items():
            field = "degree_field" if label.startswith("_also_") else label
            actual = row.get(field) if field in row else getattr(candidate, field, None)
            total_checks += 1
            if not _check(label, actual, expected):
                total_failures += 1

    print("\n" + "=" * 50)
    result = "PASS" if total_failures == 0 else "FAIL"
    print(f"{result}  {total_checks - total_failures}/{total_checks} checks across {len(EXPECTATIONS)} resumes")
    return 0 if total_failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
