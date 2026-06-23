from typing import List
from fastapi import APIRouter, Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession
from app import crud, schemas
from app.database import get_db
from app.config import settings
from app.services.twilio_service import send_whatsapp_message

router = APIRouter(prefix="/agendamentos", tags=["Agendamentos"])

# Definição da segurança por API Key
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

async def verify_api_key(api_key: str = Security(API_KEY_HEADER)):
    """
    Verifica se a chave de API fornecida no cabeçalho 'X-API-Key' é válida.
    """
    if api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não autorizado. Chave de API inválida ou ausente no cabeçalho X-API-Key."
        )
    return api_key

@router.post("/", response_model=schemas.AppointmentResponse, status_code=status.HTTP_201_CREATED)
async def criar_agendamento(
    appointment: schemas.AppointmentCreate,
    db: AsyncSession = Depends(get_db),
    _api_key: str = Depends(verify_api_key)
):
    """
    Cadastra um novo agendamento (recebido do CRM/planilha) 
    e envia a mensagem inicial de confirmação para o WhatsApp do cliente.
    """
    # 1. Salvar no Banco de Dados
    new_appt = await crud.create_appointment(db, appointment)
    
    # 2. Montar mensagem personalizada de confirmação
    dt_formatted = new_appt.appointment_datetime.strftime("%d/%m/%Y às %H:%M")
    whatsapp_message = (
        f"Olá, {new_appt.client_name}! Seu agendamento foi registrado para o dia {dt_formatted}.\n\n"
        "• Para confirmar sua presença, responda esta mensagem com **Confirmar** ou **1**.\n"
        "• Para cancelar ou reagendar, responda com **Cancelar**.\n"
        "• Para falar com nossa equipe, digite **Atendente**."
    )
    
    # 3. Enviar mensagem via Twilio
    try:
        await send_whatsapp_message(new_appt.client_phone, whatsapp_message)
        # Registra a mensagem enviada no log
        await crud.create_message_log(db, new_appt.client_phone, direction="outbound", message_body=whatsapp_message)
    except Exception as e:
        # A falha do Twilio não impede a resposta de sucesso para o CRM
        pass

    return new_appt

@router.get("/", response_model=List[schemas.AppointmentResponse])
async def listar_agendamentos(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    _api_key: str = Depends(verify_api_key)
):
    """
    Lista todos os agendamentos cadastrados.
    """
    appointments = await crud.get_appointments(db, skip=skip, limit=limit)
    return appointments
