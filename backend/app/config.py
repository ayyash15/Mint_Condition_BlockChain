from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    jwt_secret: str = "dev-only-change-me-dev-only-change-me"
    jwt_expire_minutes: int = 480
    # Fernet key (urlsafe base64, 32 bytes). If empty, derived from jwt_secret (dev only).
    secret_encryption_key: str = ""

    s3_endpoint: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "terraledger-docs"

    chain_service_url: str = "http://localhost:3000"
    chain_service_key: str = ""
    chain_network: str = "preprod"

    public_base_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    max_upload_mb: int = 20

    seed_on_startup: bool = True
    seed_org_name: str = "Demo Notary Office"
    seed_email: str = "notary@terraledger.test"
    seed_password: str = "ChangeMe123!"
    seed_full_name: str = "Demo Notary"


settings = Settings()
