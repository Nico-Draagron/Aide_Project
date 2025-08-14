"""
Sistema de logging estruturado para AIDE
Implementa logging com contexto, rotação de arquivos e métricas
"""

import json
import logging
import sys
import time
import traceback
from datetime import datetime
from functools import wraps
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Dict, Optional

import structlog
from structlog.processors import JSONRenderer, TimeStamper, add_log_level

# Importar configurações
from app.config import settings


class CustomJSONEncoder(json.JSONEncoder):
    """Encoder JSON customizado para tipos especiais"""

    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Path):
            return str(obj)
        if hasattr(obj, "__dict__"):
            return obj.__dict__
        return super().default(obj)


class PerformanceLogger:
    """Logger especializado para métricas de performance"""

    def __init__(self, logger):
        self.logger = logger
        self.metrics = {}

    def log_timing(self, operation: str, duration: float, metadata: Dict = None):
        """Registra tempo de execução de uma operação"""
        self.logger.info(
            "performance_timing",
            operation=operation,
            duration_ms=round(duration * 1000, 2),
            metadata=metadata or {},
        )

    def log_query(
        self, query_type: str, query: str, duration: float, rows_affected: int = 0
    ):
        """Registra execução de query"""
        self.logger.info(
            "database_query",
            query_type=query_type,
            duration_ms=round(duration * 1000, 2),
            rows_affected=rows_affected,
            query=query[:200] if len(query) > 200 else query,
        )

    def log_api_call(
        self,
        service: str,
        endpoint: str,
        duration: float,
        status_code: int = None,
        error: str = None,
    ):
        """Registra chamada de API"""
        log_data = {
            "api_call": service,
            "endpoint": endpoint,
            "duration_ms": round(duration * 1000, 2),
        }

        if status_code:
            log_data["status_code"] = status_code
        if error:
            log_data["error"] = error
            self.logger.error("api_call_failed", **log_data)
        else:
            self.logger.info("api_call_success", **log_data)


class AIDELogger:
    """Logger principal do sistema AIDE"""

    def __init__(self, name: str = "aide", level: str = None):
        self.name = name
        self.level = level or settings.app.log_level
        self.log_dir = settings.logs_dir
        self.setup_logging()
        self.performance = PerformanceLogger(self.logger)

    def setup_logging(self):
        """Configura o sistema de logging"""
        # Criar diretório de logs
        self.log_dir.mkdir(exist_ok=True)

        # Configurar processadores structlog
        processors = [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            TimeStamper(fmt="iso", utc=False),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
        ]

        # Adicionar renderizador baseado no ambiente
        if settings.is_development():
            # Desenvolvimento: formato colorido e legível
            processors.append(structlog.dev.ConsoleRenderer())
        else:
            # Produção: formato JSON
            processors.append(
                JSONRenderer(serializer=lambda x: json.dumps(x, cls=CustomJSONEncoder))
            )

        # Configurar structlog
        structlog.configure(
            processors=processors,
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

        # Configurar handlers
        self._setup_handlers()

        # Obter logger
        self.logger = structlog.get_logger(self.name)

    def _setup_handlers(self):
        """Configura handlers de logging"""
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, self.level.upper()))

        # Remover handlers existentes
        root_logger.handlers = []

        # Handler para console
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, self.level.upper()))

        # Handler para arquivo principal (rotação por tamanho)
        main_log_file = self.log_dir / f"{self.name}.log"
        file_handler = RotatingFileHandler(
            main_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.INFO)

        # Handler para erros (rotação diária)
        error_log_file = self.log_dir / f"{self.name}_error.log"
        error_handler = TimedRotatingFileHandler(
            error_log_file,
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )
        error_handler.setLevel(logging.ERROR)

        # Formato para arquivos
        if settings.is_production():
            formatter = logging.Formatter("%(message)s")
        else:
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )

        file_handler.setFormatter(formatter)
        error_handler.setFormatter(formatter)

        # Adicionar handlers
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(error_handler)

        # Handler específico para métricas (se habilitado)
        if settings.app.metrics_enabled:
            metrics_log_file = self.log_dir / f"{self.name}_metrics.log"
            metrics_handler = TimedRotatingFileHandler(
                metrics_log_file,
                when="midnight",
                interval=1,
                backupCount=7,
                encoding="utf-8",
            )
            metrics_handler.setLevel(logging.INFO)
            metrics_handler.setFormatter(formatter)

            # Criar logger específico para métricas
            metrics_logger = logging.getLogger(f"{self.name}.metrics")
            metrics_logger.addHandler(metrics_handler)
            metrics_logger.setLevel(logging.INFO)

    def bind(self, **kwargs) -> "AIDELogger":
        """Adiciona contexto ao logger"""
        self.logger = self.logger.bind(**kwargs)
        return self

    def unbind(self, *keys) -> "AIDELogger":
        """Remove contexto do logger"""
        self.logger = self.logger.unbind(*keys)
        return self

    # Métodos de logging padrão
    def debug(self, message: str, **kwargs):
        self.logger.debug(message, **kwargs)

    def info(self, message: str, **kwargs):
        self.logger.info(message, **kwargs)

    def warning(self, message: str, **kwargs):
        self.logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs):
        self.logger.error(message, **kwargs)

    def critical(self, message: str, **kwargs):
        self.logger.critical(message, **kwargs)

    # Métodos especializados
    def log_request(
        self,
        method: str,
        path: str,
        params: Dict = None,
        user_id: str = None,
        session_id: str = None,
    ):
        """Registra requisição HTTP"""
        self.info(
            "http_request",
            method=method,
            path=path,
            params=params or {},
            user_id=user_id,
            session_id=session_id,
        )

    def log_response(self, status_code: int, duration: float, size: int = None):
        """Registra resposta HTTP"""
        self.info(
            "http_response",
            status_code=status_code,
            duration_ms=round(duration * 1000, 2),
            response_size=size,
        )

    def log_exception(self, exc: Exception, context: Dict = None):
        """Registra exceção com contexto"""
        self.error(
            "exception_caught",
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            traceback=traceback.format_exc(),
            context=context or {},
        )

    def log_user_action(self, action: str, user_id: str, details: Dict = None):
        """Registra ação do usuário"""
        self.info("user_action", action=action, user_id=user_id, details=details or {})

    def log_ai_interaction(
        self,
        provider: str,
        prompt: str,
        response: str,
        tokens_used: int = None,
        duration: float = None,
    ):
        """Registra interação com IA"""
        self.info(
            "ai_interaction",
            provider=provider,
            prompt_length=len(prompt),
            response_length=len(response),
            tokens_used=tokens_used,
            duration_ms=round(duration * 1000, 2) if duration else None,
        )

    def log_cache_hit(self, key: str, cache_type: str = "redis"):
        """Registra cache hit"""
        self.debug("cache_hit", key=key, cache_type=cache_type)

    def log_cache_miss(self, key: str, cache_type: str = "redis"):
        """Registra cache miss"""
        self.debug("cache_miss", key=key, cache_type=cache_type)


