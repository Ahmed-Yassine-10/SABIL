import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import assistant, demo, diagnostic, intake, projects, roadmap
from app.config import get_settings
from app.db.session import init_db
from app.llm.client import active_provider, provider_status

logging.basicConfig(level=logging.INFO)
settings = get_settings()

app = FastAPI(
    title="SABIL — Startup Acceleration & Business Intelligence for Launch",
    description="Diagnostic adaptatif · scoring explicable · feuille de route fondée · copilote IA.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/api/health", tags=["meta"])
def health():
    return {
        "status": "ok",
        "env": settings.APP_ENV,
        "gemini_configured": settings.gemini_enabled,
        "groq_configured": settings.groq_enabled,
        "active_provider": active_provider(),
        "providers": provider_status(),
    }


app.include_router(projects.router)
app.include_router(intake.router)
app.include_router(diagnostic.router)
app.include_router(demo.router)
app.include_router(roadmap.router)
app.include_router(assistant.router)
