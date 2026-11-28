"""
Pydantic schemas for each boundary:
upload, model input, model output, tool contracts.

Code schemas and tool schemas are never sent to the model.
Only ModelIn, ModelOut and SummaryOut cross the model API; their field descriptions
are instructions to the model.
"""

from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, Field, FilePath, model_validator


# ── Code Schemas ─────────────────────────────────────────────────────────────
class Upload(BaseModel):
    """
    What the manager submits, plus fields Code fills in.
    Exactly one of transcript_file or audio_file is required.
    meeting_ref is the raw invite link,
    meeting_id is parsed from it,
    meeting_date comes from the calendar,
    transcript_text is the Whisper result for audio.
    """
    # Mandatory input: exactly one of the two
    transcript_file: FilePath | None # Text File field
    audio_file: FilePath | None

    # Resolved by the code
    meeting_ref: str
    meeting_id: str
    meeting_date: date
    attendees: list[str]
    transcript_text: str | None # Transcripted audio File

    @model_validator(mode="after")
    def exactly_one_source(self) -> Self:
        """Reject an upload with both a transcript file and an audio file, or with neither."""
        if (self.transcript_file is None) == (self.audio_file is None):
            raise ValueError("Provide exactly one of transcript_file or audio_file")
        return self


# ── Model Schemas ─────────────────────────────────────────────────────────────
class ModelIn(BaseModel):
    """
    What the model sees: the transcript and the attendee names.
    """
    transcript: str
    attendees: list[str]

class ModelOut(BaseModel):
    """
    One action item extracted from the transcript.
    date_phrase is copied as spoken.
    Priority defaults to medium.
    The confidence flags, date_phrase and confidence_reason are internal and never reach the final output.
    """
    task: str = Field(
        description="What the person agreed to do, as a short action phrase. One item per commitment."
    )
    owner_name: str = Field(
        description=(
            "The attendee who owns this task. Use the spelling from the attendee list when "
            "one clearly matches; otherwise write the name as spoken. Do not guess."
        )
    )
    date_phrase: str | None = Field(
        description=(
            "The due date exactly as spoken, for example 'next Friday'. Do not convert it "
            "to a date. Empty if no date was said."
        )
    )
    priority: Literal["high", "medium", "low"] = Field(
        default="medium",
        description="high, medium or low. Use medium unless the speakers clearly signal otherwise.",
    )
    date_confident: bool = Field(
        description="True if the due date is clear. False if it is vague, missing or contradicted."
    )
    priority_confident: bool = Field(
        description="True if the priority is clear from the transcript. False if you are guessing."
    )
    confidence_reason: str | None = Field(
        description=(
            "If either confidence flag is False, say why in one sentence. Empty otherwise. "
            "A retry reads this."
        )
    )
    waiting_on: str | None = Field(
        description="What this task waits for: a person, a decision or an event. Empty if nothing."
    )
    note: str | None = Field(
        description="Anything the manager must check before relying on this item. Empty if nothing."
    )

class SummaryOut(BaseModel):
    """
    Result of the separate summary node: one text field for the whole meeting.
    """
    summary_note: str = Field(
        description="A short plain-text summary of the meeting: main topics and decisions."
    )

# ── Tools Schemas ─────────────────────────────────────────────────────────────
class DateResolverIn(BaseModel):
    """
    Input to the date resolver tool.
    date_phrase is as spoken by the model.
    meeting_date comes from Code.
    """
    date_phrase: str | None
    meeting_date: date

class DateResolverOut(BaseModel):
    """
    Result of the date resolver.
    due_date is None for a vague or invalid phrase.
    note explains every assumption or refusal.
    """
    due_date: date | None
    note: str | None


class AttendeeMatchIn(BaseModel):
    """
    Input to the attendee matcher: the name proposed by the model and the attendee names from the calendar.
    """
    proposed_name: str
    attendees: list[str]


class AttendeeMatchOut(BaseModel):
    """
    Result of the attendee matcher.
    owner_name is "unassigned" when no match is clear, never None.
    note records why.
    """
    owner_name: str = "unassigned"
    note: str | None
    # match_status: Literal["matched", "unclear same-script", "unclear cross-script"]
    # Open: Code sets it with an if on similarity and script (threshold 0.8), not the tool.

class CalendarIn(BaseModel):
    """
    Input to the calendar lookup: the meeting id parsed from the link.
    """
    meeting_id: str

class CalendarOut(BaseModel):
    """
    Result of the calendar lookup: the meeting date and the attendee names.
    """
    meeting_date: date
    attendees: list[str]
