from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./nfcgift.db"
    redis_url: str = ""
    upload_dir: str = "uploads"
    static_dir: str = "static"
    cdn_base_url: str = "http://192.168.0.112:8000"
    nfc_cache_ttl: int = 300
    daily_cache_ttl: int = 60

    model_config = {"env_file": ".env"}


settings = Settings()
