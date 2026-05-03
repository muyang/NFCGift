import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.api.nfc import router as nfc_router
from app.api.content import router as content_router
from app.api.upload import router as upload_router
from app.api.daily import router as daily_router
from app.api.pair import router as pair_router
from app.api.my import router as my_router
from app.api.admin import router as admin_router
from app.database import init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
    except Exception as e:
        logger.warning(f"Database init skipped (DB may not be available): {e}")
    yield


app = FastAPI(title="NFC Gift System", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(nfc_router)
app.include_router(content_router)
app.include_router(upload_router)
app.include_router(daily_router)
app.include_router(pair_router)
app.include_router(my_router)
app.include_router(admin_router)

app.mount("/static", StaticFiles(directory="static", html=True), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/health")
async def health():
    return {"status": "ok"}
