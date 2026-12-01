from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str  # boli_app role (NOBYPASSRLS, R2)
    database_admin_url: str | None = None  # seed/admin scripts only
    valkey_url: str = "redis://localhost:6379/0"
    app_env: str = "dev"
    worker_timeout_seconds: float = 300.0  # CPU inference on long inputs
    studio_service_token: str | None = None
    public_docs_url: str = "https://boli.campusloop.space/docs"


settings = Settings()  # type: ignore[call-arg]  # fail fast on missing env (PRD section 15)
