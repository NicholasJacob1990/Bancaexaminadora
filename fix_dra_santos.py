#!/usr/bin/env python3
"""
Script para corrigir o banco vetorial da Dra. Santos
Resolve conflitos de embedding functions e reprocessa os materiais
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

def deletar_banco_conflitante():
    """Deleta o banco vetorial conflitante da Dra. Santos."""
    print("🗑️ === DELETANDO BANCO CONFLITANTE ===\n")
    
    vectordb_path = Path('./data/examinadores/vectordb/dra_santos')
    
    if vectordb_path.exists():
        print(f"📁 Deletando: {vectordb_path}")
        shutil.rmtree(vectordb_path)
        print("✅ Banco deletado com sucesso")
    else:
        print("⚠️ Banco não encontrado")
    
    # Recriar pasta
    vectordb_path.mkdir(parents=True, exist_ok=True)
    print(f"📁 Pasta recriada: {vectordb_path}")
    
    return True

def reprocessar_materiais():
    """Reprocessa os materiais da Dra. Santos com embedding correto."""
    print("\n🔄 === REPROCESSANDO MATERIAIS ===\n")
    
    # Comando correto para o script ingestor
    cmd = [
        "./venv/bin/python3",
        "script_ingestor_ROBUSTO.py",
        "--root", "./data/examinadores/materiais/dra_santos",
        "--chroma-path", "./data/examinadores/vectordb/dra_santos", 
        "--collection", "conhecimento_dra_santos",
        "--embed-provider", "local",
        "--enable-ocr"
    ]
    
    print(f"📋 Comando: {' '.join(cmd)}")
    
    try:
        # Executar processamento
        result = subprocess.run(
            cmd,
            cwd=".",
            capture_output=True,
            text=True,
            timeout=300  # 5 minutos timeout
        )
        
        print(f"📤 STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print(f"📥 STDERR:")
            print(result.stderr)
        
        if result.returncode == 0:
            print("✅ Reprocessamento concluído com sucesso!")
            return True
        else:
            print(f"❌ Erro no reprocessamento (código: {result.returncode})")
            return False
            
    except subprocess.TimeoutExpired:
        print("⏰ Timeout - Processamento demorou mais de 5 minutos")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return False

def verificar_resultado():
    """Verifica se o banco foi populado corretamente."""
    print("\n🔍 === VERIFICANDO RESULTADO ===\n")
    
    try:
        sys.path.append('.')
        from vector_db import MultiVectorManager
        
        # Inicializar gerenciador
        vector_manager = MultiVectorManager('./data')
        
        # Verificar banco da Dra. Santos
        santos_db = vector_manager.get_examiner_db('dra_santos', criar_se_nao_existe=False)
        
        if santos_db:
            stats = santos_db.obter_estatisticas()
            docs = stats.get('total_documentos', 0)
            
            print(f"📊 Documentos no banco: {docs}")
            
            if docs > 0:
                print("✅ Banco populado com sucesso!")
                
                # Teste de busca
                resultados = santos_db.buscar("direito civil", limite=3)
                print(f"🔍 Teste de busca: {len(resultados)} resultados")
                
                return True
            else:
                print("❌ Banco ainda está vazio")
                return False
        else:
            print("❌ Não foi possível acessar o banco")
            return False
            
    except Exception as e:
        print(f"❌ Erro na verificação: {e}")
        return False

def main():
    """Função principal de correção."""
    print("🔧 === CORREÇÃO DO BANCO DA DRA. SANTOS ===\n")
    
    # Passo 1: Deletar banco conflitante
    if not deletar_banco_conflitante():
        print("❌ Falha ao deletar banco conflitante")
        return False
    
    # Passo 2: Reprocessar materiais
    if not reprocessar_materiais():
        print("❌ Falha no reprocessamento")
        return False
    
    # Passo 3: Verificar resultado
    if not verificar_resultado():
        print("❌ Falha na verificação")
        return False
    
    print("\n🎉 === CORREÇÃO CONCLUÍDA COM SUCESSO ===")
    print("✅ Banco da Dra. Santos corrigido e populado!")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
