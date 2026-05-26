from typing import Protocol

from schema import Candidate


class ResumeExtractor(Protocol):
    model: str

    def extract_candidate_profile(self, resume_text: str) -> Candidate: ...
