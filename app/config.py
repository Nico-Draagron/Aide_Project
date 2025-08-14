"""
Configuração central do projeto AIDE
Gerencia todas as variáveis de ambiente e configurações da aplicação
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from pydantic import BaseSettings, Field, validator

# Carregar variáveis de ambiente
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


class DatabaseConfig(BaseSettings):
    """Configurações do banco de dados"""

    url: str = Field(default="postgresql://localhost/aide_db", env="DATABASE_URL")
    host: str = Field(default="localhost", env="DATABASE_HOST")
    port: int = Field(default=5432, env="DATABASE_PORT")
    name: str = Field(default="aide_db", env="DATABASE_NAME")
    user: str = Field(default="aide_user", env="DATABASE_USER")
    password: str = Field(default="", env="DATABASE_PASSWORD")
    pool_size: int = Field(default=10)
    max_overflow: int = Field(default=20)
    echo: bool = Field(default=False)

    class Config:
        env_prefix = "DATABASE_"


class RedisConfig(BaseSettings):
    """Configurações do Redis"""

    url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    host: str = Field(default="localhost", env="REDIS_HOST")
    port: int = Field(default=6379, env="REDIS_PORT")
    db: int = Field(default=0, env="REDIS_DB")
    password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    decode_responses: bool = True
    socket_timeout: int = 5
    connection_pool_max_connections: int = 50

    class Config:
        env_prefix = "REDIS_"


class AIConfig(BaseSettings):
    """Configurações das APIs de IA"""

    # DeepSeek (Principal)
    deepseek_api_key: Optional[str] = Field(default=None, env="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com/v1", env="DEEPSEEK_BASE_URL"
    )
    deepseek_model: str = Field(default="deepseek-chat", env="DEEPSEEK_MODEL")
    deepseek_max_tokens: int = Field(default=2000, env="DEEPSEEK_MAX_TOKENS")
    deepseek_temperature: float = Field(default=0.7, env="DEEPSEEK_TEMPERATURE")

    # Claude (Backup)
    claude_api_key: Optional[str] = Field(default=None, env="CLAUDE_API_KEY")
    claude_model: str = Field(default="claude-3-sonnet-20240229", env="CLAUDE_MODEL")

    # OpenAI (Backup)
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4-turbo-preview", env="OPENAI_MODEL")

    # Configurações gerais de IA
    timeout: int = Field(default=30)
    max_retries: int = Field(default=3)
    fallback_enabled: bool = Field(default=True, env="ENABLE_AI_FALLBACK")

    @validator("deepseek_temperature")
    def validate_temperature(cls, v):
        if not 0 <= v <= 2:
            raise ValueError("Temperature deve estar entre 0 e 2")
        return v


class ONSConfig(BaseSettings):
    """Configurações da API do ONS"""

    base_url: str = Field(
        default="https://dados.ons.org.br/api/3", env="ONS_API_BASE_URL"
    )
    timeout: int = Field(default=30, env="ONS_API_TIMEOUT")
    max_retries: int = Field(default=3, env="ONS_MAX_RETRIES")
    cache_ttl: int = Field(default=3600, env="ONS_CACHE_TTL")

    # Endpoints principais
    endpoints: Dict[str, str] = {
        "package_list": "/action/package_list",
        "package_show": "/action/package_show",
        "resource_show": "/action/resource_show",
        "datastore_search": "/action/datastore_search",
        "datastore_search_sql": "/action/datastore_search_sql",
    }

    # Datasets prioritários
    priority_datasets: list = [
        "carga-energia",
        "geracao-fonte",
        "intercambio-regional",
        "preco-liquidacao",
        "reservatorios",
    ]


class AppConfig(BaseSettings):
    """Configurações gerais da aplicação"""

    name: str = Field(default="AIDE - Assistente ONS", env="APP_NAME")
    version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="production", env="ENVIRONMENT")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    # Segurança
    secret_key: str = Field(default="", env="SECRET_KEY")
    jwt_secret: str = Field(default="", env="JWT_SECRET_KEY")
    encryption_key: str = Field(default="", env="ENCRYPTION_KEY")
    allowed_hosts: list = Field(default=["localhost", "127.0.0.1"])

    # Streamlit
    streamlit_port: int = Field(default=8501, env="STREAMLIT_SERVER_PORT")
    streamlit_address: str = Field(default="localhost", env="STREAMLIT_SERVER_ADDRESS")
    streamlit_theme: str = Field(default="light", env="STREAMLIT_THEME")

    # Cache
    cache_enabled: bool = Field(default=True, env="ENABLE_CACHE")
    cache_default_timeout: int = Field(default=300, env="CACHE_DEFAULT_TIMEOUT")
    cache_query_timeout: int = Field(default=3600, env="CACHE_QUERY_TIMEOUT")
    cache_data_timeout: int = Field(default=86400, env="CACHE_DATA_TIMEOUT")

    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, env="ENABLE_RATE_LIMITING")
    rate_limit_per_minute: int = Field(default=60, env="RATE_LIMIT_REQUESTS_PER_MINUTE")
    rate_limit_per_hour: int = Field(default=1000, env="RATE_LIMIT_REQUESTS_PER_HOUR")

    # Upload
    max_upload_size_mb: int = Field(default=100, env="MAX_UPLOAD_SIZE_MB")
    allowed_extensions: list = Field(default=["csv", "xlsx", "xls", "json", "parquet"])

    # Monitoring
    metrics_enabled: bool = Field(default=True, env="ENABLE_METRICS")
    metrics_port: int = Field(default=9090, env="METRICS_PORT")
    performance_monitoring: bool = Field(
        default=True, env="ENABLE_PERFORMANCE_MONITORING"
    )
    error_tracking: bool = Field(default=True, env="ENABLE_ERROR_TRACKING")

    @validator("secret_key")
    def validate_secret_key(cls, v, values):
        if values.get("environment") == "production" and len(v) < 32:
            raise ValueError("Secret key deve ter pelo menos 32 caracteres em produção")
        return v


class Settings:
    """Classe principal de configurações"""

    def __init__(self):
        self.app = AppConfig()
        self.database = DatabaseConfig()
        self.redis = RedisConfig()
        self.ai = AIConfig()
        self.ons = ONSConfig()

        # Paths importantes
        self.base_dir = Path(__file__).parent.parent
        self.data_dir = self.base_dir / "data"
        self.logs_dir = self.base_dir / "logs"
        self.cache_dir = self.data_dir / "cache"
        self.uploads_dir = self.data_dir / "uploads"
        self.exports_dir = self.data_dir / "exports"

        # Criar diretórios se não existirem
        self._create_directories()

    def _create_directories(self):
        """Cria diretórios necessários"""
        for directory in [
            self.data_dir,
            self.logs_dir,
            self.cache_dir,
            self.uploads_dir,
            self.exports_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

    def get_database_url(self) -> str:
        """Retorna URL completa do banco"""
        return self.database.url

    def get_redis_url(self) -> str:
        """Retorna URL completa do Redis"""
        return self.redis.url

    def is_production(self) -> bool:
        """Verifica se está em produção"""
        return self.app.environment == "production"

    def is_development(self) -> bool:
        """Verifica se está em desenvolvimento"""
        return self.app.environment == "development"

    def get_ai_config(self) -> Dict[str, Any]:
        """Retorna configuração de IA ativa"""
        config = {
            "provider": "deepseek",
            "api_key": self.ai.deepseek_api_key,
            "base_url": self.ai.deepseek_base_url,
            "model": self.ai.deepseek_model,
            "max_tokens": self.ai.deepseek_max_tokens,
            "temperature": self.ai.deepseek_temperature,
        }

        # Adicionar fallbacks se configurados
        if self.ai.fallback_enabled:
            config["fallbacks"] = []
            if self.ai.claude_api_key:
                config["fallbacks"].append(
                    {
                        "provider": "claude",
                        "api_key": self.ai.claude_api_key,
                        "model": self.ai.claude_model,
                    }
                )
            if self.ai.openai_api_key:
                config["fallbacks"].append(
                    {
                        "provider": "openai",
                        "api_key": self.ai.openai_api_key,
                        "model": self.ai.openai_model,
                    }
                )

        return config

    def validate(self) -> bool:
        """Valida configurações essenciais"""
        errors = []

        # Verificar configurações essenciais
        if not self.database.url:
            errors.append("DATABASE_URL não configurada")

        if (
            not self.ai.deepseek_api_key
            and not self.ai.claude_api_key
            and not self.ai.openai_api_key
        ):
            errors.append("Nenhuma API de IA configurada")

        if self.is_production():
            if not self.app.secret_key:
                errors.append("SECRET_KEY não configurada para produção")
            if self.app.debug:
                errors.append("DEBUG deve ser False em produção")

        if errors:
            for error in errors:
                print(f"❌ Erro de configuração: {error}")
            return False

        return True


@lru_cache()
def get_settings() -> Settings:
    """Retorna instância única das configurações (singleton)"""
    return Settings()


# Exportar configurações
settings = get_settings()

# Constantes úteis
SUPPORTED_LANGUAGES = ["pt-BR", "en"]
DEFAULT_LANGUAGE = "pt-BR"
DATE_FORMAT = "%d/%m/%Y"
DATETIME_FORMAT = "%d/%m/%Y %H:%M:%S"
CURRENCY_SYMBOL = "R$"

# Configurações de visualização
CHART_COLORS = {
    "primary": "#1f77b4",
    "secondary": "#ff7f0e",
    "success": "#2ca02c",
    "danger": "#d62728",
    "warning": "#ff9800",
    "info": "#17a2b8",
    "light": "#f8f9fa",
    "dark": "#343a40",
}

# Mensagens padrão
DEFAULT_MESSAGES = {
    "welcome": "Bem-vindo ao AIDE - Assistente Inteligente para Dados do Setor Elétrico",
    "loading": "Processando sua solicitação...",
    "error": "Ocorreu um erro ao processar sua solicitação",
    "no_data": "Nenhum dado disponível para esta consulta",
    "rate_limit": "Você excedeu o limite de requisições. Tente novamente em alguns minutos.",
}
