import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # إنشاء الجداول وتعبئة البيانات التجريبية عند أول تشغيل
    init_db()
    from seed.seed_data import seed
    from seed.seed_extra import seed_extra

    seed()
    seed_extra()
    yield


app = FastAPI(title="AI Smart Accountant", lifespan=lifespan)

origins = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}