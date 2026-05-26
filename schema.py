import json
from typing import Any, List, Optional

from json_repair import repair_json
from pydantic import BaseModel, Field, field_validator


def _parse_list_string(v: str) -> Optional[list]:
    try:
        parsed = json.loads(v)
    except json.JSONDecodeError:
        parsed = repair_json(v, return_objects=True)
    return parsed if isinstance(parsed, list) else None


class Education(BaseModel):
    institution: Optional[str] = None
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    is_minor: Optional[bool] = None


class Experience(BaseModel):
    company: Optional[str] = None
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None
    is_professional: Optional[bool] = None


class Candidate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    total_years_experience: Optional[float] = None
    skills: List[str] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    experience: List[Experience] = Field(default_factory=list)

    @field_validator("skills", mode="before")
    @classmethod
    def _coerce_skills(cls, v: Any) -> Any:
        # LLMs occasionally serialize list fields to (possibly malformed) strings. Try strict
        # JSON, then json-repair; final fallback is a brackets/quotes/comma split.
        if isinstance(v, list) or v is None:
            return v
        if isinstance(v, str):
            parsed = _parse_list_string(v)
            if parsed is not None:
                return parsed
            inner = v.strip().lstrip("[").rstrip("]")
            items = [s.strip().strip('"').strip("'").strip() for s in inner.split(",")]
            return [s for s in items if s]
        return v

    @field_validator("education", "experience", mode="before")
    @classmethod
    def _coerce_object_list(cls, v: Any) -> Any:
        # Nested-object lists need real JSON structure; fall back to json-repair for LLM
        # output that is "almost JSON" (unescaped quotes, missing commas, truncation, etc.).
        if isinstance(v, str):
            parsed = _parse_list_string(v)
            if parsed is None:
                raise ValueError(
                    f"List field returned as a string that could not be parsed or repaired "
                    f"(first 120 chars: {v[:120]!r})"
                )
            return parsed
        return v
