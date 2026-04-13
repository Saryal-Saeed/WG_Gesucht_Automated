"""
SQLAlchemy models for WG-Gesucht auto-apply tool.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    pass


class Listing(Base):
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    wg_id = Column(String(64), unique=True, nullable=False, index=True)
    url = Column(Text, nullable=False)
    title = Column(Text, default="")
    district = Column(String(256), default="")
    price_warm = Column(Float, nullable=True)
    price_cold = Column(Float, nullable=True)
    size_sqm = Column(Float, nullable=True)
    available_from = Column(String(64), default="")
    furnished = Column(Boolean, default=False)
    description_raw = Column(Text, default="")
    discovered_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(32), default="new", index=True)
    # Status: new → scored → ready → sent → skipped → replied
    score = Column(Integer, default=0)
    score_reasons = Column(JSON, default=list)
    ai_hooks = Column(JSON, default=list)
    ai_tone = Column(String(32), default="")
    ai_language = Column(String(8), default="")

    # Relationships
    applications = relationship("Application", back_populates="listing", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "wg_id": self.wg_id,
            "url": self.url,
            "title": self.title,
            "district": self.district,
            "price_warm": self.price_warm,
            "price_cold": self.price_cold,
            "size_sqm": self.size_sqm,
            "available_from": self.available_from,
            "furnished": self.furnished,
            "description_raw": self.description_raw,
            "discovered_at": self.discovered_at.isoformat() if self.discovered_at else None,
            "status": self.status,
            "score": self.score,
            "score_reasons": self.score_reasons,
            "ai_hooks": self.ai_hooks,
            "ai_tone": self.ai_tone,
            "ai_language": self.ai_language,
        }


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)
    message_draft = Column(Text, default="")
    message_sent = Column(Text, default="")
    sent_at = Column(DateTime, nullable=True)
    response_received = Column(Boolean, default=False)
    response_at = Column(DateTime, nullable=True)
    notes = Column(Text, default="")

    listing = relationship("Listing", back_populates="applications")

    def to_dict(self):
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "message_draft": self.message_draft,
            "message_sent": self.message_sent,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "response_received": self.response_received,
            "response_at": self.response_at.isoformat() if self.response_at else None,
            "notes": self.notes,
            "listing": self.listing.to_dict() if self.listing else None,
        }


class UserProfile(Base):
    __tablename__ = "user_profile"

    id = Column(Integer, primary_key=True, default=1)
    name = Column(String(256), default="")
    age = Column(Integer, nullable=True)
    occupation = Column(String(256), default="")
    about_me = Column(Text, default="")
    hobbies = Column(Text, default="")
    lifestyle = Column(Text, default="")
    languages = Column(Text, default="")
    move_in_date = Column(String(64), default="")
    budget_min = Column(Integer, default=0)
    budget_max = Column(Integer, default=1000)
    has_schufa = Column(Boolean, default=False)
    has_income_proof = Column(Boolean, default=False)
    has_id = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "occupation": self.occupation,
            "about_me": self.about_me,
            "hobbies": self.hobbies,
            "lifestyle": self.lifestyle,
            "languages": self.languages,
            "move_in_date": self.move_in_date,
            "budget_min": self.budget_min,
            "budget_max": self.budget_max,
            "has_schufa": self.has_schufa,
            "has_income_proof": self.has_income_proof,
            "has_id": self.has_id,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SearchConfig(Base):
    __tablename__ = "search_config"

    id = Column(Integer, primary_key=True, default=1)
    cities = Column(JSON, default=lambda: ["berlin"])
    districts = Column(JSON, default=list)
    price_min = Column(Integer, default=0)
    price_max = Column(Integer, default=900)
    size_min = Column(Integer, default=10)
    furnished_only = Column(Boolean, default=False)
    auto_send_above = Column(Integer, default=85)
    skip_below = Column(Integer, default=65)
    poll_interval_minutes = Column(Integer, default=5)
    language_mode = Column(String(8), default="auto")  # "auto" | "de" | "en"

    def to_dict(self):
        return {
            "id": self.id,
            "cities": self.cities,
            "districts": self.districts,
            "price_min": self.price_min,
            "price_max": self.price_max,
            "size_min": self.size_min,
            "furnished_only": self.furnished_only,
            "auto_send_above": self.auto_send_above,
            "skip_below": self.skip_below,
            "poll_interval_minutes": self.poll_interval_minutes,
            "language_mode": self.language_mode,
        }
