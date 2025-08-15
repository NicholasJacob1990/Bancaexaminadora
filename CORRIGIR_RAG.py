#!/usr/bin/env python3
"""
Script para corrigir o problema do RAG travado
- Corrige parâmetros incorretos (--input → --root)
- Adiciona psutil aos requirements
- Mata processos órfãos do RAG
"""

import re
import subprocess
import sys
from pathlib import Path

def corrigir_parametros_rag():
    """Corrige os parâmetros incorretos do RAG no frontend"""
    frontend_file = Path("frontend_examinadores.py")
    
    if not frontend_file.exists():
        print("❌ Arquivo frontend_examinadores.py não encontrado")
        return False
    
    print("🔧 Corrigindo parâmetros do RAG...")
    
    # Ler arquivo
    content = frontend_file.read_text(encoding='utf-8')
    
    # Substituições necessárias
    replacements = [
        (r'"--input",\s*pasta,', '"--root", pasta,'),
        (r'"--provider",\s*"auto"', '"--embed-provider", "local"'),
        (r'"--chunk-size",\s*"medium"', '"--chunk-medium", "1000"'),
        (r'"--enable-abnt",\s*"--enable-classification",\s*"--verbose"', '"--debug"'),
        (r'timeout=300', 'timeout=180'),
        (r'Timeout \(>5min\)', 'Timeout (>3min)'),
        (r'excedeu 5 minutos', 'excedeu 3 minutos - possível travamento')
    ]
    
    changes_made = 0
    for pattern, replacement in replacements:
        new_content = re.sub(pattern, replacement, content)
        if new_content != content:
            content = new_content
            changes_made += 1
    
    if changes_made > 0:
        # Fazer backup
        backup_file = frontend_file.with_suffix('.py.backup')
        backup_file.write_text(frontend_file.read_text(encoding='utf-8'), encoding='utf-8')
        
        # Salvar correções
        frontend_file.write_text(content, encoding='utf-8')
        print(f"✅ {changes_made} correções aplicadas no frontend")
        print(f"📁 Backup salvo em: {backup_file}")
        return True
    else:
        print("ℹ️ Nenhuma correção necessária encontrada")
        return False

def adicionar_psutil_requirements():
    """Adiciona psutil aos requirements se não existir"""
    req_file = Path("requirements.txt")
    
    if not req_file.exists():
        print("❌ requirements.txt não encontrado")
        return False
    
    content = req_file.read_text(encoding='utf-8')
    
    if 'psutil' not in content:
        print("🔧 Adicionando psutil aos requirements...")
        content += "\npsutil>=5.9.0\n"
        req_file.write_text(content, encoding='utf-8')
        print("✅ psutil adicionado aos requirements")
        return True
    else:
        print("ℹ️ psutil já está nos requirements")
        return False

def matar_processos_rag_orfaos():
    """Mata processos órfãos do RAG que podem estar travados"""
    print("🔍 Procurando processos RAG órfãos...")
    
    try:
        # Procurar processos do script RAG
        result = subprocess.run(
            ["ps", "aux"], 
            capture_output=True, 
            text=True
        )
        
        rag_processes = []
        for line in result.stdout.split('\n'):
            if 'script_ingestor_ROBUSTO' in line:
                parts = line.split()
                if len(parts) > 1:
                    pid = parts[1]
                    rag_processes.append(pid)
        
        if rag_processes:
            print(f"🔪 Matando {len(rag_processes)} processo(s) RAG órfão(s)...")
            for pid in rag_processes:
                try:
                    subprocess.run(["kill", "-9", pid], check=True)
                    print(f"✅ Processo {pid} finalizado")
                except subprocess.CalledProcessError:
                    print(f"⚠️ Não foi possível finalizar processo {pid}")
        else:
            print("ℹ️ Nenhum processo RAG órfão encontrado")
            
    except Exception as e:
        print(f"❌ Erro ao procurar processos: {e}")

def instalar_psutil():
    """Instala psutil no ambiente virtual"""
    venv_python = Path("venv_dashboard/bin/python3")
    
    if venv_python.exists():
        print("📦 Instalando psutil no ambiente virtual...")
        try:
            subprocess.run([
                str(venv_python), "-m", "pip", "install", "psutil>=5.9.0"
            ], check=True)
            print("✅ psutil instalado com sucesso")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Erro ao instalar psutil: {e}")
            return False
    else:
        print("⚠️ Ambiente virtual não encontrado, tentando instalação global...")
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install", "psutil>=5.9.0", "--user"
            ], check=True)
            print("✅ psutil instalado globalmente")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Erro ao instalar psutil: {e}")
            return False

def main():
    """Função principal de correção"""
    print("🚀 CORREÇÃO DO RAG TRAVADO")
    print("=" * 50)
    
    # 1. Matar processos órfãos
    matar_processos_rag_orfaos()
    print()
    
    # 2. Corrigir parâmetros
    corrigir_parametros_rag()
    print()
    
    # 3. Adicionar psutil
    adicionar_psutil_requirements()
    print()
    
    # 4. Instalar psutil
    instalar_psutil()
    print()
    
    print("✅ CORREÇÃO CONCLUÍDA!")
    print("=" * 50)
    print("🎯 PRÓXIMOS PASSOS:")
    print("1. Reinicie o dashboard: python3 INICIAR_DASHBOARD.py")
    print("2. Teste o upload com RAG novamente")
    print("3. Verifique se o progresso aparece corretamente")

if __name__ == "__main__":
    main()
