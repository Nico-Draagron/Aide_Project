#!/usr/bin/env python3
"""
Script para criar e configurar o banco de dados
"""
import os
import sys
from pathlib import Path

# Adicionar o diretório raiz ao Python path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from models.database import Base
from utils.logger import get_logger

logger = get_logger(__name__)

def create_database():
    """Cria o banco de dados e executa migrações"""
    
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL não encontrada no .env")
        sys.exit(1)
    
    try:
        # Conectar ao banco
        engine = create_engine(database_url)
        
        # Criar todas as tabelas
        Base.metadata.create_all(engine)
        logger.info("✅ Tabelas criadas com sucesso!")
        
        # Executar migrações SQL
        migrations_path = Path("database/migrations")
        for migration_file in sorted(migrations_path.glob("*.sql")):
            logger.info(f"Executando migração: {migration_file.name}")
            
            with open(migration_file, 'r') as f:
                sql_content = f.read()
            
            with engine.connect() as conn:
                conn.execute(text(sql_content))
                conn.commit()
        
        logger.info("✅ Migrações executadas com sucesso!")
        
        # Inserir dados iniciais
        seeds_path = Path("database/seeds")
        for seed_file in sorted(seeds_path.glob("*.sql")):
            logger.info(f"Inserindo dados: {seed_file.name}")
            
            with open(seed_file, 'r') as f:
                sql_content = f.read()
            
            with engine.connect() as conn:
                conn.execute(text(sql_content))
                conn.commit()
        
        logger.info("✅ Dados iniciais inseridos!")
        
    except Exception as e:
        logger.error(f"❌ Erro ao configurar banco: {e}")
        sys.exit(1)

if __name__ == "__main__":
    create_database()