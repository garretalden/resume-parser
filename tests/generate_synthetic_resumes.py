"""Generate synthetic resume PDFs for evaluation.

All names, emails, phone numbers, and companies are fabricated. The `.test` TLD is
reserved by RFC 2606 so the email addresses cannot resolve to anyone real.

Run from project root:
    .venv/bin/python tests/generate_synthetic_resumes.py

Requires reportlab. The PDFs themselves are committed; rerun this only to regenerate.
"""

from pathlib import Path
from typing import List

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

OUTPUT_DIR = Path(__file__).parent


def _write_pdf(filename: str, lines: List[str]) -> Path:
    out = OUTPUT_DIR / filename
    c = canvas.Canvas(str(out), pagesize=letter)
    text = c.beginText(72, 740)
    text.setFont("Helvetica", 10.5)
    for line in lines:
        text.textLine(line)
    c.drawText(text)
    c.showPage()
    c.save()
    return out


STANDARD_ENGINEER = [
    "Alex Carter",
    "alex.carter@samplemail.test  |  (512) 555-1032  |  Austin, TX",
    "",
    "SUMMARY",
    "Backend engineer with 7+ years building APIs and distributed systems for SaaS companies.",
    "",
    "SKILLS",
    "Python, Go, PostgreSQL, Kafka, AWS, Terraform, Docker, gRPC",
    "",
    "EXPERIENCE",
    "Datapipe Industries - Staff Software Engineer (Mar 2021 - Present)",
    "  Led the rewrite of the event ingestion pipeline, cutting infrastructure cost by 35%.",
    "  Mentored 4 engineers and ran the on-call rotation across two regional teams.",
    "",
    "Nimbus Cloud - Senior Software Engineer (Jun 2018 - Feb 2021)",
    "  Owned the API gateway serving 1.2B requests per day at p99 latency under 80ms.",
    "  Designed and shipped the multi-region failover strategy.",
    "",
    "Tidal Analytics - Software Engineer (Jul 2017 - May 2018)",
    "  Built a real-time analytics dashboard used by 50+ enterprise clients.",
    "",
    "EDUCATION",
    "University of Texas at Austin - B.S. Computer Science (2013 - 2017)",
]


RECENT_GRADUATE = [
    "Riley Morgan",
    "riley.morgan@samplemail.test  |  650.555.7821  |  Palo Alto, CA",
    "",
    "SUMMARY",
    "New CS graduate with two software internships and campus leadership experience.",
    "",
    "SKILLS",
    "Python, TypeScript, React, Node.js, SQL, Git, Linux",
    "",
    "PROFESSIONAL EXPERIENCE",
    "Quantum Labs - Software Engineering Intern (Jun 2024 - Aug 2024)",
    "  Implemented a feature flag service in Go now used across three product teams.",
    "",
    "Heritage Bank - Engineering Intern (Jun 2023 - Aug 2023)",
    "  Refactored the loan origination workflow, reducing processing time by 40%.",
    "",
    "LEADERSHIP & EXTRACURRICULARS",
    "Sigma Nu - Chapter President (Aug 2023 - May 2024)",
    "  Led a chapter of 60 members; organized philanthropic and recruitment events.",
    "",
    "Stanford Student Government - Treasurer (Sep 2022 - May 2023)",
    "  Managed a $250k annual budget for student-run programs.",
    "",
    "EDUCATION",
    "Stanford University - B.S. Computer Science (2020 - 2024)",
]


DUAL_DEGREE_WITH_MINOR = [
    "Jordan Lee",
    "jordan.lee@samplemail.test  |  +1 (312) 555-4419  |  Chicago, IL",
    "",
    "SUMMARY",
    "Quantitative researcher with dual math and CS background and five years of buy-side experience.",
    "",
    "SKILLS",
    "Python, R, C++, Statistical Modeling, Stochastic Calculus, Time-Series Analysis",
    "",
    "EXPERIENCE",
    "Meridian Capital - Quantitative Researcher (Sep 2021 - Present)",
    "  Developed a mid-frequency equity strategy contributing roughly $40M annualized P&L.",
    "",
    "Helios Securities - Junior Quant Analyst (Jul 2019 - Aug 2021)",
    "  Backtested derivative pricing models on 20 years of options market data.",
    "",
    "EDUCATION",
    "University of Chicago - B.A. Mathematics (2015 - 2019)",
    "University of Chicago - B.A. Computer Science (2015 - 2019)",
    "University of Chicago - Minor in Economics (2015 - 2019)",
]


CAREER_CHANGER = [
    "Sam Patel",
    "sam.patel@samplemail.test  |  (212) 555-9931  |  New York, NY",
    "",
    "SUMMARY",
    "Marketing executive transitioning into data-driven product roles after 15+ years of leadership.",
    "",
    "SKILLS",
    "Marketing Analytics, Brand Strategy, SQL, Tableau, A/B Testing, Cross-Functional Leadership",
    "",
    "EXPERIENCE",
    "Apex Retail - VP of Growth Marketing (Mar 2018 - Present)",
    "  Scaled paid acquisition to $80M annual spend across 12 channels.",
    "",
    "Apex Retail (Advisory) - Marketing Consultant (Jun 2016 - Dec 2016)",
    "  Part-time advisory engagement while still at Vertex Media.",
    "",
    "Vertex Media - Director of Marketing (Jan 2014 - Feb 2018)",
    "  Built the in-house brand team from 2 to 18 people; launched 3 multi-million-dollar campaigns.",
    "",
    "Greenfield Consumer - Marketing Manager (May 2010 - Dec 2013)",
    "  Launched the company's first direct-to-consumer channel.",
    "",
    "EDUCATION",
    "Columbia University - MBA, Marketing (2008 - 2010)",
    "New York University - B.S. Business Administration (2004 - 2008)",
]


RESUMES = {
    "01_standard_engineer.pdf": STANDARD_ENGINEER,
    "02_recent_graduate.pdf": RECENT_GRADUATE,
    "03_dual_degree_with_minor.pdf": DUAL_DEGREE_WITH_MINOR,
    "04_career_changer.pdf": CAREER_CHANGER,
}


if __name__ == "__main__":
    for name, lines in RESUMES.items():
        path = _write_pdf(name, lines)
        print(f"wrote {path} ({path.stat().st_size} bytes)")
