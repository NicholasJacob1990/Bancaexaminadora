#!/usr/bin/env python3
"""
Instalador do Dashboard RAG - Banca Examinadora Virtual
Configura o sistema para uso standalone independente do Claude Desktop
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def criar_script_execucao():
    """Cria script executável para o sistema operacional"""
    base_dir = Path(__file__).parent
    sistema = platform.system().lower()
    
    if sistema == "windows":
        # Script .bat para Windows
        script_content = f"""@echo off
cd /d "{base_dir}"
python dashboard.py
pause
"""
        script_path = base_dir / "Dashboard_RAG.bat"
        script_path.write_text(script_content, encoding='utf-8')
        print(f"✅ Script Windows criado: {script_path}")
        
    else:
        # Script .sh para macOS/Linux
        script_content = f"""#!/bin/bash
cd "{base_dir}"
python3 dashboard.py
"""
        script_path = base_dir / "Dashboard_RAG.sh"
        script_path.write_text(script_content)
        script_path.chmod(0o755)  # Tornar executável
        print(f"✅ Script Unix criado: {script_path}")
    
    return script_path

def criar_atalho_desktop():
    """Cria atalho na área de trabalho"""
    try:
        base_dir = Path(__file__).parent
        sistema = platform.system().lower()
        
        if sistema == "darwin":  # macOS
            desktop = Path.home() / "Desktop"
            atalho_path = desktop / "Dashboard RAG.command"
            
            atalho_content = f"""#!/bin/bash
cd "{base_dir}"
python3 dashboard.py
"""
            atalho_path.write_text(atalho_content)
            atalho_path.chmod(0o755)
            print(f"✅ Atalho macOS criado: {atalho_path}")
            
        elif sistema == "windows":
            # Para Windows, criar arquivo .bat na área de trabalho
            desktop = Path.home() / "Desktop"
            atalho_path = desktop / "Dashboard RAG.bat"
            
            atalho_content = f"""@echo off
cd /d "{base_dir}"
python dashboard.py
pause
"""
            atalho_path.write_text(atalho_content, encoding='utf-8')
            print(f"✅ Atalho Windows criado: {atalho_path}")
            
        else:  # Linux
            desktop = Path.home() / "Desktop"
            atalho_path = desktop / "Dashboard_RAG.desktop"
            
            atalho_content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name=Dashboard RAG
Comment=Banca Examinadora Virtual
Exec=python3 "{base_dir}/dashboard.py"
Icon={base_dir}/dashboard_icon.png
Terminal=true
Categories=Education;
"""
            atalho_path.write_text(atalho_content)
            atalho_path.chmod(0o755)
            print(f"✅ Atalho Linux criado: {atalho_path}")
            
    except Exception as e:
        print(f"⚠️ Não foi possível criar atalho na área de trabalho: {e}")

def instalar_dependencias():
    """Instala todas as dependências necessárias"""
    print("📦 Instalando dependências do sistema...")
    
    requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ Arquivo requirements.txt não encontrado")
        return False
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
        ])
        print("✅ Dependências instaladas com sucesso!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao instalar dependências: {e}")
        return False

def main():
    """Função principal de instalação"""
    print("🚀 Instalador Dashboard RAG - Banca Examinadora Virtual")
    print("=" * 60)
    
    try:
        # 1. Instalar dependências
        if not instalar_dependencias():
            print("❌ Falha na instalação de dependências")
            return False
        
        # 2. Criar scripts de execução
        script_path = criar_script_execucao()
        
        # 3. Criar atalho na área de trabalho
        criar_atalho_desktop()
        
        # 4. Mostrar instruções finais
        print("\n" + "=" * 60)
        print("🎉 INSTALAÇÃO CONCLUÍDA COM SUCESSO!")
        print("=" * 60)
        print("📋 Como usar:")
        print("   1. Execute o arquivo 'dashboard.py'")
        print("   2. Ou use o atalho criado na área de trabalho")
        print("   3. Ou execute o script específico do seu sistema")
        print("\n🌐 O dashboard será aberto em: http://localhost:5001")
        print("\n📚 Funcionalidades disponíveis:")
        print("   • Gerenciamento completo de examinadores")
        print("   • Upload e processamento RAG de documentos")
        print("   • Busca semântica inteligente")
        print("   • Interface web moderna e intuitiva")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"❌ Erro durante instalação: {e}")
        return False

if __name__ == "__main__":
    sucesso = main()
    sys.exit(0 if sucesso else 1)
