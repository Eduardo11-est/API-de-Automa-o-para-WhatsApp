import logging
from twilio.rest import Client
from app.config import settings

logger = logging.getLogger(__name__)

# Instancia o cliente Twilio de forma segura
twilio_client = None
if settings.twilio_account_sid and not settings.twilio_account_sid.startswith("ACmockaccountsid"):
    try:
        twilio_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    except Exception as e:
        logger.error(f"Erro ao inicializar o cliente Twilio: {e}")

async def send_whatsapp_message(to_phone: str, body: str) -> str:
    """
    Envia uma mensagem de WhatsApp via Twilio.
    to_phone: número no formato E.164 (ex: +5511999999999)
    body: conteúdo de texto da mensagem
    """
    # Garante que o telefone do destinatário tenha o prefixo whatsapp:
    to_whatsapp = to_phone if to_phone.startswith("whatsapp:") else f"whatsapp:{to_phone}"
    from_whatsapp = settings.twilio_whatsapp_number
    if not from_whatsapp.startswith("whatsapp:"):
        from_whatsapp = f"whatsapp:{from_whatsapp}"

    if twilio_client is not None:
        try:
            # Twilio call is blocking, we could run it in a threadpool if performance was a bottleneck,
            # but for simple business automation, direct call is fine. To make it professional,
            # we can run it asynchronously using standard library if desired or simply run it.
            # Running in standard synchronous way is standard for Twilio library.
            message = twilio_client.messages.create(
                body=body,
                from_=from_whatsapp,
                to=to_whatsapp
            )
            logger.info(f"Mensagem enviada via WhatsApp para {to_phone}. SID: {message.sid}")
            return message.sid
        except Exception as e:
            logger.error(f"Erro ao enviar mensagem Twilio para {to_phone}: {e}")
            raise e
    else:
        # Modo de simulação para desenvolvimento/testes
        logger.warning(
            f"[SIMULAÇÃO WHATSAPP] De: {from_whatsapp} | Para: {to_whatsapp}\n"
            f"Corpo da Mensagem:\n{body}\n"
        )
        return "SMmockmessagesid1234567890abcdef"
