#!/usr/bin/env python3
'''
Banca Examinadora Virtual - Launcher Final
Usa ambiente virtual automaticamente
'''

import subprocess
import sys
from pathlib import Path

def main():
    base_dir = Path(__file__).parent
    venv_python = base_dir / "venv_dashboard" / "bin" / "python3"
    
    print("🎓 Banca Examinadora Virtual")
    print("🚀 Iniciando dashboard...")
    
    if not venv_python.exists():
        print("❌ Ambiente virtual não encontrado!")
        print("💡 Execute: python3 INSTALAR_COMPLETO.py")
        return False
    
    try:
        subprocess.run([
            str(venv_python), 
            str(base_dir / "iniciar_dashboard_rag.py")
        ])
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False

if __name__ == "__main__":
    main()
