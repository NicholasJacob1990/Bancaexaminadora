#!/usr/bin/env python3
"""
Criador de App Nativo - Banca Examinadora Virtual
Cria um aplicativo nativo com ícone para instalação e uso simplificado
"""

import os
import sys
import shutil
import subprocess
import platform
from pathlib import Path
import tempfile

def detectar_sistema():
    """Detecta o sistema operacional"""
    sistema = platform.system().lower()
    return sistema

def criar_app_macos():
    """Cria aplicativo .app para macOS"""
    base_dir = Path(__file__).parent
    app_name = "Banca Examinadora Virtual"
    app_dir = Path.home() / "Applications" / f"{app_name}.app"
    
    print(f"🍎 Criando aplicativo macOS: {app_dir}")
    
    # Estrutura do .app
    contents_dir = app_dir / "Contents"
    macos_dir = contents_dir / "MacOS"
    resources_dir = contents_dir / "Resources"
    
    # Criar diretórios
    macos_dir.mkdir(parents=True, exist_ok=True)
    resources_dir.mkdir(parents=True, exist_ok=True)
    
    # Criar Info.plist
    info_plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>BancaExaminadora</string>
    <key>CFBundleIdentifier</key>
    <string>com.bancaexaminadora.dashboard</string>
    <key>CFBundleName</key>
    <string>{app_name}</string>
    <key>CFBundleDisplayName</key>
    <string>{app_name}</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundleIconFile</key>
    <string>app_icon</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.12</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>"""
    
    (contents_dir / "Info.plist").write_text(info_plist)
    
    # Criar script executável
    script_executavel = f"""#!/bin/bash
# Banca Examinadora Virtual - Launcher
cd "{base_dir}"

# Verificar se Python está disponível
if ! command -v python3 &> /dev/null; then
    osascript -e 'display dialog "Python 3 é necessário para executar este aplicativo. Por favor, instale Python 3." buttons {{"OK"}} default button "OK"'
    exit 1
fi

# Instalar dependências se necessário
if [ ! -f ".deps_installed" ]; then
    osascript -e 'display notification "Instalando dependências..." with title "Banca Examinadora Virtual"'
    python3 -m pip install -r requirements.txt
    touch .deps_installed
fi

# Executar aplicativo
osascript -e 'display notification "Iniciando Dashboard RAG..." with title "Banca Examinadora Virtual"'
python3 iniciar_dashboard_rag.py
"""
    
    script_path = macos_dir / "BancaExaminadora"
    script_path.write_text(script_executavel)
    script_path.chmod(0o755)
    
    # Copiar ícone
    icon_source = base_dir / "dashboard_icon.png"
    if icon_source.exists():
        # Converter PNG para ICNS (ícone macOS)
        try:
            # Criar ícone temporário
            with tempfile.NamedTemporaryFile(suffix='.iconset', delete=False) as tmp:
                iconset_dir = Path(tmp.name)
            
            iconset_dir.mkdir(exist_ok=True)
            
            # Copiar ícone em diferentes tamanhos
            tamanhos = [16, 32, 64, 128, 256, 512]
            for tamanho in tamanhos:
                icon_name = f"icon_{tamanho}x{tamanho}.png"
                if (base_dir / icon_name).exists():
                    shutil.copy2(base_dir / icon_name, iconset_dir / icon_name)
            
            # Converter para ICNS
            icns_path = resources_dir / "app_icon.icns"
            subprocess.run(['iconutil', '-c', 'icns', str(iconset_dir), '-o', str(icns_path)], 
                         capture_output=True)
            
            # Limpar temporário
            shutil.rmtree(iconset_dir)
            
        except Exception as e:
            print(f"⚠️ Não foi possível converter ícone: {e}")
            # Copiar PNG como fallback
            shutil.copy2(icon_source, resources_dir / "app_icon.png")
    
    print(f"✅ Aplicativo macOS criado: {app_dir}")
    return app_dir

def criar_app_windows():
    """Cria aplicativo .exe para Windows"""
    base_dir = Path(__file__).parent
    app_name = "Banca Examinadora Virtual"
    desktop = Path.home() / "Desktop"
    
    print("🪟 Criando aplicativo Windows...")
    
    # Criar script .bat
    bat_content = f"""@echo off
title {app_name}
cd /d "{base_dir}"

echo 🎓 {app_name}
echo =============================================

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python não encontrado!
    echo 💡 Instale Python 3.8+ de https://python.org
    pause
    exit /b 1
)

