from dataclasses import dataclass

import jwt as pyjwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from jwt import PyJWKClient

from app.core.config import settings


bearer_scheme = HTTPBearer()


@dataclass(frozen=True)
class AuthUser:
    id: str
    email: str | None = None


def _decode_supabase_token(token: str) -> dict:
    header = pyjwt.get_unverified_header(token)
    algorithm = header.get("alg")

    if algorithm == "HS256":
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )

    jwks_url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    signing_key = PyJWKClient(jwks_url).get_signing_key_from_jwt(token)
    return pyjwt.decode(
        token,
        signing_key.key,
        algorithms=[algorithm],
        audience="authenticated",
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> AuthUser:
    try:
        payload = _decode_supabase_token(credentials.credentials)
    except (JWTError, pyjwt.PyJWTError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Supabase token.",
        ) from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Supabase token did not include a user id.",
        )

    return AuthUser(id=user_id, email=payload.get("email"))
