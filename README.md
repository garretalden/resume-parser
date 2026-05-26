# Resume Parser

A small Streamlit app that turns a PDF resume into structured candidate data using an LLM, with a one-click CSV export.

## What it does

1. You upload a PDF resume.
2. `pypdf` extracts the raw text.
3. The text is sent to an LLM (Claude by default) via a tool-use call whose input schema is derived from a Pydantic model.
4. The response is validated into a `Candidate` object with typed fields for name, contact info, summary, skills, education, and experience.
5. The parsed result is displayed in the UI and can be downloaded as a single-row CSV.

The LLM layer sits behind a small `ResumeExtractor` Protocol, so swapping in another provider (OpenAI, local model, etc.) is a single new file plus one line in `providers/__init__.py`.

## How to run locally

Requirements: Python 3.9+ and an Anthropic API key.

```bash
git clone <this repo>
cd resume-parser

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

cp .env.example .env
# then open .env and paste your real ANTHROPIC_API_KEY

.venv/bin/streamlit run app.py
```

The app opens at `http://localhost:8501`. Use the sidebar dropdown to pick "Fast/cheap extraction" (Haiku) or "Higher-quality extraction" (Sonnet).

### Trying it without uploading personal resumes

The `tests/` folder contains four synthetic PDF resumes (Standard Engineer, Recent Graduate, Dual Degree + Minor, Career Changer) with fabricated names, RFC-2606 `.test` emails, and made-up phone numbers. Drag them into the Streamlit uploader for a no-risk demo, or run the end-to-end eval:

```bash
.venv/bin/python tests/eval_extraction.py
```

The eval makes one LLM call per resume (under one cent total on Haiku) and asserts the extracted fields against expected values. See `tests/README.md` for what each resume exercises.

### Configuration

Environment variables, all read from `.env`:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | yes | — | Anthropic API key |
| `ANTHROPIC_MODEL` | no | `claude-haiku-4-5-20251001` | Model used by the "Fast/cheap" tier |
| `LLM_PROVIDER` | no | `claude` | Which provider implementation to load |

## Example input/output

**Input** (text extracted from a PDF resume):

```
Jane Smith
jane.smith@example.com  |  (415) 555-0142  |  San Francisco, CA

SUMMARY
Senior backend engineer with 8 years of experience building distributed systems.

SKILLS
Python, Go, PostgreSQL, Kubernetes, AWS, gRPC

EXPERIENCE
Acme Corp - Staff Engineer (2021 - Present)
  Led migration from monolith to microservices, reducing p99 latency by 40%.
Globex - Senior Engineer (2017 - 2021)
  Built the data ingestion platform handling 2B events per day.

EDUCATION
University of California, Berkeley - B.S. Computer Science (2013 - 2017)
```

**Output** (Pydantic `Candidate.model_dump()`):

```json
{
  "name": "Jane Smith",
  "email": "jane.smith@example.com",
  "phone": "(415) 555-0142",
  "location": "San Francisco, CA",
  "summary": "Senior backend engineer with 8 years of experience building distributed systems.",
  "skills": ["Python", "Go", "PostgreSQL", "Kubernetes", "AWS", "gRPC"],
  "experience": [
    {
      "company": "Acme Corp",
      "title": "Staff Engineer",
      "start_date": "2021",
      "end_date": "Present",
      "description": "Led migration from monolith to microservices, reducing p99 latency by 40%."
    },
    {
      "company": "Globex",
      "title": "Senior Engineer",
      "start_date": "2017",
      "end_date": "2021",
      "description": "Built the data ingestion platform handling 2B events per day."
    }
  ],
  "education": [
    {
      "institution": "University of California, Berkeley",
      "degree": "B.S.",
      "field_of_study": "Computer Science",
      "start_year": 2013,
      "end_year": 2017
    }
  ]
}
```

The CSV export flattens list fields into delimited strings so the result fits in a single row.

## Tech stack

- **Python 3.9+**
- **Streamlit** — UI and file upload
- **pypdf** — PDF text extraction
- **Pydantic v2** — schema definition and validation
- **pandas** — CSV serialization
- **Anthropic SDK** — Claude API client (tool-use mode for structured output)
- **python-dotenv** — environment variable loading

## Limitations

- **Scanned/image-only PDFs are not supported.** `pypdf` extracts embedded text only; there is no OCR step.
- **One file at a time.** No batch upload or queueing.
- **English-centric.** The system prompt and field names assume English-language resumes.
- **No persistence.** Each session is in-memory; closing the tab discards the result.
- **LLM non-determinism.** The same resume may produce slightly different outputs across runs. A defensive Pydantic validator handles one specific quirk (lists occasionally returned as JSON-encoded strings), but field values themselves are model-dependent.
- **Cost is per-request.** Every upload makes a paid API call. There is no caching by content hash.

## Privacy note

When you upload a resume, its extracted text is sent to the configured LLM provider (Anthropic by default) for parsing. Treat any resume you upload as data shared with that third party, subject to their terms and retention policies.

The app does not store, log, or transmit anything else. Files are processed in memory and discarded when the Streamlit session ends. Your API key lives in `.env`, which is listed in `.gitignore` and never sent over the network except as the `Authorization` header to the LLM provider.

If you are processing real candidate data, review your provider's data-handling terms (e.g., Anthropic's commercial terms cover whether prompt content is used for training) and consider whether you need a Zero Data Retention agreement.

## Future improvements

- **OCR fallback** for scanned PDFs (e.g., Tesseract or a vision model).
- **Batch upload** with concurrent extraction and a multi-row CSV.
- **Content-hash caching** so re-uploading the same resume is free.
- **Second provider implementation** (OpenAI structured outputs) to demonstrate the Protocol's pluggability.
- **Configurable schema** so users can add or remove candidate fields without editing source code.
- **Evaluation harness** with a labeled resume set to track extraction accuracy across model upgrades.
- **Persistence**, e.g., a SQLite-backed candidate database with search and de-duplication.
- **Dockerfile and one-click deploy** (Streamlit Community Cloud or Fly.io).
