import logging
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app import crud, models
from app.services.twilio_service import send_whatsapp_message
from app.services.email_service import send_handoff_email_sync

logger = logging.getLogger(__name__)

# Palavras-chave para atendimento humano
HANDOFF_KEYWORDS = {"atendente", "falar com humano", "humano", "suporte", "ajuda", "falar com atendente", "atendimento", "operador"}
# Palavras-chave para confirmação
CONFIRMATION_KEYWORDS = {"confirmar", "confirmo", "1", "sim", "confirmado", "ok", "quero"}
# Palavras-chave para cancelamento
CANCELLATION_KEYWORDS = {"cancelar", "cancelo", "não posso", "nao posso", "cancelar agendamento", "cancelado", "desistir"}

async def handle_inbound_message(
    db: AsyncSession, 
    client_phone: str, 
    message_body: str, 
    background_tasks: BackgroundTasks
) -> str:
    """
    Processa mensagens de entrada do WhatsApp do cliente.
    Determina a intenção do cliente, atualiza o banco de dados e envia a resposta apropriada.
    """
    message_body_clean = message_body.strip().lower()
    
    # 1. Registrar a mensagem recebida no histórico
    await crud.create_message_log(db, client_phone, direction="inbound", message_body=message_body)
    
    # 2. Obter o estado atual da conversa do cliente
    conv_state = await crud.get_conversation_state(db, client_phone)
    
    # 3. Se a conversa está no modo humano, o bot NÃO responde.
    if conv_state.state == "human_handoff":
        logger.info(f"Conversa com {client_phone} está em modo humano. Bot silenciado.")
        return ""

    response_text = ""
    
    # 4. Verificar intenção de handoff humano
    if any(keyword in message_body_clean for keyword in HANDOFF_KEYWORDS):
        # Alterar estado para humano
        await crud.update_conversation_state(db, client_phone, state="human_handoff")
        
        # Agendar tarefa em background para enviar email de alerta para a equipe
        background_tasks.add_task(send_handoff_email_sync, client_phone, message_body)
        
        response_text = (
            "Entendi. Estou transferindo você para um de nossos atendentes agora. "
            "A automação do assistente virtual foi pausada. Em breve entraremos em contato!"
        )

    # 5. Verificar intenção de confirmação
    elif any(keyword == message_body_clean for keyword in CONFIRMATION_KEYWORDS):
        latest_appt = await crud.get_latest_pending_appointment(db, client_phone)
        if latest_appt:
            await crud.update_appointment_status(db, latest_appt.id, status="confirmed")
            dt_formatted = latest_appt.appointment_datetime.strftime("%d/%m/%Y às %H:%M")
            response_text = (
                f"Muito obrigado! O seu agendamento para o dia {dt_formatted} foi **confirmado com sucesso**! "
                f"Nos vemos lá."
            )
        else:
            response_text = (
                "Olá! Não localizei nenhum agendamento pendente para este número. "
                "Se precisar de ajuda ou quiser agendar, digite **Atendente**."
            )

    # 6. Verificar intenção de cancelamento
    elif any(keyword == message_body_clean for keyword in CANCELLATION_KEYWORDS):
        latest_appt = await crud.get_latest_pending_appointment(db, client_phone)
        if latest_appt:
            await crud.update_appointment_status(db, latest_appt.id, status="cancelled")
            response_text = (
                "Entendido. O seu agendamento foi **cancelado**. "
                "Caso queira reagendar futuramente ou falar conosco, digite **Atendente**."
            )
        else:
            response_text = (
                "Olá! Não localizei agendamentos pendentes para este número. "
                "Se precisar de ajuda ou suporte, digite **Atendente**."
            )

    # 7. Resposta padrão se não entender a intenção
    else:
        latest_appt = await crud.get_latest_pending_appointment(db, client_phone)
        if latest_appt:
            dt_formatted = latest_appt.appointment_datetime.strftime("%d/%m/%Y às %H:%M")
            response_text = (
                f"Olá! Identifiquei um agendamento pendente para o dia {dt_formatted}.\n\n"
                "• Digite **1** ou **Confirmar** para confirmar sua presença.\n"
                "• Digite **Cancelar** caso não possa comparecer.\n"
                "• Digite **Atendente** para falar com nossa equipe."
            )
        else:
            response_text = (
                "Olá! Eu sou o assistente virtual do negócio local.\n"
                "No momento, não identifiquei agendamentos ativos para este número.\n\n"
                "Se deseja falar com um atendente humano, digite **Atendente**."
            )

    # 8. Se há uma resposta definida, envia para o WhatsApp e registra o log
    if response_text:
        await send_whatsapp_message(client_phone, response_text)
        await crud.create_message_log(db, client_phone, direction="outbound", message_body=response_text)
        
    return response_text
