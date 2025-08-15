#!/usr/bin/env python3
"""
Dashboard RAG com Ambiente Virtual
Banca Examinadora Virtual - Launcher que usa ambiente virtual automaticamente
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """Executa o dashboard usando o ambiente virtual"""
    base_dir = Path(__file__).parent
    venv_python = base_dir / "venv_dashboard" / "bin" / "python3"
    
    print("🎓 Banca Examinadora Virtual - Dashboard RAG")
    print("=" * 50)
    
    # Verificar se ambiente virtual existe
    if not venv_python.exists():
        print("❌ Ambiente virtual não encontrado!")
        print("💡 Execute primeiro: python3 -m venv venv_dashboard")
        print("💡 Depois: ./venv_dashboard/bin/pip install -r requirements.txt")
        return False
    
    # Executar dashboard com ambiente virtual
    try:
        print("🚀 Iniciando dashboard com ambiente virtual...")
        subprocess.run([
            str(venv_python), 
            str(base_dir / "iniciar_dashboard_rag.py")
        ], check=True)
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao executar dashboard: {e}")
        return False
    except KeyboardInterrupt:
        print("\n🛑 Dashboard interrompido pelo usuário")
        return True
    
    return True

if __name__ == "__main__":
    sucesso = main()
    sys.exit(0 if sucesso else 1)
