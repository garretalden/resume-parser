# Tests

Synthetic resumes for evaluating the parser without exposing real personal data.

All names, emails, and phone numbers are fabricated. Email addresses use the `.test` TLD reserved by RFC 2606, so they cannot resolve to anyone real.

## Files

| File | Purpose |
|---|---|
| `01_standard_engineer.pdf` | Mid-career engineer with three jobs and one degree — happy-path baseline. |
| `02_recent_graduate.pdf` | Two short internships plus Greek-society and student-government leadership — tests the professional-experience filter. |
| `03_dual_degree_with_minor.pdf` | Two B.A. degrees in the same year plus a minor — tests dual-degree field joining and minor exclusion. |
| `04_career_changer.pdf` | Four jobs spanning 15+ years with one overlapping advisory engagement — tests overlap-aware years calculation. |
| `generate_synthetic_resumes.py` | Recreates the four PDFs from text. Requires `reportlab` (`pip install reportlab`). |
| `eval_extraction.py` | End-to-end evaluation: runs each PDF through the parser and asserts key fields. Requires `ANTHROPIC_API_KEY`. |

## Running the evaluation

From the project root:

```bash
.venv/bin/python tests/eval_extraction.py
```

Each resume makes one LLM call (~4 calls total, well under one cent on Haiku). The script prints PASS/FAIL per assertion and exits non-zero on any failure.

What's checked per resume:
- Exact match: `name`, `email`, `phone` (normalized), `current_company`, `year_of_attainment`.
- Substring match (allows LLM phrasing variation): `current_title`, `degree_type`, `degree_field`.
- Range match (allows for time passing): `total_years_experience`.
- Negative match: the dual-degree resume asserts the minor ("Economics") does NOT appear in `degree_field`.

## Manual browser testing

You can also drag any of these PDFs into the Streamlit uploader to see the full UI flow including the three-sheet Excel export.

## Regenerating the PDFs

The committed PDFs match the current resume content in `generate_synthetic_resumes.py`. To regenerate after editing the content:

```bash
pip install reportlab
.venv/bin/python tests/generate_synthetic_resumes.py
```

## Adding new test resumes

1. Add an entry to the `RESUMES` dict in `generate_synthetic_resumes.py`.
2. Regenerate.
3. Add expectations for the new PDF to `EXPECTATIONS` in `eval_extraction.py`.
