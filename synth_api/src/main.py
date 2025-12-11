from contextlib import asynccontextmanager
from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from synth_api.src.routers import jobs
from synth_api.config.settings import api_settings
from synth_api.src.database import init_db
from synth_api.src.middleware.rate_limiter import limiter
from synth_api.src.middleware.correlation import CorrelationIdMiddleware
from fastapi.middleware.gzip import GZipMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create Tables
    await init_db()
    yield
    # Shutdown logic (if any)

app = FastAPI(
    title=api_settings.PROJECT_NAME,
    lifespan=lifespan
)

# Attach Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
# Routers
app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)