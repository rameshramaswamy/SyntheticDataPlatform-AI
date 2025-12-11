from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, String, Integer, DateTime, JSON
from datetime import datetime
from src.config.settings import settings
from src.utils.telemetry import logger, measure_time

Base = declarative_base()

class GenerationLog(Base):
    __tablename__ = 'generation_logs'
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String, index=True, nullable=False)
    model_name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    storage_path = Column(String, nullable=False) 
    metadata_json = Column(JSON) 

class AsyncMetaStore:
    def __init__(self):
        # Enterprise Pattern: Connection Pooling
        self.engine = create_async_engine(
            settings.POSTGRES_ASYNC_URI,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            echo=(settings.ENV == "dev")
        )
        self.async_session = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession
        )

    async def init_db(self):
        """Creates tables if they don't exist (Async)"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def log_generation(self, job_id: str, model: str, path: str, meta: dict):
        with measure_time("db_insert"):
            async with self.async_session() as session:
                try:
                    log = GenerationLog(
                        job_id=job_id,
                        model_name=model,
                        storage_path=path,
                        metadata_json=meta
                    )
                    session.add(log)
                    await session.commit()
                    logger.info("Metadata saved", extra={"job_id": job_id})
                except Exception as e:
                    await session.rollback()
                    logger.error("DB Error", extra={"error": str(e), "job_id": job_id})
                    raise e