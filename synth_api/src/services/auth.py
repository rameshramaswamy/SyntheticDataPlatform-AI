from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from synth_api.config.settings import api_settings
from synth_api.src.models.schemas import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class AuthService:
    """
    Handles JWT validation and Role extraction.
    Integrates with Keycloak/Auth0 via standard OIDC claims.
    """
    
    @staticmethod
    def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
        try:
            # In production, verify against the ID Provider's Public Key (JWKS)
            payload = jwt.decode(
                token, 
                api_settings.AUTH_SECRET_KEY, 
                algorithms=[api_settings.AUTH_ALGORITHM]
            )
            
            username: str = payload.get("sub")
            tier: str = payload.get("tier", "free") # Custom claim or derived from groups
            
            if username is None:
                raise credentials_exception
                
            return User(
                id=username, # using username as ID for simplicity
                username=username,
                tier=tier,
                roles=payload.get("roles", [])
            )
        except JWTError:
            raise credentials_exception