REM Instalar dependências se necessário
if not exist ".deps_installed" (
    echo 📦 Instalando dependências...
    python -m pip install -r requirements.txt
    echo. > .deps_installed
)

REM Executar aplicativo
echo 🚀 Iniciando Dashboard RAG...
python iniciar_dashboard_rag.py

pause
"""
    
    bat_path = desktop / f"{app_name}.bat"
    bat_path.write_text(bat_content, encoding='utf-8')
    
    # Criar atalho com ícone (se possível)
    try:
        import winshell
        from win32com.client import Dispatch
        
        shell = Dispatch('WScript.Shell')
        shortcut_path = desktop / f"{app_name}.lnk"
        shortcut = shell.CreateShortCut(str(shortcut_path))
        shortcut.Targetpath = str(bat_path)
        shortcut.WorkingDirectory = str(base_dir)
        shortcut.IconLocation = str(base_dir / "dashboard_icon.png")
        shortcut.save()
        
        print(f"✅ Atalho Windows criado: {shortcut_path}")
        return shortcut_path
        
    except ImportError:
        print(f"✅ Script Windows criado: {bat_path}")
        return bat_path

def criar_app_linux():
    """Cria aplicativo .desktop para Linux"""
    base_dir = Path(__file__).parent
    app_name = "Banca Examinadora Virtual"
    
    print("🐧 Criando aplicativo Linux...")
    
    # Diretórios de aplicativos
    local_apps = Path.home() / ".local" / "share" / "applications"
    local_apps.mkdir(parents=True, exist_ok=True)
    
    desktop_file = local_apps / "banca-examinadora-virtual.desktop"
    
    desktop_content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name={app_name}
Comment=Sistema RAG para Banca Examinadora Virtual
Exec=bash -c "cd '{base_dir}' && python3 iniciar_dashboard_rag.py"
Icon={base_dir}/dashboard_icon.png
Terminal=true
Categories=Education;Office;
StartupNotify=true
"""
    
    desktop_file.write_text(desktop_content)
    desktop_file.chmod(0o755)
    
    # Copiar para área de trabalho também
    desktop = Path.home() / "Desktop"
    if desktop.exists():
        desktop_shortcut = desktop / "Banca Examinadora Virtual.desktop"
        shutil.copy2(desktop_file, desktop_shortcut)
        desktop_shortcut.chmod(0o755)
        print(f"✅ Atalho área de trabalho: {desktop_shortcut}")
    
    print(f"✅ Aplicativo Linux criado: {desktop_file}")
    return desktop_file

def criar_script_instalacao():
    """Cria script de instalação automática"""
    base_dir = Path(__file__).parent
    
    script_content = f"""#!/usr/bin/env python3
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
        
        print("\\n🎉 Instalação concluída!")
        print("📱 Use o aplicativo criado para iniciar o sistema")
        
    except Exception as e:
        print(f"❌ Erro na instalação: {{e}}")
        return False
    
    return True

if __name__ == "__main__":
    main()
"""
    
    installer_path = base_dir / "INSTALAR_APP.py"
    installer_path.write_text(script_content)
    
    print(f"✅ Instalador criado: {installer_path}")
    return installer_path

def main():
    """Função principal"""
    print("🚀 Criador de App Nativo - Banca Examinadora Virtual")
    print("=" * 60)
    
    sistema = detectar_sistema()
    app_path = None
    
    try:
        if sistema == "darwin":  # macOS
            app_path = criar_app_macos()
            
        elif sistema == "windows":  # Windows
            app_path = criar_app_windows()
            
        else:  # Linux e outros Unix
            app_path = criar_app_linux()
        
        # Criar instalador automático
        installer_path = criar_script_instalacao()
        
        print("\n" + "=" * 60)
        print("🎉 APLICATIVO NATIVO CRIADO COM SUCESSO!")
        print("=" * 60)
        
        if app_path:
            print(f"📱 Aplicativo: {app_path}")
        
        print(f"📦 Instalador: {installer_path}")
        
        print("\n📋 Como usar:")
        print("1. Execute 'INSTALAR_APP.py' para instalar dependências")
        print("2. Use o aplicativo criado para iniciar o sistema")
        print("3. O dashboard será aberto automaticamente no navegador")
        
        print("\n🌐 Dashboard: http://localhost:5001")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar aplicativo: {e}")
        return False

if __name__ == "__main__":
    sucesso = main()
    sys.exit(0 if sucesso else 1)
