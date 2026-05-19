from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database.connection import init_db
from app.routers import municipios, prevalencia, custos, impacto


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="TEA Dashboard API",
    description="API para visualização de dados sobre Transtorno do Espectro Autista por município brasileiro",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(municipios.router, prefix="/api/municipios", tags=["Municípios"])
app.include_router(prevalencia.router, prefix="/api/prevalencia", tags=["Prevalência"])
app.include_router(custos.router, prefix="/api/custos", tags=["Custos"])
app.include_router(impacto.router, prefix="/api/impacto", tags=["Impacto no Sistema"])


@app.get("/health")
async def health():
    return {"status": "ok"}
