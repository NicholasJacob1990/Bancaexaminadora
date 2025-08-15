#!/usr/bin/env python3
"""
Instalador Completo - Banca Examinadora Virtual
Resolve problemas de ambiente Python gerenciado (PEP 668) usando ambiente virtual
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def criar_ambiente_virtual():
    """Cria ambiente virtual se não existir"""
    base_dir = Path(__file__).parent
    venv_dir = base_dir / "venv_dashboard"
    
    if venv_dir.exists():
        print("✅ Ambiente virtual já existe")
        return True
    
    print("📦 Criando ambiente virtual...")
    try:
        subprocess.run([
            sys.executable, "-m", "venv", str(venv_dir)
        ], check=True)
        print("✅ Ambiente virtual criado com sucesso!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao criar ambiente virtual: {e}")
        return False

def instalar_dependencias():
    """Instala dependências no ambiente virtual"""
    base_dir = Path(__file__).parent
    venv_pip = base_dir / "venv_dashboard" / "bin" / "pip"
    requirements_file = base_dir / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ Arquivo requirements.txt não encontrado")
        return False
    
    print("📦 Instalando dependências no ambiente virtual...")
    try:
        subprocess.run([
            str(venv_pip), "install", "-r", str(requirements_file)
        ], check=True)
        print("✅ Dependências instaladas com sucesso!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao instalar dependências: {e}")
        return False

def criar_launcher_final():
    """Cria launcher final que usa o ambiente virtual"""
    base_dir = Path(__file__).parent
    
    launcher_content = f"""#!/usr/bin/env python3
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
        print(f"❌ Erro: {{e}}")
        return False

if __name__ == "__main__":
    main()
"""
    
    launcher_path = base_dir / "INICIAR_DASHBOARD.py"
    launcher_path.write_text(launcher_content)
    launcher_path.chmod(0o755)
    
    print(f"✅ Launcher criado: {launcher_path}")
    return launcher_path

def criar_app_nativo_venv():
    """Atualiza aplicativo nativo para usar ambiente virtual"""
    base_dir = Path(__file__).parent
    sistema = platform.system().lower()
    
    if sistema == "darwin":  # macOS
        app_dir = Path.home() / "Applications" / "Banca Examinadora Virtual.app"
        macos_dir = app_dir / "Contents" / "MacOS"
        
        if not macos_dir.exists():
            print("⚠️ Aplicativo nativo não encontrado. Criando...")
            macos_dir.mkdir(parents=True, exist_ok=True)
        
        # Script executável atualizado
        script_content = f"""#!/bin/bash
# Banca Examinadora Virtual - Launcher com venv
cd "{base_dir}"

# Verificar ambiente virtual
if [ ! -f "venv_dashboard/bin/python3" ]; then
    osascript -e 'display dialog "Ambiente virtual não encontrado. Execute INSTALAR_COMPLETO.py primeiro." buttons {{"OK"}} default button "OK"'
    exit 1
fi

# Executar com ambiente virtual
osascript -e 'display notification "Iniciando Dashboard RAG..." with title "Banca Examinadora Virtual"'
./venv_dashboard/bin/python3 iniciar_dashboard_rag.py
"""
        
        script_path = macos_dir / "BancaExaminadora"
        script_path.write_text(script_content)
        script_path.chmod(0o755)
        
        print(f"✅ Aplicativo nativo atualizado: {app_dir}")
        return app_dir
    
    return None

def main():
    """Função principal de instalação"""
    print("🚀 INSTALADOR COMPLETO - Banca Examinadora Virtual")
    print("=" * 60)
    print("🔧 Resolvendo problemas de ambiente Python gerenciado...")
    print()
    
    try:
        # 1. Criar ambiente virtual
        if not criar_ambiente_virtual():
            return False
        
        # 2. Instalar dependências
        if not instalar_dependencias():
            return False
        
        # 3. Criar launcher final
        launcher_path = criar_launcher_final()
        
        # 4. Atualizar app nativo
        app_path = criar_app_nativo_venv()
        
        print("\n" + "=" * 60)
        print("🎉 INSTALAÇÃO CONCLUÍDA COM SUCESSO!")
        print("=" * 60)
        
        print("📱 Como usar:")
        print(f"   1. Execute: python3 INICIAR_DASHBOARD.py")
        if app_path:
            print(f"   2. Ou use o app: {app_path}")
        print("   3. Dashboard em: http://localhost:5001")
        
        print("\n✅ Problemas resolvidos:")
        print("   • Ambiente virtual criado")
        print("   • Dependências instaladas isoladamente")
        print("   • Launcher atualizado para usar venv")
        print("   • Compatível com macOS gerenciado")
        
        print("\n🎯 Teste agora:")
        print("   python3 INICIAR_DASHBOARD.py")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"❌ Erro durante instalação: {e}")
        return False

if __name__ == "__main__":
    sucesso = main()
    sys.exit(0 if sucesso else 1)
