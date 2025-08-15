#!/usr/bin/env python3
"""
Inicializador Standalone do Dashboard com RAG
Banca Examinadora Virtual - Sistema Completo

Este script inicia o dashboard web com todas as funcionalidades RAG,
standalone, permitindo uso autônomo do sistema.
"""

import os
import sys
import time
import subprocess
import webbrowser
import requests
from pathlib import Path

# Adicionar diretório atual ao path
sys.path.insert(0, str(Path(__file__).parent))

def verificar_dependencias():
    """Verifica e instala dependências se necessário"""
    print("🔍 Verificando dependências...")
    
    dependencias_necessarias = [
        'flask', 'chromadb', 'sentence_transformers', 
        'PyPDF2', 'pymupdf', 'pdfplumber', 'scikit-learn'
    ]
    
    dependencias_faltando = []
    
    for dep in dependencias_necessarias:
        try:
            __import__(dep.replace('-', '_'))
        except ImportError:
            dependencias_faltando.append(dep)
    
    if dependencias_faltando:
        print(f"📦 Instalando dependências faltando: {', '.join(dependencias_faltando)}")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install"
            ] + dependencias_faltando)
            print("✅ Dependências instaladas com sucesso!")
        except subprocess.CalledProcessError as e:
            print(f"❌ Erro ao instalar dependências: {e}")
            return False
    else:
        print("✅ Todas as dependências estão disponíveis")
    
    return True

def criar_estrutura_dados():
    """Cria a estrutura de diretórios necessária"""
    print("📁 Criando estrutura de dados...")
    
    base_dir = Path(__file__).parent
    diretorios = [
        "data",
        "data/examinadores",
        "data/examinadores/perfis",
        "data/examinadores/prompts",
        "data/examinadores/materiais",
        "data/examinadores/vectordb",
        "data/materiais",
        "data/materiais/documentos",
        "data/materiais/legislacao",
        "data/materiais/jurisprudencia",
        "data/materiais/doutrina",
        "data/vectordb",
        "logs"
    ]
    
    for diretorio in diretorios:
        caminho = base_dir / diretorio
        caminho.mkdir(parents=True, exist_ok=True)
    
    print("✅ Estrutura de dados criada")

def verificar_configuracao():
    """Verifica e configura variáveis de ambiente"""
    print("⚙️ Verificando configuração...")
    
    # Configurar diretório de dados se não existir
    if not os.getenv("DATA_DIR"):
        data_dir = Path(__file__).parent / "data"
        os.environ["DATA_DIR"] = str(data_dir)
        print(f"📂 DATA_DIR configurado: {data_dir}")
    
    # Verificar API OpenAI (opcional)
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️ OPENAI_API_KEY não configurada (funcionalidades limitadas)")
        print("💡 Configure a API key para funcionalidades completas de embeddings")
    else:
        print("✅ OPENAI_API_KEY configurada")
    
    return True

def inicializar_sistema_rag():
    """Inicializa componentes do sistema RAG"""
    print("🧠 Inicializando sistema RAG...")
    
    try:
        # Importar e inicializar componentes
        from config_manager import ConfigManager
        from vector_db import MultiVectorManager
        
        # Inicializar gerenciador de configuração
        config_manager = ConfigManager()
        print("✅ Gerenciador de configuração inicializado")
        
        # Inicializar gerenciador de vetores
        vector_manager = MultiVectorManager()
        print("✅ Gerenciador de vetores inicializado")
        
        return True
        
    except Exception as e:
        print(f"⚠️ Erro ao inicializar sistema RAG: {e}")
        print("💡 Sistema continuará com funcionalidades básicas")
        return False

def verificar_servidor_rodando(porta=5001):
    """Verifica se o servidor já está rodando"""
    try:
        response = requests.get(f"http://localhost:{porta}", timeout=2)
        return response.status_code == 200
    except:
        return False

