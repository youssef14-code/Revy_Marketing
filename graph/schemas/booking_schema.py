"""
graph/schemas/booking_schema.py
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class BookingLead(BaseModel):
    name:  Optional[str] = Field(None, description="Customer name")
    phone: Optional[str] = Field(None, description="Customer phone number")
    date:  Optional[str] = Field(None, description="Date/time required for the meeting")
    time:  Optional[str] = Field(None, description="Time required for the meeting")
    topic: Optional[str] = Field(None, description="Subject or reason for the meeting")


class BookingResponse(BaseModel):
    reply:          str         = Field(..., description="The reply that will be sent to the customer")
    summary:        str         = Field(..., description="Updated summary of the entire conversation")
    lead:           BookingLead = Field(..., description="Data collected so far")
    confirmed:      bool        = Field(False, description="True if the client explicitly confirms the booking")
    ready_to_save:  bool        = Field(False, description="True, all required fields are complete.")
    action: Literal["new", "reschedule", "info_only"] = Field(
        "new",
        description=(
            "new: A client booking a meeting for the first time or a separate additional booking. "
            "reschedule: A client with an existing booking who wants to change it (date/time/topic). "
            "info_only: A client simply asking about their existing booking without any intention of making a change."
        ),
    )