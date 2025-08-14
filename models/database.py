"""
Modelos de banco de dados SQLAlchemy para AIDE
Define todas as tabelas e relacionamentos do sistema
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    DECIMAL,
    JSON,
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    Time,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship, sessionmaker
from sqlalchemy.sql import func

# Base para todos os modelos
Base = declarative_base()


# Enums
class QueryStatus(PyEnum):
    """Status de uma query"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class DataSourceType(PyEnum):
    """Tipo de fonte de dados"""

    ONS_API = "ons_api"
    MANUAL_UPLOAD = "manual_upload"
    SCHEDULED_IMPORT = "scheduled_import"
    EXTERNAL_API = "external_api"


class ChartType(PyEnum):
    """Tipos de gráficos suportados"""

    TIMESERIES = "timeseries"
    BAR = "bar"
    PIE = "pie"
    SCATTER = "scatter"
    HEATMAP = "heatmap"
    MAP = "map"
    TABLE = "table"
    COMPARISON = "comparison"
    RANKING = "ranking"


class UserRole(PyEnum):
    """Papéis de usuário"""

    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"
    GUEST = "guest"


# Mixins
class TimestampMixin:
    """Mixin para adicionar timestamps"""

    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class SoftDeleteMixin:
    """Mixin para soft delete"""

    deleted_at = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)


# Tabelas principais


class Dataset(Base, TimestampMixin, SoftDeleteMixin):
    """Datasets disponíveis no sistema"""

    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    external_id = Column(String(100), unique=True, nullable=True)
    name = Column(String(255), nullable=False, index=True)
    display_name = Column(String(255), nullable=False)
    description = Column(Text)
    source_type = Column(
        Enum(DataSourceType), nullable=False, default=DataSourceType.ONS_API
    )
    source_url = Column(String(500))

    # Metadados
    metadata = Column(JSONB, default={})
    fields_schema = Column(JSONB, default={})  # Esquema dos campos
    tags = Column(ARRAY(String), default=[])
    category = Column(String(100))

    # Informações de atualização
    last_updated = Column(DateTime(timezone=True))
    update_frequency = Column(String(50))  # daily, weekly, monthly
    next_update = Column(DateTime(timezone=True))

    # Estatísticas
    row_count = Column(BigInteger, default=0)
    size_bytes = Column(BigInteger, default=0)

    # Configurações
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=True)
    priority = Column(Integer, default=0)  # Para ordenação

    # Relacionamentos
    data_records = relationship(
        "DataRecord", back_populates="dataset", cascade="all, delete-orphan"
    )
    queries = relationship("QueryHistory", back_populates="dataset")

    __table_args__ = (
        Index("idx_dataset_name", "name"),
        Index("idx_dataset_category", "category"),
        Index("idx_dataset_active", "is_active"),
    )


class DataRecord(Base, TimestampMixin):
    """Registros de dados processados"""

    __tablename__ = "data_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    dataset_id = Column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )

    # Dimensões temporais
    period_start = Column(Date)
    period_end = Column(Date)
    year = Column(Integer)
    month = Column(Integer)
    day = Column(Integer)
    hour = Column(Integer)

    # Dimensões geográficas
    region = Column(String(100), index=True)
    state = Column(String(2))
    city = Column(String(100))
    subsystem = Column(String(50))  # Norte, Nordeste, Sul, Sudeste/Centro-Oeste

    # Métricas
    metric_type = Column(String(100), index=True)
    metric_name = Column(String(255))
    value = Column(DECIMAL(20, 6))
    unit = Column(String(50))

    # Dados adicionais
    raw_data = Column(JSONB, default={})
    processed_data = Column(JSONB, default={})
    quality_score = Column(Float)  # 0-1 indicador de qualidade do dado

    # Relacionamento
    dataset = relationship("Dataset", back_populates="data_records")

    __table_args__ = (
        Index("idx_data_temporal", "dataset_id", "period_start", "period_end"),
        Index("idx_data_geographic", "dataset_id", "region", "subsystem"),
        Index("idx_data_metric", "dataset_id", "metric_type"),
        Index("idx_data_year_month", "year", "month"),
    )


