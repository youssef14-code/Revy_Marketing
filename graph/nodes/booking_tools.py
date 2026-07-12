"""
graph/nodes/booking_tools.py
"""

from langchain_core.tools import tool

from software_services.booking_service import BookingService, BookingSaveResult


@tool
def save_booking_tool(
    sender_id: str,
    name: str,
    phone: str,
    date: str,
    time: str,
    topic: str,
) -> BookingSaveResult:
    """
    Save a confirmed meeting booking to the database.

    Returns a BookingSaveResult containing:
      - booking_id : database row id
    """
    # BookingService.save_booking raises on failure — let the node catch it.
    return BookingService.save_booking(
        sender_id=sender_id,
        name=name,
        phone=phone,
        date=date,
        time=time,
        topic=topic,
    )