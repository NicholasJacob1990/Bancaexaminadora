#!/usr/bin/env python3
"""
Script de inicialização do Chat Frontend com Agentes LangGraph
Interface de chat moderna para o sistema web
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def verificar_dependencias():
    """Verifica e instala dependências necessárias"""
    print("🔍 Verificando dependências...")
    
    try:
        # Verificar se o requirements.txt existe
        req_file = Path(__file__).parent / "requirements.txt"
        if not req_file.exists():
            print("❌ Arquivo requirements.txt não encontrado!")
            return False
        
        # Instalar dependências
        print("📦 Instalando dependências...")
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", str(req_file)
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Erro ao instalar dependências: {result.stderr}")
            return False
        
        print("✅ Dependências instaladas com sucesso!")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao verificar dependências: {e}")
        return False

def verificar_configuracao():
    """Verifica configurações necessárias"""
    print("⚙️ Verificando configurações...")
    
    # Verificar variável de ambiente OpenAI
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️ OPENAI_API_KEY não configurada!")
        print("Configure sua chave da OpenAI:")
        print("export OPENAI_API_KEY='sua-chave-aqui'")
        return False
    
    # Verificar estrutura de pastas
    base_dir = Path(__file__).parent
    required_dirs = ["data", "templates", "static"]
    
    for dir_name in required_dirs:
        dir_path = base_dir / dir_name
        if not dir_path.exists():
            print(f"📁 Criando pasta: {dir_name}")
            dir_path.mkdir(exist_ok=True)
    
    print("✅ Configurações verificadas!")
    return True

def iniciar_chat_frontend():
    """Inicia o frontend de chat"""
    print("🚀 Iniciando Chat Frontend com Agentes LangGraph...")
    
    try:
        # Importar e executar o chat frontend
        from chat_frontend import app, socketio, inicializar_sistema
        import asyncio
        
        # Inicializar sistema
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        success = loop.run_until_complete(inicializar_sistema())
        
        if not success:
            print("❌ Falha ao inicializar sistema")
            return False
        
        print("✅ Sistema inicializado com sucesso!")
        print("🌐 Abrindo chat em: http://localhost:5001")
        print("💬 Interface de chat com agentes IA disponível!")
        print("\nFuncionalidades disponíveis:")
        print("  • Geração de questões objetivas")
        print("  • Geração de questões discursivas") 
        print("  • Correção individualizada de respostas")
        print("  • Consulta à base de conhecimento")
        print("\n🔄 Pressione Ctrl+C para parar o servidor")
        
        # Iniciar servidor
        socketio.run(app, host='0.0.0.0', port=5001, debug=False)
        
        return True
        
    except KeyboardInterrupt:
        print("\n👋 Chat frontend finalizado pelo usuário")
        return True
    except Exception as e:
        print(f"❌ Erro ao iniciar chat frontend: {e}")
        return False

def main():
    """Função principal"""
    print("=" * 60)
    print("🎓 BANCA EXAMINADORA VIRTUAL - CHAT COM AGENTES IA")
    print("=" * 60)
    print("Iniciando interface de chat moderna")
    print("Powered by LangGraph Agents\n")
    
    # Verificar dependências
    if not verificar_dependencias():
        print("❌ Falha na verificação de dependências")
        sys.exit(1)
    
    # Verificar configurações
    if not verificar_configuracao():
        print("❌ Falha na verificação de configurações")
        sys.exit(1)
    
    # Iniciar chat frontend
    if not iniciar_chat_frontend():
        print("❌ Falha ao iniciar chat frontend")
        sys.exit(1)

if __name__ == "__main__":
    main()
