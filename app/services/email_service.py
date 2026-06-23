import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings

logger = logging.getLogger(__name__)

def send_handoff_email_sync(client_phone: str, last_message_body: str) -> bool:
    """
    Envia um email de notificação informando que o cliente solicitou atendimento humano.
    Como o envio de e-mail é síncrono e I/O-bound, chamaremos esta função em uma BackgroundTask no FastAPI.
    """
    # Verifica se as configurações mínimas de SMTP estão definidas
    if not all([settings.smtp_host, settings.smtp_user, settings.smtp_password, settings.notify_email]):
        logger.warning(
            f"[SIMULAÇÃO EMAIL] Configurações de SMTP ausentes. "
            f"Handoff para o cliente {client_phone} acionado. Mensagem de alerta simulada:\n"
            f"Alerta: Cliente {client_phone} solicitou atendimento humano!\n"
            f"Última mensagem do cliente: '{last_message_body}'"
        )
        return True

    # Monta a mensagem
    msg = MIMEMultipart()
    msg['From'] = settings.smtp_from or settings.smtp_user
    msg['To'] = settings.notify_email
    msg['Subject'] = f"[ALERTA WHATSAPP] Atendimento Humano Solicitado - {client_phone}"

    # Corpo do e-mail em formato HTML
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <h2 style="color: #d9534f;">Alerta de Atendimento Humano</h2>
        <p>Olá,</p>
        <p>O cliente com o número de WhatsApp <strong>{client_phone}</strong> solicitou ajuda ou atendimento humano.</p>
        <div style="background-color: #f9f9f9; border-left: 4px solid #0275d8; padding: 15px; margin: 20px 0;">
          <strong>Última mensagem enviada pelo cliente:</strong><br/>
          <span style="font-style: italic; color: #555;">"{last_message_body}"</span>
        </div>
        <p>A automação foi <strong>pausada</strong> para este número. Para reativar o chatbot automático, responda ao cliente e resolva o atendimento no painel/sistema de gerenciamento.</p>
        <p style="font-size: 0.8em; color: #777;">Este é um e-mail automático enviado pela sua API de Automação para WhatsApp.</p>
      </body>
    </html>
    """
    
    msg.attach(MIMEText(html, 'html'))

    try:
        # Conexão com o servidor SMTP
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            if settings.smtp_port == 587:
                server.starttls()  # Upgrade da conexão para segura (TLS)
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(msg['From'], msg['To'], msg.as_string())
            
        logger.info(f"E-mail de notificação de handoff enviado para {settings.notify_email} sobre o cliente {client_phone}.")
        return True
    except Exception as e:
        logger.error(f"Falha ao enviar e-mail de handoff de {client_phone}: {e}")
        return False
