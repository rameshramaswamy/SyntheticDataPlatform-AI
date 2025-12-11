from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from synth_api.src.services.auth import AuthService
from synth_api.config.settings import api_settings

# Initialize Limiter
limiter = Limiter(key_func=get_remote_address)

def get_rate_limit_key(request: Request):
    """
    Dynamic Limit Strategy:
    - Extract user tier from Auth Token (if present)
    - Return specific limit string.
    """
    # Note: Parsing token manually here or passing via request state
    # For robust impl, we assume Auth Middleware sets request.state.user
    user = getattr(request.state, "user", None)
    
    if user and user.tier == "enterprise":
        return api_settings.LIMIT_ENTERPRISE_TIER
    return api_settings.LIMIT_FREE_TIER