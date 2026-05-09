from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.routers.analytics_router import router as analytics_router
from app.routers.health_router import router as health_router
from app.routers.rag_router import router as rag_router
from app.routers.scraping_router import router as scraping_router

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="RAG API on ECS Fargate",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cambia esto si quieres restringir a ciertos orígenes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(rag_router)
app.include_router(analytics_router)
app.include_router(scraping_router)
