#!/usr/bin/env python3
"""
Instalador automático de dependências para Banca Examinadora Virtual
Instala todas as dependências necessárias na primeira execução
"""

import subprocess
import sys
import os
from pathlib import Path

def install_dependencies():
    """Instala as dependências necessárias (sem escrever em stdout)."""
    requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ Arquivo requirements.txt não encontrado", file=sys.stderr, flush=True)
        return False
    
    try:
        print("📦 Instalando dependências...", file=sys.stderr, flush=True)
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
        ], stdout=sys.stderr, stderr=sys.stderr)
        print("✅ Dependências instaladas com sucesso!", file=sys.stderr, flush=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao instalar dependências: {e}", file=sys.stderr, flush=True)
        return False

def create_data_directories():
    """Cria diretórios de dados necessários"""
    base_dir = Path(__file__).parent
    dirs_to_create = [
        "data",
        "data/examinadores",
        "data/examinadores/perfis",
        "data/examinadores/prompts", 
        "data/examinadores/materiais",
        "data/examinadores/vectordb",
        "data/materiais",
        "data/materiais/documentos",
        "data/vectordb",
        "logs"
    ]
    
    for dir_path in dirs_to_create:
        full_path = base_dir / dir_path
        full_path.mkdir(parents=True, exist_ok=True)
    
    print("✅ Diretórios de dados criados", file=sys.stderr, flush=True)

def main():
    """Função principal"""
    print("🚀 Inicializando Banca Examinadora Virtual...", file=sys.stderr, flush=True)
    
    # Verificar se as dependências já estão instaladas
    try:
        # fastmcp removido - MCP não mais necessário
        import chromadb  # noqa: F401
        import sentence_transformers  # noqa: F401
        print("✅ Dependências já instaladas", file=sys.stderr, flush=True)
    except ImportError:
        print("📦 Instalando dependências necessárias...", file=sys.stderr, flush=True)
        if not install_dependencies():
            sys.exit(1)
    
    # Criar diretórios necessários
    create_data_directories()
    
    print("🎉 Sistema pronto para uso!", file=sys.stderr, flush=True)
    return True

if __name__ == "__main__":
    main()
