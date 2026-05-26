import os
from functools import lru_cache
from typing import Optional

from providers.base import ResumeExtractor
from schema import Candidate


@lru_cache(maxsize=4)
def _get_provider(model: Optional[str] = None) -> ResumeExtractor:
    name = os.environ.get("LLM_PROVIDER", "claude").lower()
    if name == "claude":
        from providers.claude import ClaudeExtractor

        return ClaudeExtractor(model=model)
    raise ValueError(f"Unknown LLM_PROVIDER: {name!r}")


def extract_candidate_profile(resume_text: str, model: Optional[str] = None) -> Candidate:
    return _get_provider(model).extract_candidate_profile(resume_text)


def active_provider_name() -> str:
    return os.environ.get("LLM_PROVIDER", "claude").lower()


def active_model(model: Optional[str] = None) -> str:
    return _get_provider(model).model
