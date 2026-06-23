import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from app import models
from app.database import get_db
from app.main import app

async def run_test_with_db(session_factory, test_coro):
    """
    Helper assíncrono para executar um teste com uma sessão de banco de dados
    isolada e limpa (rollback no final).
    """
    async with session_factory() as session:
        async def override_get_db():
            yield session
        
        app.dependency_overrides[get_db] = override_get_db
        try:
            await test_coro(session)
        finally:
            app.dependency_overrides.clear()
            # Desfaz todas as alterações do teste no banco em memória
            await session.rollback()

def test_root_endpoint():
    async def run():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.get("/")
            assert response.status_code == 200
            assert response.json()["status"] == "online"
            
    asyncio.run(run())

def test_create_appointment_unauthorized(session_factory):
    async def run(session):
        payload = {
            "client_name": "Pedro Alvares",
            "client_phone": "+5511988888888",
            "appointment_datetime": "2026-07-10T15:00:00"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post("/agendamentos/", json=payload)
            assert response.status_code == 401
            
    asyncio.run(run_test_with_db(session_factory, run))

@patch("app.routes.agendamentos.send_whatsapp_message", new_callable=AsyncMock)
def test_create_appointment_success(mock_send, session_factory):
    async def run(session):
        payload = {
            "client_name": "Maria Souza",
            "client_phone": "+5511977777777",
            "appointment_datetime": "2026-07-10T15:00:00"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post(
                "/agendamentos/", 
                json=payload, 
                headers={"X-API-Key": "dev_secret_key"}
            )
            assert response.status_code == 201
            data = response.json()
            assert data["client_name"] == "Maria Souza"
            assert data["status"] == "pending"
            assert data["reminder_sent"] is False
            
            # Verifica se enviou a mensagem de confirmação
            mock_send.assert_called_once()
            assert "+5511977777777" in mock_send.call_args[0][0]
            
    asyncio.run(run_test_with_db(session_factory, run))

@patch("app.services.chatbot_service.send_whatsapp_message", new_callable=AsyncMock)
def test_webhook_confirm_appointment(mock_send, session_factory):
    async def run(session):
        # 1. Cria um agendamento pendente prévio no banco
        appt = models.Appointment(
            client_name="José Carlos",
            client_phone="+5511966666666",
            appointment_datetime=datetime.now(timezone.utc).replace(tzinfo=None),
            status="pending"
        )
        session.add(appt)
        await session.flush()
        
        # 2. Envia webhook simulando resposta do cliente "Confirmar"
        webhook_data = {
            "From": "whatsapp:+5511966666666",
            "Body": "Confirmar"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post("/webhooks/whatsapp", data=webhook_data)
            assert response.status_code == 200
            
        # Recarrega o agendamento do banco
        result = await session.execute(
            select(models.Appointment).where(models.Appointment.id == appt.id)
        )
        updated_appt = result.scalar_one()
        assert updated_appt.status == "confirmed"
        
        # Garante que mandamos o feedback via whatsapp
        mock_send.assert_called_once()
        assert "confirmado com sucesso" in mock_send.call_args[0][1]
        
    asyncio.run(run_test_with_db(session_factory, run))

@patch("app.services.chatbot_service.send_whatsapp_message", new_callable=AsyncMock)
def test_webhook_cancel_appointment(mock_send, session_factory):
    async def run(session):
        # 1. Cria um agendamento pendente prévio no banco
        appt = models.Appointment(
            client_name="Ana Clara",
            client_phone="+5511955555555",
            appointment_datetime=datetime.now(timezone.utc).replace(tzinfo=None),
            status="pending"
        )
        session.add(appt)
        await session.flush()
        
        # 2. Envia webhook simulando resposta do cliente "Cancelar"
        webhook_data = {
            "From": "whatsapp:+5511955555555",
            "Body": "Cancelar"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post("/webhooks/whatsapp", data=webhook_data)
            assert response.status_code == 200
            
        # Recarrega o agendamento
        result = await session.execute(
            select(models.Appointment).where(models.Appointment.id == appt.id)
        )
        updated_appt = result.scalar_one()
        assert updated_appt.status == "cancelled"
        
    asyncio.run(run_test_with_db(session_factory, run))

@patch("app.routes.atendimentos.send_whatsapp_message", new_callable=AsyncMock)
@patch("app.services.chatbot_service.send_whatsapp_message", new_callable=AsyncMock)
@patch("app.services.chatbot_service.send_handoff_email_sync", return_value=True)
def test_webhook_handoff_and_resolve(mock_email, mock_send_bot, mock_send_atendimentos, session_factory):
    async def run(session):
        # 1. Cliente envia "Falar com atendente"
        webhook_data = {
            "From": "whatsapp:+5511944444444",
            "Body": "Preciso falar com um atendente urgente!"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post("/webhooks/whatsapp", data=webhook_data)
            assert response.status_code == 200
            
        # Verifica que o estado da conversa mudou para "human_handoff"
        result = await session.execute(
            select(models.ConversationState).where(models.ConversationState.client_phone == "+5511944444444")
        )
        state_entry = result.scalar_one()
        assert state_entry.state == "human_handoff"
        
        # Verifica se e-mail e whatsapp foram disparados
        mock_email.assert_called_once_with("+5511944444444", "Preciso falar com um atendente urgente!")
        mock_send_bot.assert_called_once()
        assert "transferindo você" in mock_send_bot.call_args[0][1]
        
        # 2. Cliente envia outra mensagem depois do handoff. O bot deve ficar silenciado!
        mock_send_bot.reset_mock()
        webhook_data_after = {
            "From": "whatsapp:+5511944444444",
            "Body": "Alguém aí?"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post("/webhooks/whatsapp", data=webhook_data_after)
            assert response.status_code == 200
        mock_send_bot.assert_not_called() # Não deve responder automaticamente!
        
        # 3. Equipe resolve o atendimento chamando o endpoint /atendimentos/finalizar
        mock_send_atendimentos.reset_mock()
        resolve_payload = {
            "client_phone": "+5511944444444"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post("/atendimentos/finalizar", json=resolve_payload)
            assert response.status_code == 200
            
        # Verifica que retornou para "bot"
        session.expire_all()
        result = await session.execute(
            select(models.ConversationState).where(models.ConversationState.client_phone == "+5511944444444")
        )
        state_entry = result.scalar_one()
        assert state_entry.state == "bot"
        
        # Verifica que enviou mensagem informando o retorno do chatbot
        mock_send_atendimentos.assert_called_once()
        assert "assistente virtual foi reativado" in mock_send_atendimentos.call_args[0][1]
        
    asyncio.run(run_test_with_db(session_factory, run))
