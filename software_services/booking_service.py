from pydantic import BaseModel

from models import Booking, db


class BookingSaveResult(BaseModel):
    booking_id: int


class BookingService:

    @staticmethod
    def save_booking(sender_id, name, phone, date, time, topic) -> BookingSaveResult:
        """
        Save a confirmed meeting booking to the database.
        Raises on failure — the caller (tool/node) is responsible for catching it.
        """
        try:
            booking = Booking(
                sender_id=sender_id,
                name=name,
                phone=phone,
                date=date,
                time=time,
                topic=topic,
            )
            db.session.add(booking)
            db.session.commit()
            return BookingSaveResult(booking_id=booking.id)
        except Exception:
            db.session.rollback()
            raise
    
    @staticmethod
    def get_latest_booking(sender_id: str):
     return (
        db.session.query(Booking)
        .filter_by(sender_id=sender_id)
        .order_by(Booking.created_at.desc())
        .first()
    )    

    @staticmethod
    def get_all_bookings():
     return Booking.query.order_by(Booking.created_at.desc()).all()
    