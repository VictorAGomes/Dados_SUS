import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import text

_DATABASE_URL = os.getenv("DATABASE_URL")
if not _DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL não definida. Configure a variável de ambiente "
        "(ex.: postgresql://USUARIO:SENHA@host:5432/tea_dashboard). "
        "Não há credencial padrão por segurança."
    )
DATABASE_URL = _DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,   # descarta conexões mortas (timeout do Postgres/PgBouncer)
    pool_recycle=1800,
)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def init_db():
    async with engine.begin() as conn:
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS datasus_cache (
                id SERIAL PRIMARY KEY,
                cache_key VARCHAR(255) UNIQUE NOT NULL,
                data JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT NOW(),
                expires_at TIMESTAMP NOT NULL
            )
        """))
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS municipio_dados (
                codigo_ibge VARCHAR(10) PRIMARY KEY,
                nome VARCHAR(255),
                uf VARCHAR(2),
                populacao INTEGER,
                populacao_ano INTEGER,
                dados_sia JSONB,
                dados_sih JSONB,
                dados_cnes JSONB,
                dados_siops JSONB,
                atualizado_em TIMESTAMP DEFAULT NOW()
            )
        """))


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
