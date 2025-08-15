#!/usr/bin/env python3
'''
Instalador Automático - Banca Examinadora Virtual
Instala dependências e cria aplicativo nativo
'''

import subprocess
import sys
from pathlib import Path

def main():
    print("🎓 Banca Examinadora Virtual - Instalador")
    print("=" * 50)
    
    base_dir = Path(__file__).parent
    
    try:
        # Instalar dependências
        print("📦 Instalando dependências...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", 
            str(base_dir / "requirements.txt")
        ])
        
        # Marcar como instalado
        (base_dir / ".deps_installed").touch()
        
        # Criar aplicativo nativo
        from criar_app_nativo import main as criar_app
        criar_app()
        
        print("\n🎉 Instalação concluída!")
        print("📱 Use o aplicativo criado para iniciar o sistema")
        
    except Exception as e:
        print(f"❌ Erro na instalação: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()
