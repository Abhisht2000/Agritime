from fastapi import HTTPException, status
from supabase import Client, create_client

from app.core.config import settings


def get_supabase() -> Client:
    return create_client(settings.supabase_url, settings.supabase_publishable_key)


def get_supabase_admin() -> Client:
    if not settings.supabase_service_role_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "SUPABASE_SERVICE_ROLE_KEY is required for backend database writes. "
                "Add it to backend/.env and keep it server-side only."
            ),
        )

    return create_client(settings.supabase_url, settings.supabase_service_role_key)
