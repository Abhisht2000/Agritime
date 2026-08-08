from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Agriculture Intelligence API"
    environment: str = "development"
    supabase_url: str
    supabase_publishable_key: str
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
