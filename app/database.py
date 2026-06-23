from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

# Criação do Engine Assíncrono do SQLAlchemy
# Configura echo=False em produção para não poluir os logs, True para debug
engine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True
)

# Criador de Sessões Assíncronas
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Classe Base Declarativa (SQLAlchemy 2.0 style)
class Base(DeclarativeBase):
    pass

# Dependência para injeção de sessão do banco de dados nas rotas do FastAPI
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
