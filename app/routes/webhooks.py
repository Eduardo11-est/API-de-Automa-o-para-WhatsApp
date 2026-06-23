import logging
from fastapi import APIRouter, Depends, Form, Request, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from twilio.request_validator import RequestValidator
from app import crud, schemas
from app.database import get_db
from app.config import settings
from app.services.chatbot_service import handle_inbound_message
from app.services.twilio_service import send_whatsapp_message

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
logger = logging.getLogger(__name__)

async def validate_twilio_request(request: Request) -> bool:
    """
    Valida se a requisição originou-se do Twilio usando a assinatura X-Twilio-Signature.
    Em modo de simulação/desenvolvimento local, a validação é pulada para facilitar testes manuais.
    """
    if not settings.twilio_auth_token or settings.twilio_auth_token.startswith("mock"):
        logger.info("Validação do webhook do Twilio pulada devido a credenciais de teste.")
        return True
        
    validator = RequestValidator(settings.twilio_auth_token)
    signature = request.headers.get("X-Twilio-Signature", "")
    
    # Reconstrói a URL completa que o Twilio chamou (importante para validação da assinatura)
    # Em ambientes atrás de proxies (ex: ngrok, Cloudflare), o esquema (http vs https)
    # ou o host podem precisar de tratamento, mas por padrão pegamos da request.
    url = str(request.url)
    
    # Para validar a assinatura, precisamos do corpo bruto da requisição no formato dict
    form_data = await request.form()
    params = {k: v for k, v in form_data.items()}
    
    is_valid = validator.validate(url, params, signature)
    if not is_valid:
        logger.warning(f"Falha de validação de assinatura do Twilio para requisição vinda de: {url}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assinatura Twilio inválida."
        )
    return True

@router.post("/whatsapp")
async def twilio_whatsapp_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    From: str = Form(...),
    Body: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Webhook chamado pelo Twilio quando o cliente envia uma mensagem de WhatsApp.
    Twilio envia os dados como application/x-www-form-urlencoded.
    """
    # 1. Validar a assinatura do Twilio para segurança
    await validate_twilio_request(request)
    
    # 2. Twilio envia o telefone no formato 'whatsapp:+5511999999999'. 
    # Extraímos apenas o número do telefone com '+' (ex: '+5511999999999')
    client_phone = From.replace("whatsapp:", "")
    
    logger.info(f"Mensagem recebida do WhatsApp {client_phone}: '{Body}'")
    
    # 3. Processar a mensagem pelo serviço de chatbot
    # Responde automaticamente se estiver em modo bot, ou ignora se estiver em modo handoff
    await handle_inbound_message(db, client_phone, Body, background_tasks)
    
    # 4. Retornar um XML TwiML vazio (ou apenas HTTP 200) para o Twilio
    # A resposta é enviada via API (send_whatsapp_message) no handle_inbound_message
    from fastapi.responses import Response
    return Response(content="<?xml version=\"1.0\" encoding=\"UTF-8\"?><Response></Response>", media_type="application/xml")
