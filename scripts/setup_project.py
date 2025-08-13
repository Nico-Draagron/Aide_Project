#!/usr/bin/env python3
"""
Script de setup inicial do projeto AIDE
"""
import os
import subprocess
import sys
from pathlib import Path

def create_virtual_environment():
    """Cria ambiente virtual Python"""
    print("🐍 Criando ambiente virtual...")
    subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
    print("✅ Ambiente virtual criado!")

def install_dependencies():
    """Instala dependências"""
    print("📦 Instalando dependências...")
    
    # Ativar venv e instalar
    if os.name == 'nt':  # Windows
        pip_path = "venv\\Scripts\\pip"
    else:  # Unix/Linux/MacOS
        pip_path = "venv/bin/pip"
    
    subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
    subprocess.run([pip_path, "install", "-r", "requirements-dev.txt"], check=True)
    print("✅ Dependências instaladas!")

def setup_environment_file():
    """Cria arquivo .env se não existir"""
    if not Path(".env").exists():
        print("🔧 Criando arquivo .env...")
        import shutil
        shutil.copy(".env.example", ".env")
        print("✅ Arquivo .env criado! Configure as variáveis necessárias.")
    else:
        print("ℹ️  Arquivo .env já existe.")

def setup_git_hooks():
    """Configura git hooks para qualidade de código"""
    print("🔗 Configurando git hooks...")
    subprocess.run(["pre-commit", "install"], check=True)
    print("✅ Git hooks configurados!")

def create_directories():
    """Cria diretórios necessários"""
    directories = [
        "logs",
        "data/cache",
        "data/exports",
        "data/uploads",
        "assets/images/screenshots",
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✅ Diretórios criados!")

def main():
    """Função principal"""
    print("🚀 Iniciando setup do projeto AIDE...")
    
    try:
        create_virtual_environment()
        install_dependencies()
        setup_environment_file()
        create_directories()
        # setup_git_hooks()  # Opcional
        
        print("\n🎉 Setup concluído com sucesso!")
        print("\n📋 Próximos passos:")
        print("1. Configure o arquivo .env com suas credenciais")
        print("2. Execute: docker-compose up -d postgres redis")
        print("3. Execute: python scripts/create_database.py")
        print("4. Execute: streamlit run app/main.py")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro durante o setup: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()