class User(Base, TimestampMixin, SoftDeleteMixin):
    """Usuários do sistema"""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uuid = Column(
        String(36), default=lambda: str(uuid.uuid4()), unique=True, nullable=False
    )

    # Informações básicas
    email = Column(String(255), unique=True, nullable=True, index=True)
    username = Column(String(100), unique=True, nullable=True, index=True)
    full_name = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)

    # Autenticação
    password_hash = Column(String(255))
    api_key = Column(String(100), unique=True)

    # Configurações
    preferences = Column(JSONB, default={})
    language = Column(String(10), default="pt-BR")
    timezone = Column(String(50), default="America/Sao_Paulo")

    # Controle de acesso
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime(timezone=True))
    login_count = Column(Integer, default=0)

    # Rate limiting
    daily_query_count = Column(Integer, default=0)
    monthly_query_count = Column(Integer, default=0)
    last_query_reset = Column(Date)

    # Relacionamentos
    sessions = relationship(
        "ChatSession", back_populates="user", cascade="all, delete-orphan"
    )
    queries = relationship("QueryHistory", back_populates="user")
    exports = relationship("ExportHistory", back_populates="user")


class ChatSession(Base, TimestampMixin):
    """Sessões de chat"""

    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)

    # Informações da sessão
    title = Column(String(255))
    summary = Column(Text)
    context = Column(JSONB, default={})

    # Estatísticas
    message_count = Column(Integer, default=0)
    query_count = Column(Integer, default=0)
    last_activity = Column(DateTime(timezone=True), default=func.now())

    # Estado
    is_active = Column(Boolean, default=True)
    ended_at = Column(DateTime(timezone=True))
    end_reason = Column(String(100))  # user_ended, timeout, error

    # Relacionamentos
    user = relationship("User", back_populates="sessions")
    messages = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    )
    queries = relationship("QueryHistory", back_populates="session")


class ChatMessage(Base, TimestampMixin):
    """Histórico de mensagens do chat"""

    __tablename__ = "chat_messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(
        Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False
    )

    # Conteúdo
    message_type = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)

    # Metadados
    metadata = Column(JSONB, default={})
    tokens_used = Column(Integer)
    processing_time_ms = Column(Integer)

    # Referências
    query_id = Column(Integer, ForeignKey("query_history.id", ondelete="SET NULL"))
    parent_message_id = Column(
        BigInteger, ForeignKey("chat_messages.id", ondelete="SET NULL")
    )

    # Feedback
    rating = Column(Integer)  # 1-5
    feedback = Column(Text)

    # Relacionamentos
    session = relationship("ChatSession", back_populates="messages")
    query = relationship("QueryHistory", foreign_keys=[query_id])

    __table_args__ = (Index("idx_chat_session", "session_id", "created_at"),)


class QueryHistory(Base, TimestampMixin):
    """Histórico de queries executadas"""

    __tablename__ = "query_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    query_id = Column(String(64), unique=True, nullable=False, index=True)

    # Contexto
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="SET NULL"))
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="SET NULL"))

    # Query original
    original_query = Column(Text, nullable=False)
    interpreted_query = Column(Text)
    query_intent = Column(JSONB, default={})  # Intenções identificadas

    # Execução
    sql_query = Column(Text)
    execution_plan = Column(JSONB, default={})
    status = Column(Enum(QueryStatus), default=QueryStatus.PENDING, nullable=False)

    # Performance
    execution_time_ms = Column(Integer)
    rows_returned = Column(Integer)
    cache_hit = Column(Boolean, default=False)

    # Resultados
    result_summary = Column(JSONB, default={})
    chart_config = Column(JSONB, default={})
    insights = Column(JSONB, default=[])

    # Erro (se houver)
    error_message = Column(Text)
    error_details = Column(JSONB, default={})

    # AI Provider usado
    ai_provider = Column(String(50))
    ai_model = Column(String(100))
    ai_tokens_used = Column(Integer)

    # Relacionamentos
    user = relationship("User", back_populates="queries")
    session = relationship("ChatSession", back_populates="queries")
    dataset = relationship("Dataset", back_populates="queries")

    __table_args__ = (
        Index("idx_query_user", "user_id", "created_at"),
        Index("idx_query_status", "status"),
        Index("idx_query_dataset", "dataset_id"),
    )