def iniciar_servidor_flask():
    """Inicia o servidor Flask do dashboard"""
    print("🌐 Iniciando servidor Flask...")
    
    frontend_script = Path(__file__).parent / "frontend_examinadores.py"
    
    if not frontend_script.exists():
        print("❌ Arquivo frontend_examinadores.py não encontrado")
        return None
    
    try:
        # Iniciar servidor em processo separado
        processo = subprocess.Popen([
            sys.executable, str(frontend_script)
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        print(f"🚀 Servidor Flask iniciado (PID: {processo.pid})")
        return processo
        
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor Flask: {e}")
        return None

def aguardar_servidor(porta=5001, timeout=30):
    """Aguarda o servidor ficar disponível"""
    print("⏳ Aguardando servidor ficar disponível...")
    
    for i in range(timeout):
        if verificar_servidor_rodando(porta):
            print("✅ Servidor disponível!")
            return True
        
        time.sleep(1)
        if i % 5 == 0:
            print(f"⏳ Aguardando... ({i}/{timeout}s)")
    
    print("⚠️ Timeout aguardando servidor")
    return False

def abrir_navegador(url="http://localhost:5001"):
    """Abre o navegador no dashboard"""
    print(f"🌐 Abrindo navegador em {url}")
    
    try:
        webbrowser.open(url)
        print("✅ Navegador aberto!")
        return True
    except Exception as e:
        print(f"⚠️ Erro ao abrir navegador: {e}")
        print(f"💡 Acesse manualmente: {url}")
        return False

def mostrar_informacoes_sistema():
    """Mostra informações do sistema"""
    print("\n" + "="*60)
    print("🎓 BANCA EXAMINADORA VIRTUAL - DASHBOARD RAG")
    print("="*60)
    print("📊 Dashboard: http://localhost:5001")
    print("🧠 Sistema RAG: Ativo")
    print("📚 Funcionalidades disponíveis:")
    print("   • Gerenciamento de examinadores")
    print("   • Upload e processamento de documentos")
    print("   • Busca semântica com RAG")
    print("   • Criação de perfis personalizados")
    print("   • Banco vetorial individual por examinador")
    print("   • Interface web completa")
    print("="*60)
    print("💡 Para parar o sistema: Ctrl+C")
    print("="*60)

def main():
    """Função principal"""
    print("🚀 Iniciando Dashboard RAG - Banca Examinadora Virtual")
    print("="*60)
    
    try:
        # 1. Verificar dependências
        if not verificar_dependencias():
            print("❌ Falha na verificação de dependências")
            return False
        
        # 2. Criar estrutura de dados
        criar_estrutura_dados()
        
        # 3. Verificar configuração
        verificar_configuracao()
        
        # 4. Inicializar sistema RAG
        inicializar_sistema_rag()
        
        # 5. Verificar se servidor já está rodando
        if verificar_servidor_rodando():
            print("✅ Servidor já está rodando!")
            abrir_navegador()
            mostrar_informacoes_sistema()
            
            # Manter script rodando
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n🛑 Sistema interrompido pelo usuário")
                return True
        
        # 6. Iniciar servidor Flask
        processo_servidor = iniciar_servidor_flask()
        if not processo_servidor:
            return False
        
        # 7. Aguardar servidor ficar disponível
        if not aguardar_servidor():
            print("❌ Servidor não ficou disponível")
            processo_servidor.terminate()
            return False
        
        # 8. Abrir navegador
        abrir_navegador()
        
        # 9. Mostrar informações
        mostrar_informacoes_sistema()
        
        # 10. Manter sistema rodando
        try:
            while True:
                # Verificar se processo ainda está rodando
                if processo_servidor.poll() is not None:
                    print("⚠️ Servidor Flask parou inesperadamente")
                    break
                
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\n🛑 Parando sistema...")
            processo_servidor.terminate()
            
            # Aguardar processo terminar
            try:
                processo_servidor.wait(timeout=5)
            except subprocess.TimeoutExpired:
                processo_servidor.kill()
            
            print("✅ Sistema parado com sucesso!")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro crítico: {e}")
        return False

if __name__ == "__main__":
    sucesso = main()
    sys.exit(0 if sucesso else 1)
