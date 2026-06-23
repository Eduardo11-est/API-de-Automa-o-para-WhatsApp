# API de Automação para WhatsApp 🚀

Uma API profissional de automação para WhatsApp desenvolvida em Python com **FastAPI** e integrada à API do **Twilio**. O sistema foi projetado especificamente para ajudar negócios locais a automatizarem a confirmação de agendamentos e lembretes de consultas, gerenciando conversas de forma inteligente e oferecendo transbordo para atendimento humano quando necessário.

---

## 🛠️ Tecnologias e Recursos

- **FastAPI:** Framework moderno, assíncrono e de alto desempenho para construção de APIs.
- **Twilio WhatsApp API:** Integração robusta para envio e recebimento de mensagens no WhatsApp.
- **SQLAlchemy 2.0 (Async):** Mapeamento objeto-relacional assíncrono para manipulação do banco de dados.
- **aiosqlite / SQLite:** Banco de dados relacional ágil e auto-contido, ideal para implantação simplificada em negócios locais.
- **APScheduler:** Agendador de tarefas em segundo plano para envio automático de lembretes.
- **Pydantic v2:** Validação e sanitização estrita de dados de entrada, incluindo normalização automática de números de telefone para formato internacional (E.164).
- **Notificação de Transbordo (E-mail SMTP):** Envio automático de alertas HTML formatados para a equipe quando o cliente solicita atendimento humano.

---

## ⚙️ Principais Funcionalidades

1. **Confirmação Automática:** Ao criar um agendamento via CRM/Planilha, o cliente recebe instantaneamente um WhatsApp solicitando a confirmação da presença.
2. **Lembrete Ativo (24 horas antes):** Um processo em segundo plano monitora agendamentos pendentes e envia uma notificação lembrando o cliente de confirmar ou cancelar 24 horas antes da consulta.
3. **Fluxo de Chatbot Inteligente:** Analisa respostas do cliente ("Confirmar", "Cancelar", "Atendente") e atualiza o banco de dados em tempo real.
4. **Transbordo para Atendimento Humano:** Caso o cliente digite "Atendente" ou termos similares, a automação é pausada, o estado da conversa muda para `human_handoff` e um e-mail de alerta é enviado para a equipe de suporte com os detalhes da conversa.
5. **Reativação do Bot:** Um endpoint dedicado permite que a equipe, após resolver o caso do cliente, encerre o suporte humano e reative o chatbot automático com uma mensagem de notificação ao cliente.

---

## 📂 Estrutura do Projeto

```text
api-automacao-whatsapp/
├── app/
│   ├── routes/
│   │   ├── agendamentos.py     # Endpoints de CRM (criação e listagem)
│   │   ├── atendimentos.py     # Endpoints de controle humano (finalização de suporte)
│   │   └── webhooks.py         # Webhook de recepção de mensagens do Twilio
│   ├── services/
│   │   ├── twilio_service.py   # Integração de envio de mensagens do WhatsApp
│   │   ├── email_service.py    # Notificação SMTP de transbordo por e-mail
│   │   └── chatbot_service.py  # Processamento de texto e regras de fluxo do bot
│   ├── config.py               # Definições de ambiente e configurações (Pydantic Settings)
│   ├── database.py             # Inicialização do banco de dados assíncrono
│   ├── models.py               # Modelos SQLAlchemy (Appointments, ConversationStates, MessageLogs)
│   ├── schemas.py              # Esquemas Pydantic e lógica de normalização de telefone
│   ├── crud.py                 # Consultas e manipulações do banco de dados
│   ├── scheduler.py            # Agendador APScheduler para envio de lembretes ativos
│   └── main.py                 # Ponto de entrada do FastAPI e inicialização do ciclo de vida
├── tests/
│   ├── conftest.py             # Fixtures e banco de dados em memória para testes
│   └── test_api.py             # Suíte de testes unitários e de integração
├── requirements.txt            # Dependências da aplicação
├── .env.example                # Modelo de variáveis de ambiente
└── .gitignore                  # Arquivos ignorados pelo Git
```

---

## 🚀 Instalação e Configuração

### 1. Clonar o Repositório
```bash
git clone https://github.com/Eduardo11-est/API-de-Automa-o-para-WhatsApp.git
cd API-de-Automa-o-para-WhatsApp
```

### 2. Configurar o Ambiente Virtual
```bash
python -m venv venv
# No Windows:
venv\Scripts\activate
# No Linux/macOS:
source venv/bin/activate
```

### 3. Instalar as Dependências
```bash
pip install -r requirements.txt
```

### 4. Configurar as Variáveis de Ambiente
Copie o arquivo `.env.example` para `.env`:
```bash
cp .env.example .env
```
Abra o arquivo `.env` e preencha com suas configurações:
- `API_KEY`: Chave secreta para autorizar as chamadas do seu CRM (ex: `X-API-Key: sua_chave`).
- `TWILIO_ACCOUNT_SID` e `TWILIO_AUTH_TOKEN`: Suas credenciais do painel Twilio.
- `TWILIO_WHATSAPP_NUMBER`: Seu número Twilio WhatsApp (sandbox: `whatsapp:+14155238886`).
- SMTP Settings: Dados de servidor de e-mail (ex: Gmail App Password) para as notificações da equipe de suporte.

---

## 🖥️ Executando a API

Inicie o servidor de desenvolvimento utilizando o `uvicorn`:
```bash
python -m uvicorn app.main:app --reload
```
A API estará disponível em `http://127.0.0.1:8000`. Acesse a documentação interativa oficial em:
👉 **`http://127.0.0.1:8000/docs`**

---

## 🗺️ Referência dos Endpoints

### 1. Agendamentos (Uso do CRM / Planilha)

#### `POST /agendamentos/`
Cria um novo agendamento e envia a mensagem de confirmação inicial.
- **Headers:** `X-API-Key: <sua_api_key>`
- **Corpo (JSON):**
  ```json
  {
    "client_name": "João Silva",
    "client_phone": "+5511999999999",
    "appointment_datetime": "2026-06-25T14:30:00"
  }
  ```

#### `GET /agendamentos/`
Lista todos os agendamentos registrados no banco de dados.
- **Headers:** `X-API-Key: <sua_api_key>`

---

### 2. Atendimentos (Uso da Equipe de Suporte)

#### `POST /atendimentos/finalizar`
Encerra o atendimento humano de um cliente específico e reativa o chatbot de inteligência artificial.
- **Corpo (JSON):**
  ```json
  {
    "client_phone": "+5511999999999"
  }
  ```

---

### 3. Webhooks (Integração Twilio)

#### `POST /webhooks/whatsapp`
URL de destino configurada no console do Twilio. Recebe as mensagens enviadas pelos clientes (formato `application/x-www-form-urlencoded`).
- **Validação de Segurança:** A API valida a assinatura digital do Twilio (`X-Twilio-Signature`) para garantir a legitimidade da mensagem (pode ser pulada em modo de teste/simulação local).

---

## 🧪 Rodando os Testes Automatizados

A API conta com uma suite completa de testes de integração rodando sobre banco de dados em memória isolado:
```bash
python -m pytest tests/
```
