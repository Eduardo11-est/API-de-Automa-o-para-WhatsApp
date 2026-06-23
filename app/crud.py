from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app import models, schemas

def get_utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

# --- Appointment CRUD ---

async def create_appointment(db: AsyncSession, appointment: schemas.AppointmentCreate) -> models.Appointment:
    db_appointment = models.Appointment(
        client_name=appointment.client_name,
        client_phone=appointment.client_phone,
        appointment_datetime=appointment.appointment_datetime,
        status="pending"
    )
    db.add(db_appointment)
    await db.flush() # Para carregar o ID gerado antes de commitar
    return db_appointment

async def get_appointment(db: AsyncSession, appointment_id: int) -> Optional[models.Appointment]:
    result = await db.execute(
        select(models.Appointment).where(models.Appointment.id == appointment_id)
    )
    return result.scalar_one_or_none()

async def get_appointments(db: AsyncSession, skip: int = 0, limit: int = 100) -> Sequence[models.Appointment]:
    result = await db.execute(
        select(models.Appointment)
        .order_by(models.Appointment.appointment_datetime.asc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()

async def get_latest_pending_appointment(db: AsyncSession, client_phone: str) -> Optional[models.Appointment]:
    # Busca o agendamento mais recente com status "pending" para aquele telefone
    result = await db.execute(
        select(models.Appointment)
        .where(
            models.Appointment.client_phone == client_phone,
            models.Appointment.status == "pending"
        )
        .order_by(models.Appointment.appointment_datetime.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()

async def update_appointment_status(db: AsyncSession, appointment_id: int, status: str) -> Optional[models.Appointment]:
    db_appointment = await get_appointment(db, appointment_id)
    if db_appointment:
        db_appointment.status = status
        db_appointment.updated_at = get_utc_now_naive()
        await db.flush()
    return db_appointment


# --- Conversation State CRUD ---

async def get_conversation_state(db: AsyncSession, client_phone: str) -> models.ConversationState:
    result = await db.execute(
        select(models.ConversationState).where(models.ConversationState.client_phone == client_phone)
    )
    state = result.scalar_one_or_none()
    
    # Se não existir, cria o estado inicial como "bot"
    if not state:
        state = models.ConversationState(
            client_phone=client_phone,
            state="bot",
            last_interaction=get_utc_now_naive()
        )
        db.add(state)
        await db.flush()
    return state

async def update_conversation_state(db: AsyncSession, client_phone: str, state: str) -> models.ConversationState:
    # Garante que o estado exista
    db_state = await get_conversation_state(db, client_phone)
    db_state.state = state
    db_state.last_interaction = get_utc_now_naive()
    await db.flush()
    return db_state


# --- Message Log CRUD ---

async def create_message_log(db: AsyncSession, client_phone: str, direction: str, message_body: str) -> models.MessageLog:
    db_log = models.MessageLog(
        client_phone=client_phone,
        direction=direction,
        message_body=message_body,
        timestamp=get_utc_now_naive()
    )
    db.add(db_log)
    await db.flush()
    return db_log

# --- Reminder Queries ---

async def get_unconfirmed_appointments_for_reminder(db: AsyncSession, hours_ahead: int = 24) -> Sequence[models.Appointment]:
    # Retorna agendamentos pendentes que ocorrem nas próximas N horas e que ainda não receberam lembrete
    now = get_utc_now_naive()
    target_time = now + timedelta(hours=hours_ahead)
    
    result = await db.execute(
        select(models.Appointment)
        .where(
            models.Appointment.status == "pending",
            models.Appointment.reminder_sent == False,
            models.Appointment.appointment_datetime <= target_time,
            models.Appointment.appointment_datetime > now
        )
    )
    return result.scalars().all()

async def mark_reminder_as_sent(db: AsyncSession, appointment_id: int) -> Optional[models.Appointment]:
    db_appointment = await get_appointment(db, appointment_id)
    if db_appointment:
        db_appointment.reminder_sent = True
        db_appointment.updated_at = get_utc_now_naive()
        await db.flush()
    return db_appointment
