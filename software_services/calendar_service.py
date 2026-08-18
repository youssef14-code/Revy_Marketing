from typing import List

from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/calendar"]


def get_calendar_service():
    """
    Load OAuth credentials and create the Google Calendar service.

    credentials.json must contain the OAuth credentials for the
    Google account whose calendar you want to use.
    """

    creds = Credentials.from_authorized_user_file(
        "credentials.json",
        SCOPES
    )

    return build(
        "calendar",
        "v3",
        credentials=creds
    )


class CalendarEventInput(BaseModel):
    summary: str = Field(
        description="Title of the calendar event"
    )

    emails: List[str] = Field(
        description="Email addresses of people to invite"
    )

    start: str = Field(
        description="Start time in ISO 8601 format, e.g. 2026-08-15T14:00:00"
    )

    end: str = Field(
        description="End time in ISO 8601 format, e.g. 2026-08-15T15:00:00"
    )

    timezone: str = Field(
        default="UTC",
        description="Timezone of the event, e.g. UTC or Africa/Cairo"
    )


def create_google_calendar_event(
    summary: str,
    emails: List[str],
    start: str,
    end: str,
    timezone: str = "UTC"
):
    """
    Creates a Google Calendar event and invites
    the provided email addresses.
    """

    service = get_calendar_service()

    # Convert emails into Google Calendar attendees
    attendees = [
        {"email": email}
        for email in emails
    ]

    event_body = {
        "summary": summary,

        "start": {
            "dateTime": start,
            "timeZone": timezone,
        },

        "end": {
            "dateTime": end,
            "timeZone": timezone,
        },

        "attendees": attendees,
    }

    created_event = (
        service.events()
        .insert(
            calendarId="primary",
            body=event_body,
            sendUpdates="all"
        )
        .execute()
    )

    return {
        "success": True,
        "event_id": created_event.get("id"),
        "event_link": created_event.get("htmlLink"),
        "summary": created_event.get("summary"),
        "attendees": emails,
    }


create_calendar_event_tool = StructuredTool.from_function(
    func=create_google_calendar_event,
    name="create_google_calendar_event",
    description=(
        "Create a Google Calendar event and invite people by email. "
        "Requires a summary, attendee email addresses, "
        "start time, end time 1 hour after the start time, and optionally a timezone but egypt's timezone is the most common."
    ),
    args_schema=CalendarEventInput,
)