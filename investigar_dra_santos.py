#!/usr/bin/env python3
"""
Script de investigação completa para descobrir por que o banco da Dra. Santos foi resetado
e verificar se o processo de RAG está funcionando corretamente.
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
import sqlite3

def investigar_arquivos_fisicos():
    """Investiga os arquivos físicos da Dra. Santos."""
    print("🔍 === INVESTIGAÇÃO: ARQUIVOS FÍSICOS DA DRA. SANTOS ===\n")
    
    base_path = Path("./data/examinadores/materiais/dra_santos")
    
    if not base_path.exists():
        print("❌ Pasta de materiais da Dra. Santos não existe!")
        return False
    
    print(f"📁 Pasta base: {base_path}")
    
    # Contar arquivos por categoria
    total_arquivos = 0
    categorias = {}
    
    for item in base_path.rglob("*"):
        if item.is_file():
            categoria = item.parent.name
            if categoria not in categorias:
                categorias[categoria] = []
            categorias[categoria].append({
                'nome': item.name,
                'tamanho': item.stat().st_size,
                'modificado': datetime.fromtimestamp(item.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            })
            total_arquivos += 1
    
    print(f"📊 Total de arquivos: {total_arquivos}")
    
    for categoria, arquivos in categorias.items():
        print(f"\n📂 Categoria: {categoria} ({len(arquivos)} arquivos)")
        for arquivo in arquivos[:3]:  # Mostrar apenas os 3 primeiros
            print(f"  - {arquivo['nome']} ({arquivo['tamanho']} bytes, mod: {arquivo['modificado']})")
        if len(arquivos) > 3:
            print(f"  ... e mais {len(arquivos) - 3} arquivos")
    
    return total_arquivos > 0

def investigar_banco_vetorial():
    """Investiga o banco vetorial da Dra. Santos."""
    print("\n🗄️ === INVESTIGAÇÃO: BANCO VETORIAL ===\n")
    
    vectordb_path = Path("./data/examinadores/vectordb/dra_santos")
    
    if not vectordb_path.exists():
        print("❌ Pasta do banco vetorial não existe!")
        return False
    
    print(f"📁 Pasta do banco: {vectordb_path}")
    
    # Listar arquivos do ChromaDB
    chroma_files = list(vectordb_path.rglob("*"))
    print(f"📊 Arquivos no banco: {len(chroma_files)}")
    
    for arquivo in chroma_files:
        if arquivo.is_file():
            tamanho = arquivo.stat().st_size
            modificado = datetime.fromtimestamp(arquivo.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            print(f"  - {arquivo.name} ({tamanho} bytes, mod: {modificado})")
    
    # Tentar acessar banco SQLite do ChromaDB
    sqlite_path = vectordb_path / "chroma.sqlite3"
    if sqlite_path.exists():
        try:
            conn = sqlite3.connect(str(sqlite_path))
            cursor = conn.cursor()
            
            # Verificar tabelas
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tabelas = cursor.fetchall()
            print(f"\n📋 Tabelas no banco: {[t[0] for t in tabelas]}")
            
            # Verificar coleções
            if ('collections',) in tabelas:
                cursor.execute("SELECT * FROM collections;")
                colecoes = cursor.fetchall()
                print(f"📚 Coleções: {len(colecoes)}")
                for colecao in colecoes:
                    print(f"  - {colecao}")
            
            # Verificar embeddings
            if ('embeddings',) in tabelas:
                cursor.execute("SELECT COUNT(*) FROM embeddings;")
                count = cursor.fetchone()[0]
                print(f"🔢 Total de embeddings: {count}")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Erro ao acessar SQLite: {e}")
    
    return True

def investigar_logs_processamento():
    """Investiga logs de processamento recentes."""
    print("\n📜 === INVESTIGAÇÃO: LOGS DE PROCESSAMENTO ===\n")
    
    log_paths = [
        "./data/chroma_data/ingestao_robusta.log",
        "./logs/rag_processing.log",
        "./data/logs/ingestao.log"
    ]
    
    logs_encontrados = []
    
    for log_path in log_paths:
        path = Path(log_path)
        if path.exists():
            logs_encontrados.append(path)
            tamanho = path.stat().st_size
            modificado = datetime.fromtimestamp(path.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            print(f"📄 {log_path} ({tamanho} bytes, mod: {modificado})")
    
    if not logs_encontrados:
        print("❌ Nenhum log de processamento encontrado!")
        return False
    
    # Analisar log mais recente
    log_mais_recente = max(logs_encontrados, key=lambda p: p.stat().st_mtime)
    print(f"\n🔍 Analisando log mais recente: {log_mais_recente}")
    
    try:
        with open(log_mais_recente, 'r', encoding='utf-8') as f:
            linhas = f.readlines()
        
        # Procurar por menções da Dra. Santos
        mencoes_santos = []
        for i, linha in enumerate(linhas):
            if 'dra_santos' in linha.lower() or 'santos' in linha.lower():
                mencoes_santos.append((i+1, linha.strip()))
        
        print(f"📝 Menções da Dra. Santos no log: {len(mencoes_santos)}")
        for linha_num, conteudo in mencoes_santos[-5:]:  # Últimas 5 menções
            print(f"  L{linha_num}: {conteudo}")
        
        # Procurar por erros
        erros = []
        for i, linha in enumerate(linhas):
            if any(palavra in linha.lower() for palavra in ['error', 'erro', 'failed', 'exception']):
                erros.append((i+1, linha.strip()))
        
        print(f"\n❌ Erros encontrados: {len(erros)}")
        for linha_num, conteudo in erros[-3:]:  # Últimos 3 erros
            print(f"  L{linha_num}: {conteudo}")
        
    except Exception as e:
        print(f"❌ Erro ao ler log: {e}")
    
    return True

def testar_processo_rag():
    """Testa o processo de RAG para a Dra. Santos."""
    print("\n🧪 === TESTE: PROCESSO DE RAG ===\n")
    
    try:
        # Importar módulos necessários
        sys.path.append('.')
        from vector_db import MultiVectorManager
        
        # Inicializar gerenciador
        vector_manager = MultiVectorManager('./data')
        
        # Verificar se o examinador existe
        bancos = vector_manager.listar_databases()
        print(f"📊 Bancos disponíveis: {bancos}")
        
        if 'dra_santos' in bancos:
            print("✅ Banco da Dra. Santos encontrado")
            
            # Obter banco específico
            santos_db = vector_manager.get_examiner_db('dra_santos', criar_se_nao_existe=False)
            
            if santos_db:
                stats = santos_db.obter_estatisticas()
                print(f"📈 Estatísticas do banco:")
                for chave, valor in stats.items():
                    print(f"  - {chave}: {valor}")
                
                # Testar busca
                resultados = santos_db.buscar("direito civil", limite=3)
                print(f"🔍 Teste de busca 'direito civil': {len(resultados)} resultados")
                
            else:
                print("❌ Não foi possível acessar o banco da Dra. Santos")
        else:
            print("❌ Banco da Dra. Santos não encontrado na lista")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro no teste de RAG: {e}")
        return False

def investigar_associacao_dashboard():
    """Investiga a associação feita no dashboard."""
    print("\n🎛️ === INVESTIGAÇÃO: ASSOCIAÇÃO NO DASHBOARD ===\n")
    
    # Verificar perfil da Dra. Santos
    perfil_path = Path("./data/examinadores/perfis/dra_santos.yaml")
    
    if perfil_path.exists():
        print(f"✅ Perfil encontrado: {perfil_path}")
        
        try:
            with open(perfil_path, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            print("📋 Conteúdo do perfil:")
            print(conteudo[:500] + "..." if len(conteudo) > 500 else conteudo)
            
        except Exception as e:
            print(f"❌ Erro ao ler perfil: {e}")
    else:
        print("❌ Perfil da Dra. Santos não encontrado!")
    
    # Verificar configurações do sistema
    config_paths = [
        "./data/config.json",
        "./config/examinadores.json",
        "./data/examinadores/config.json"
    ]
    
    for config_path in config_paths:
        path = Path(config_path)
        if path.exists():
            print(f"\n📄 Configuração encontrada: {config_path}")
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                if 'dra_santos' in str(config).lower():
                    print("✅ Dra. Santos mencionada na configuração")
                else:
                    print("⚠️ Dra. Santos não mencionada na configuração")
                    
            except Exception as e:
                print(f"❌ Erro ao ler configuração: {e}")

def main():
    """Função principal de investigação."""
    print("🕵️‍♂️ === INVESTIGAÇÃO COMPLETA: DRA. SANTOS ===\n")
    print(f"⏰ Iniciado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    resultados = {
        'arquivos_fisicos': investigar_arquivos_fisicos(),
        'banco_vetorial': investigar_banco_vetorial(),
        'logs_processamento': investigar_logs_processamento(),
        'processo_rag': testar_processo_rag(),
        'associacao_dashboard': investigar_associacao_dashboard()
    }
    
    print(f"\n🎯 === RESUMO DA INVESTIGAÇÃO ===")
    print(f"✅ Arquivos físicos: {'OK' if resultados['arquivos_fisicos'] else 'PROBLEMA'}")
    print(f"✅ Banco vetorial: {'OK' if resultados['banco_vetorial'] else 'PROBLEMA'}")
    print(f"✅ Logs processamento: {'OK' if resultados['logs_processamento'] else 'PROBLEMA'}")
    print(f"✅ Processo RAG: {'OK' if resultados['processo_rag'] else 'PROBLEMA'}")
    
    problemas = sum(1 for ok in resultados.values() if not ok)
    print(f"\n📊 Problemas encontrados: {problemas}/{len(resultados)}")
    
    if problemas == 0:
        print("🎉 Tudo parece estar funcionando corretamente!")
    else:
        print("⚠️ Problemas detectados que precisam ser corrigidos.")

if __name__ == "__main__":
    main()
