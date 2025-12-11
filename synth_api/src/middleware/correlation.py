from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import uuid
import logging

logger = logging.getLogger("api_access")

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 1. Get or Generate ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        # 2. Inject into Logger Context (Simplified)
        # In prod, use 'contextvars' to make this available globally
        
        # 3. Process Request
        response = await call_next(request)
        
        # 4. Return ID to client
        response.headers["X-Request-ID"] = request_id
        
        return response