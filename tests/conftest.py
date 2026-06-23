import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.database import Base

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture(scope="session")
def test_engine():
    """
    Cria o engine do banco de dados de teste e inicializa as tabelas.
    Utiliza asyncio.run para ser compatível com qualquer versão do Python (incluindo 3.14+),
    sem depender de comportamentos internos complexos de plugins de terceiros.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    
    async def create_tables():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            
    asyncio.run(create_tables())
    yield engine
    
    async def dispose_engine():
        await engine.dispose()
    asyncio.run(dispose_engine())

@pytest.fixture
def session_factory(test_engine):
    """
    Retorna uma fábrica de sessões (sessionmaker) configurada para o banco de dados de teste.
    """
    return async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
