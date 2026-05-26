import os
from typing import Optional

from anthropic import Anthropic

from schema import Candidate

DEFAULT_MODEL = "claude-haiku-4-5-20251001"

SYSTEM_PROMPT = (
    "You extract structured information from resumes. "
    "Always call the record_candidate_profile tool with the parsed fields. "
    "Use null for fields not present in the resume. Do not invent information. "
    "Order experience entries from most recent to oldest. "
    "For experience start_date and end_date use 'YYYY-MM' or 'YYYY' (whichever the resume provides). "
    "Use the literal string 'Present' for ongoing roles. "
    "Leave total_years_experience null; it is computed downstream. "
    "For education, set is_minor=true on entries that represent a minor (not a primary degree). "
    "For experience, set is_professional=true for paid employment, internships, freelance, and "
    "consulting roles; set is_professional=false for student clubs, student government, "
    "fraternity/sorority leadership, unpaid extracurriculars, and similar non-employment activities. "
    "Keep the summary to at most 15 words: a single concise phrase capturing the candidate's "
    "current role and core expertise. Do not write a paragraph. "
    "For list fields (skills, education, experience) you MUST return native JSON arrays, "
    "not strings. Never serialize an array to a string."
)

TOOL_NAME = "record_candidate_profile"


class ClaudeExtractor:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        self.client = Anthropic(api_key=api_key or os.environ["ANTHROPIC_API_KEY"])
        self.model = model or os.environ.get("ANTHROPIC_MODEL") or DEFAULT_MODEL

    def extract_candidate_profile(self, resume_text: str) -> Candidate:
        tool = {
            "name": TOOL_NAME,
            "description": "Record the structured candidate profile extracted from a resume.",
            "input_schema": Candidate.model_json_schema(),
        }
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=[tool],
            tool_choice={"type": "tool", "name": TOOL_NAME},
            messages=[{"role": "user", "content": resume_text}],
        )
        for block in response.content:
            if block.type == "tool_use" and block.name == TOOL_NAME:
                return Candidate.model_validate(block.input)
        raise RuntimeError("Claude did not return the expected tool_use block.")
