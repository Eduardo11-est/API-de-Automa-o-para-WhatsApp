import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app import crud, schemas
from app.database import get_db
from app.services.twilio_service import send_whatsapp_message

router = APIRouter(prefix="/atendimentos", tags=["Atendimentos"])
logger = logging.getLogger(__name__)

@router.post("/finalizar", response_model=schemas.ConversationStateResponse)
async def finalizar_atendimento(
    payload: schemas.HandoffResolveRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Endpoint para finalizar o atendimento humano de um cliente e
    reativar o chatbot automático (retornando o estado da conversa para 'bot').
    """
    # Atualiza o estado da conversa de volta para "bot"
    updated_state = await crud.update_conversation_state(db, payload.client_phone, state="bot")
    
    # Notifica o cliente de que o assistente automático foi reativado
    message_text = "Olá! O atendimento humano foi encerrado e nosso assistente virtual foi reativado. Se precisar de algo, basta escrever!"
    try:
        await send_whatsapp_message(payload.client_phone, message_text)
        await crud.create_message_log(db, payload.client_phone, direction="outbound", message_body=message_text)
    except Exception as e:
        logger.error(f"Erro ao notificar reativação de chatbot para {payload.client_phone}: {e}")
        
    return updated_state
