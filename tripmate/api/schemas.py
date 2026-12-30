"""Pydantic request schemas for the Yatra Saathi API."""

from pydantic import BaseModel, Field


class TravelRequest(BaseModel):
    """Payload for starting a new travel-planning workflow."""

    message: str
    thread_id: str | None = None


class ApprovalRequest(BaseModel):
    """Payload for approving or rejecting a paused draft itinerary."""

    thread_id: str = Field(min_length=1)
    approved: bool
    feedback: str = ""
