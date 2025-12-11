from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from synth_api.config.settings import api_settings
from synth_api.src.models.db_models import Base

# Connection Pool for High Concurrency
engine = create_async_engine(
    api_settings.POSTGRES_ASYNC_URI,
    pool_size=20,
    max_overflow=10,
    echo=False
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    class_=AsyncSession
)

async def get_db():
    """Dependency for FastAPI Routes"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    """Run on startup to ensure tables exist"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)