class QueryCache(Base, TimestampMixin):
    """Cache de queries"""

    __tablename__ = "query_cache"

    id = Column(Integer, primary_key=True, autoincrement=True)
    query_hash = Column(String(64), unique=True, nullable=False, index=True)

    # Query
    original_query = Column(Text, nullable=False)
    normalized_query = Column(Text)

    # Dados cacheados
    sql_query = Column(Text)
    result_data = Column(JSONB)
    chart_config = Column(JSONB)
    insights = Column(JSONB)

    # Controle de cache
    ttl_seconds = Column(Integer, default=3600)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    hit_count = Column(Integer, default=0)
    last_accessed = Column(DateTime(timezone=True), default=func.now())

    # Metadados
    dataset_ids = Column(ARRAY(Integer))
    tags = Column(ARRAY(String))

    __table_args__ = (
        Index("idx_cache_hash", "query_hash"),
        Index("idx_cache_expiry", "expires_at"),
    )


class ExportHistory(Base, TimestampMixin):
    """Histórico de exportações"""

    __tablename__ = "export_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    export_id = Column(
        String(36), default=lambda: str(uuid.uuid4()), unique=True, nullable=False
    )

    # Contexto
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    query_id = Column(String(64))

    # Detalhes da exportação
    export_type = Column(String(20))  # csv, excel, pdf, json
    file_name = Column(String(255))
    file_size = Column(BigInteger)
    file_path = Column(String(500))

    # Conteúdo
    data_summary = Column(JSONB, default={})
    row_count = Column(Integer)
    column_count = Column(Integer)

    # Status
    status = Column(
        String(20), default="pending"
    )  # pending, processing, completed, failed
    error_message = Column(Text)

    # Download
    download_count = Column(Integer, default=0)
    last_downloaded = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))

    # Relacionamento
    user = relationship("User", back_populates="exports")


class SystemMetrics(Base, TimestampMixin):
    """Métricas do sistema"""

    __tablename__ = "system_metrics"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    metric_type = Column(String(100), nullable=False, index=True)
    metric_name = Column(String(255), nullable=False)

    # Valores
    value = Column(Float)
    unit = Column(String(50))

    # Contexto
    component = Column(String(100))  # api, database, cache, ai_service
    tags = Column(JSONB, default={})

    # Timestamp específico da métrica
    metric_timestamp = Column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        Index("idx_metrics_type_time", "metric_type", "metric_timestamp"),
        Index("idx_metrics_component", "component"),
    )


class AIPromptTemplate(Base, TimestampMixin):
    """Templates de prompts para IA"""

    __tablename__ = "ai_prompt_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    category = Column(String(50))  # query_analysis, insight_generation, error_handling

    # Template
    system_prompt = Column(Text)
    user_prompt_template = Column(Text)

    # Configurações
    variables = Column(JSONB, default=[])  # Lista de variáveis esperadas
    ai_provider = Column(String(50))  # deepseek, claude, openai, any
    model_preferences = Column(JSONB, default={})

    # Controle
    is_active = Column(Boolean, default=True)
    version = Column(Integer, default=1)

    # Performance
    usage_count = Column(Integer, default=0)
    success_rate = Column(Float)
    avg_response_time_ms = Column(Float)


# Funções auxiliares para criação de engine e sessão
def create_database_engine(database_url: str = None):
    """Cria engine do banco de dados"""
    from app.config import settings

    url = database_url or settings.get_database_url()

    engine = create_engine(
        url,
        pool_size=settings.database.pool_size,
        max_overflow=settings.database.max_overflow,
        echo=settings.database.echo,
        pool_pre_ping=True,  # Verifica conexão antes de usar
        connect_args={
            "connect_timeout": 10,
            "options": "-c timezone=America/Sao_Paulo",
        },
    )

    return engine


def create_session_factory(engine=None):
    """Cria factory de sessões"""
    if engine is None:
        engine = create_database_engine()

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    return SessionLocal


def init_database(engine=None):
    """Inicializa banco de dados"""
    if engine is None:
        engine = create_database_engine()

    # Criar todas as tabelas
    Base.metadata.create_all(bind=engine)

    return engine


# Instância global da sessão (será configurada na inicialização)
SessionLocal = None


def get_db():
    """Dependency para obter sessão do banco"""
    global SessionLocal

    if SessionLocal is None:
        SessionLocal = create_session_factory()

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Exportar todos os modelos
__all__ = [
    "Base",
    "Dataset",
    "DataRecord",
    "User",
    "ChatSession",
    "ChatMessage",
    "QueryHistory",
    "QueryCache",
    "ExportHistory",
    "SystemMetrics",
    "AIPromptTemplate",
    "QueryStatus",
    "DataSourceType",
    "ChartType",
    "UserRole",
    "create_database_engine",
    "create_session_factory",
    "init_database",
    "get_db",
]
