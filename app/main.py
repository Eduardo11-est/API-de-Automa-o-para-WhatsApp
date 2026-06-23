import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import engine, Base
from app.routes import agendamentos, webhooks, atendimentos
from app.scheduler import start_scheduler

# Configuração global de logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Cria as tabelas do banco de dados automaticamente se não existirem
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Inicia o agendador de lembretes
    scheduler = start_scheduler()
    
    yield
    # Shutdown: Para o agendador de lembretes
    scheduler.shutdown()

app = FastAPI(
    title="API de Automação para WhatsApp",
    description="API para automação de lembretes, confirmações de agendamento e gerenciamento de atendimento local.",
    version="1.0.0",
    lifespan=lifespan
)

# Registra os roteadores de endpoints
app.include_router(agendamentos.router)
app.include_router(webhooks.router)
app.include_router(atendimentos.router)

@app.get("/", tags=["General"])
async def root():
    return {
        "status": "online",
        "message": "API de Automação para WhatsApp funcionando corretamente.",
        "docs_url": "/docs"
    }
