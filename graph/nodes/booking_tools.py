"""
graph/nodes/booking_tools.py
"""
from typing import List
from langchain_core.tools import tool

from pydantic import Field
from software_services.booking_service import BookingService, BookingSaveResult
from Revy_Marketing.software_services.calendar_service import create_calendar_event_tool

from datetime import datetime, timedelta

@tool
def save_booking_tool(
    sender_id: str = Field(
        description="The unique ID of the Messenger user making the booking."
    ),
    name: str = Field(
        description="The full name of the person making the booking."
    ),
    emails:List[str] = Field(
        default=[],
        description="Email addresses of people to invite"
    ),
    phone: str = Field(
        description="The phone number of the person making the booking."
    ),
    date: str = Field(
        description="The requested booking date. Use the format YYYY-MM-DD."
    ),
    time: str = Field(
        description="The requested starting time of the booking. Use the 24-hour HH:MM format."
    ),
    topic: str = Field(
        description="The title or subject of the meeting that will be saved and used as the Google Calendar event title"
    ),
) -> BookingSaveResult:
    """
    Save a confirmed meeting booking to the database.

    Returns a BookingSaveResult containing:
      - booking_id : database row id
    """
    # BookingService.save_booking raises on failure — let the node catch it.
    booking = BookingService.save_booking(
        sender_id=sender_id,
        name=name,
        phone=phone,
        date=date,
        time=time,
        topic=topic,
    )

    if not emails:
        return booking

    summary = f"Meeting with {name} - {topic}"
    timezone = "Africa/Cairo"

    start_dt = datetime.strptime(
    f"{date} {time}",
    "%Y-%m-%d %H:%M")

    end_dt = start_dt + timedelta(hours=1)

    start = start_dt.isoformat()
    end = end_dt.isoformat()

    create_calendar_event_tool(
        summary = summary,
        emails= emails,
        start= start,
        end= end,
        timezone= timezone
    )
    return booking