# Decoradores úteis
def log_execution_time(logger: Optional[AIDELogger] = None):
    """Decorador para medir tempo de execução"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            _logger = logger or get_logger(func.__module__)

            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time

                _logger.performance.log_timing(
                    operation=f"{func.__module__}.{func.__name__}",
                    duration=duration,
                    metadata={"args_count": len(args), "kwargs_count": len(kwargs)},
                )

                return result

            except Exception as e:
                duration = time.time() - start_time
                _logger.log_exception(
                    e,
                    context={
                        "function": func.__name__,
                        "module": func.__module__,
                        "duration": duration,
                    },
                )
                raise

        return wrapper

    return decorator


def log_errors(logger: Optional[AIDELogger] = None):
    """Decorador para capturar e logar erros"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            _logger = logger or get_logger(func.__module__)

            try:
                return func(*args, **kwargs)
            except Exception as e:
                _logger.log_exception(
                    e,
                    context={
                        "function": func.__name__,
                        "module": func.__module__,
                        "args": str(args)[:200],
                        "kwargs": str(kwargs)[:200],
                    },
                )
                raise

        return wrapper

    return decorator


# Cache de loggers
_logger_cache: Dict[str, AIDELogger] = {}


def get_logger(name: str = "aide") -> AIDELogger:
    """
    Obtém ou cria um logger

    Args:
        name: Nome do logger (geralmente __name__ do módulo)

    Returns:
        Instância de AIDELogger
    """
    if name not in _logger_cache:
        _logger_cache[name] = AIDELogger(name)
    return _logger_cache[name]


def setup_logging():
    """Configura logging global da aplicação"""
    # Logger principal
    main_logger = get_logger("aide")
    main_logger.info(
        "logging_initialized",
        environment=settings.app.environment,
        log_level=settings.app.log_level,
        log_dir=str(settings.logs_dir),
    )

    # Configurar logging de bibliotecas externas
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("streamlit").setLevel(logging.WARNING)

    return main_logger


# Criar logger padrão
logger = get_logger(__name__)
