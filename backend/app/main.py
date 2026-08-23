from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.db import init_db
from app.core.errors import AppError, app_error_handler, http_error_handler
from fastapi import HTTPException


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FinPilot API",
    description="AI Zero-Based Budget Copilot — Day4 analysis APIs",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(HTTPException, http_error_handler)
app.include_router(api_router)


@app.get("/")
async def root() -> dict:
    return {
        "name": "FinPilot",
        "docs": "/docs",
        "health": "/v1/health",
    }
