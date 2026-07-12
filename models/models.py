from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Admin(db.Model):
    __tablename__ = "admins"

    id         = db.Column(db.Integer, primary_key=True)
    username   = db.Column(db.String(80), unique=True, nullable=False)
    password   = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def check_password(self, raw_password: str) -> bool:
        return self.password == raw_password


class Service(db.Model):
    __tablename__ = "services"

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Client(db.Model):
    __tablename__ = "clients"

    id              = db.Column(db.Integer, primary_key=True)
    sender_id       = db.Column(db.String(120), unique=True, nullable=False, index=True)
    summary         = db.Column(db.Text, nullable=True)
    last_bot_reply  = db.Column(db.Text, nullable=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at      = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Booking(db.Model):
    __tablename__ = "bookings"

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(120), nullable=False)
    phone      = db.Column(db.String(50), nullable=False)
    date       = db.Column(db.String(120), nullable=False)
    time       = db.Column(db.String(50), nullable=False)
    topic      = db.Column(db.Text, nullable=False)
    sender_id  = db.Column(db.String(120), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
class AboutContent(db.Model):
    __tablename__ = "about_content"

    id         = db.Column(db.Integer, primary_key=True)
    title      = db.Column(db.String(150), nullable=False, default="Revy AI")
    about_text = db.Column(db.Text, nullable=False, default="")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)    