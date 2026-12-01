"""Request and response schemas for company-scoped knowledge questions."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.persistence import StrictModel


class ConversationTurn(StrictModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=3000)


class CompanyQuestionRequest(StrictModel):
    question: str = Field(min_length=2, max_length=1200)
    conversation: list[ConversationTurn] = Field(default_factory=list, max_length=8)

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("Question must contain at least two non-space characters")
        return normalized


class CompanyAnswerReference(StrictModel):
    id: str
    kind: str
    title: str
    date: str | None = None
    snapshot_version: int | None = None
    url: str | None = None
    excerpt: str | None = None
    historical: bool = False
    related_source_ids: list[str] = Field(default_factory=list)
    event_date: str | None = None
    captured_at: str | None = None


class CompanyAnswerPoint(StrictModel):
    text: str
    kind: Literal["observation", "interpretation", "limitation"]
    reference_ids: list[str] = Field(default_factory=list)
    event_date: str | None = None
    captured_at: str | None = None


class CompanyAnswerSection(StrictModel):
    heading: str
    points: list[CompanyAnswerPoint]


class CompanyQuestionResponse(StrictModel):
    company_id: UUID
    answer: str
    sections: list[CompanyAnswerSection] = Field(default_factory=list)
    summary_reference_ids: list[str] = Field(default_factory=list)
    question_intent: str = "specific_factual"
    context_characters: int = 0
    follow_up_questions: list[str]
    references: list[CompanyAnswerReference]
    retrieval_count: int
    analysis_status: Literal[
        "completed", "knowledge_unavailable", "provider_unavailable", "unverified"
    ]
    usage: dict[str, int | None] | None = None
    limitations: list[str]
