#!/usr/bin/env python3
"""
Launcher Simples - Dashboard RAG
Banca Examinadora Virtual

Script simplificado para iniciar o dashboard rapidamente.
"""

import sys
from pathlib import Path

# Adicionar diretório atual ao path
sys.path.insert(0, str(Path(__file__).parent))

def main():
    """Executa o inicializador completo do dashboard"""
    try:
        from iniciar_dashboard_rag import main as dashboard_main
        return dashboard_main()
    except ImportError:
        print("❌ Arquivo iniciar_dashboard_rag.py não encontrado")
        return False
    except Exception as e:
        print(f"❌ Erro ao executar dashboard: {e}")
        return False

if __name__ == "__main__":
    print("🎓 Banca Examinadora Virtual - Dashboard RAG")
    print("=" * 50)
    sucesso = main()
    sys.exit(0 if sucesso else 1)
