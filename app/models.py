from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

def get_utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class Appointment(Base):
    __tablename__ = "appointments"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_name: Mapped[str] = mapped_column(String, nullable=False)
    client_phone: Mapped[str] = mapped_column(String, index=True, nullable=False)
    appointment_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String, default="pending", nullable=False) # pending, confirmed, cancelled
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=get_utc_now_naive, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=get_utc_now_naive, onupdate=get_utc_now_naive, nullable=False)

class ConversationState(Base):
    __tablename__ = "conversation_states"
    
    client_phone: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    state: Mapped[str] = mapped_column(String, default="bot", nullable=False) # bot, human_handoff
    last_interaction: Mapped[datetime] = mapped_column(DateTime, default=get_utc_now_naive, onupdate=get_utc_now_naive, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=get_utc_now_naive, nullable=False)

class MessageLog(Base):
    __tablename__ = "message_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_phone: Mapped[str] = mapped_column(String, index=True, nullable=False)
    direction: Mapped[str] = mapped_column(String, nullable=False) # inbound, outbound
    message_body: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=get_utc_now_naive, nullable=False)
