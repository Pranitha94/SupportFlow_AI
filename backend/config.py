from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://supportflow:local_only@127.0.0.1:5433/supportflow?connect_timeout=5'
    demo_mode: bool = False
    jwt_secret: str = ''
    jwt_issuer: str = 'supportflow'
    # Comma-separated exact edge-proxy IPs; empty means trust no headers.
    trusted_proxy_ips: str = ''
    ai_provider: str = 'demo'
    ollama_url: str = 'http://localhost:11434'
    ollama_model: str = 'llama3.2'
    @model_validator(mode='after')
    def safe(self):
        if not self.demo_mode and (len(self.jwt_secret)<32 or self.jwt_secret.startswith('local-') or 'local_only' in self.database_url):
            raise ValueError('Non-demo mode requires a private 32+ character JWT_SECRET and database credentials')
        if self.demo_mode and not self.jwt_secret:
            self.jwt_secret = 'local-demo-only-not-a-production-secret'
        return self
settings=Settings()
