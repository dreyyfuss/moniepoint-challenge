import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.database import Base, engine
from src.routes.analytics_routes import router as analytics_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Startup complete. API is ready.")
    yield


app = FastAPI(title="Moniepoint Analytics API", lifespan=lifespan)
app.include_router(analytics_router)
