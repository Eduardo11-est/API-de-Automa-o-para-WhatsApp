import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

def normalize_phone_number(v: str) -> str:
    # Remove all non-digit characters except '+'
    cleaned = re.sub(r"[^\d+]", "", v)
    
    # If it starts with 'whatsapp:', extract the number part
    if cleaned.startswith("whatsapp:"):
        cleaned = cleaned.replace("whatsapp:", "")
        
    # Ensure it starts with '+'
    if not cleaned.startswith("+"):
        # Default to Brazil's country code if it looks like a local number without '+'
        # e.g. '11999999999' -> '+5511999999999'
        if len(cleaned) == 10 or len(cleaned) == 11:
            cleaned = "+55" + cleaned
        else:
            cleaned = "+" + cleaned
            
    return cleaned

class AppointmentBase(BaseModel):
    client_name: str = Field(..., min_length=2, max_length=100, examples=["João Silva"])
    client_phone: str = Field(..., examples=["+5511999999999"])
    appointment_datetime: datetime = Field(..., examples=["2026-06-25T14:30:00"])

    @field_validator("client_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_phone_number(v)

class AppointmentCreate(AppointmentBase):
    pass

class AppointmentUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|confirmed|cancelled)$")

class AppointmentResponse(AppointmentBase):
    id: int
    status: str
    reminder_sent: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ConversationStateResponse(BaseModel):
    client_phone: str
    state: str
    last_interaction: datetime

    model_config = ConfigDict(from_attributes=True)

class HandoffResolveRequest(BaseModel):
    client_phone: str

    @field_validator("client_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_phone_number(v)
