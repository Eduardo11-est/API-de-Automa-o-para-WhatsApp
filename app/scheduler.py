import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.database import AsyncSessionLocal
from app import crud
from app.services.twilio_service import send_whatsapp_message

logger = logging.getLogger(__name__)

async def send_reminders_job():
    """
    Job executado periodicamente para verificar agendamentos nas próximas 24 horas 
    e enviar mensagens de lembrete para clientes que ainda não confirmaram.
    """
    logger.info("Iniciando execução periódica do job de lembretes...")
    
    # Criamos uma sessão de banco de dados manualmente, pois este job roda em background
    async with AsyncSessionLocal() as db:
        try:
            # Busca agendamentos pendentes nas próximas 24 horas
            appointments = await crud.get_unconfirmed_appointments_for_reminder(db, hours_ahead=24)
            logger.info(f"Encontrados {len(appointments)} agendamentos pendentes nas próximas 24h que precisam de lembrete.")
            
            for appt in appointments:
                # Verifica se o cliente não está em atendimento humano
                conv_state = await crud.get_conversation_state(db, appt.client_phone)
                if conv_state.state == "human_handoff":
                    logger.info(f"Lembrete para {appt.client_phone} pulado (conversa em atendimento humano).")
                    continue
                
                dt_formatted = appt.appointment_datetime.strftime("%d/%m/%Y às %H:%M")
                message_text = (
                    f"Olá, {appt.client_name}! Lembramos que você tem um agendamento marcado para amanhã, dia {dt_formatted}.\n\n"
                    "• Responda **Confirmar** ou **1** para confirmar sua presença.\n"
                    "• Responda **Cancelar** caso não possa comparecer."
                )
                
                # Envia o WhatsApp
                await send_whatsapp_message(appt.client_phone, message_text)
                
                # Registra no log
                await crud.create_message_log(db, appt.client_phone, direction="outbound", message_body=message_text)
                
                # Marca o lembrete como enviado
                await crud.mark_reminder_as_sent(db, appt.id)
                
            # Commita todas as alterações efetuadas no lote
            await db.commit()
            logger.info("Execução do job de lembretes finalizada com sucesso.")
        except Exception as e:
            logger.error(f"Erro ao processar job de lembretes: {e}")
            await db.rollback()

def start_scheduler() -> AsyncIOScheduler:
    """
    Inicializa e inicia o agendador em background.
    """
    scheduler = AsyncIOScheduler()
    # Roda o job a cada 15 minutos para cobrir novos agendamentos criados e lembretes necessários
    scheduler.add_job(
        send_reminders_job, 
        trigger="interval", 
        minutes=15, 
        id="whatsapp_reminders_job",
        replace_existing=True
    )
    scheduler.start()
    logger.info("Agendador de tarefas em background (APScheduler) iniciado.")
    return scheduler
