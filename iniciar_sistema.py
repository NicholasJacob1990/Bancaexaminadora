#!/usr/bin/env python3
"""
Script de inicialização do Sistema de Examinadores Virtuais
Inicia o frontend web e abre automaticamente no navegador
"""

import os
import sys
import time
import webbrowser
import subprocess
from pathlib import Path

def verificar_dependencias():
    """Verifica se as dependências estão instaladas"""
    try:
        import flask
        import chromadb
        import sentence_transformers
        return True
    except ImportError as e:
        print(f"❌ Dependência faltando: {e}")
        print("💡 Execute: python3 install_dependencies.py")
        return False

def iniciar_frontend():
    """Inicia o servidor web do frontend"""
    print("🚀 Iniciando Sistema de Examinadores Virtuais...")
    print("=" * 50)
    
    # Verificar dependências
    if not verificar_dependencias():
        return False
    
    # Verificar se já existe um servidor rodando
    try:
        import requests
        response = requests.get("http://localhost:5001", timeout=2)
        if response.status_code == 200:
            print("✅ Servidor já está rodando!")
            webbrowser.open("http://localhost:5001")
            return True
    except:
        pass
    
    # Iniciar servidor
    print("🔧 Iniciando servidor web...")
    
    # Executar frontend em background
    env = os.environ.copy()
    env['FLASK_ENV'] = 'development'
    
    try:
        # Iniciar processo do frontend
        process = subprocess.Popen([
            sys.executable, 
            "frontend_examinadores.py"
        ], env=env, cwd=Path(__file__).parent)
        
        # Aguardar servidor inicializar
        print("⏳ Aguardando servidor inicializar...")
        for i in range(10):
            try:
                import requests
                response = requests.get("http://localhost:5001", timeout=1)
                if response.status_code == 200:
                    break
            except:
                pass
            time.sleep(1)
            print(f"   Tentativa {i+1}/10...")
        
        # Abrir navegador
        print("🌐 Abrindo navegador...")
        webbrowser.open("http://localhost:5001")
        
        print("\n✅ Sistema iniciado com sucesso!")
        print("📋 Dashboard disponível em: http://localhost:5001")
        print("🔧 Sistema web: Configurado automaticamente")
        print("\n" + "=" * 50)
        print("💡 INSTRUÇÕES:")
        print("   • Use o dashboard web para gerenciar examinadores")
        print("   • Use o Claude Desktop para fazer consultas")
        print("   • Pressione Ctrl+C para parar o servidor")
        print("=" * 50)
        
        # Manter processo vivo
        try:
            process.wait()
        except KeyboardInterrupt:
            print("\n🛑 Parando servidor...")
            process.terminate()
            process.wait()
            print("✅ Servidor parado.")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor: {e}")
        return False

def mostrar_status():
    """Mostra o status do sistema"""
    print("📊 STATUS DO SISTEMA")
    print("=" * 30)
    
    # Verificar frontend
    try:
        import requests
        response = requests.get("http://localhost:5001", timeout=2)
        if response.status_code == 200:
            print("✅ Frontend Web: Ativo (http://localhost:5001)")
        else:
            print("❌ Frontend Web: Inativo")
    except:
        print("❌ Frontend Web: Inativo")
    
    # Verificar dados
    data_dir = Path("./data")
    if data_dir.exists():
        perfis = len(list(data_dir.glob("examinadores/*.yaml")))
        print(f"📁 Examinadores: {perfis} perfis encontrados")
        
        materiais_dir = data_dir / "examinadores" / "materiais"
        if materiais_dir.exists():
            total_materiais = sum(1 for _ in materiais_dir.rglob("*") if _.is_file())
            print(f"📚 Materiais: {total_materiais} documentos")
        else:
            print("📚 Materiais: Nenhum documento")
    else:
        print("📁 Dados: Diretório não encontrado")
    
    print("=" * 30)

if __name__ == "__main__":
    print("🎓 Sistema de Examinadores Virtuais v2.0")
            print("   Frontend Web Standalone")
    print()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--status":
        mostrar_status()
    else:
        iniciar_frontend()
