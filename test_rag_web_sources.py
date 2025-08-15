#!/usr/bin/env python3
"""
Teste para verificar se RAG e Web Search estão funcionando e citando fontes
"""

import sys
import os
sys.path.append('.')

from frontend_examinadores import processar_chat_unificado, config_manager

def test_rag_and_web_sources():
    """Testa se RAG e Web Search estão funcionando e sendo citados"""
    
    print("🔍 TESTE: RAG e Web Search com Citação de Fontes")
    print("=" * 60)
    
    # Carregar um examinador
    try:
        examinador_config = config_manager.carregar_examinador_sync('dra_santos')
        if not examinador_config:
            print("❌ Erro: Examinador 'dra_santos' não encontrado")
            return
            
        print(f"✅ Examinador carregado: {examinador_config.nome}")
        print(f"📚 Área: {examinador_config.area_especialidade}")
        
    except Exception as e:
        print(f"❌ Erro ao carregar examinador: {e}")
        return
    
    # Testar com RAG habilitado e Web Search habilitado
    test_message = "Explique os princípios do direito do trabalho no Brasil"
    
    print(f"\n🧪 TESTE 1: RAG + Web Search")
    print(f"Pergunta: {test_message}")
    print(f"RAG: ✅ Habilitado | Web Search: ✅ Habilitado")
    print("-" * 40)
    
    try:
        result = processar_chat_unificado(
            examinador_config=examinador_config,
            message=test_message,
            tipo_operacao="consultar",
            web_search=True,
            use_rag=True,
            conversation_history=[],
            uploaded_documents=[]
        )
        
        if result.get('success'):
            response = result.get('response', '')
            print(f"✅ Resposta gerada ({len(response)} caracteres)")
            
            # Verificar se tem citação de fontes
            if "📚 **FONTES CONSULTADAS:**" in response:
                print("✅ Seção de fontes encontrada na resposta!")
                # Extrair seção de fontes
                fonte_section = response.split("📚 **FONTES CONSULTADAS:**")[1] if "📚 **FONTES CONSULTADAS:**" in response else ""
                print(f"📚 Fontes citadas:\n{fonte_section[:300]}...")
            else:
                print("❌ Seção de fontes NÃO encontrada na resposta")
                print(f"📝 Últimos 200 caracteres da resposta:\n{response[-200:]}")
                
        else:
            print(f"❌ Erro na resposta: {result.get('error')}")
            
    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
    
    # Testar só RAG
    print(f"\n🧪 TESTE 2: Apenas RAG")
    print(f"RAG: ✅ Habilitado | Web Search: ❌ Desabilitado")
    print("-" * 40)
    
    try:
        result2 = processar_chat_unificado(
            examinador_config=examinador_config,
            message=test_message,
            tipo_operacao="consultar",
            web_search=False,
            use_rag=True,
            conversation_history=[],
            uploaded_documents=[]
        )
        
        if result2.get('success'):
            response2 = result2.get('response', '')
            print(f"✅ Resposta gerada ({len(response2)} caracteres)")
            
            if "📚 **FONTES CONSULTADAS:**" in response2:
                print("✅ Seção de fontes encontrada!")
            else:
                print("❌ Seção de fontes NÃO encontrada")
                
        else:
            print(f"❌ Erro: {result2.get('error')}")
            
    except Exception as e:
        print(f"❌ Erro no teste 2: {e}")
    
    print(f"\n🔧 DIAGNÓSTICO:")
    print(f"TAVILY_API_KEY: {'✅ Configurada' if os.getenv('TAVILY_API_KEY') else '❌ Não configurada'}")
    print(f"OPENROUTER_API_KEY: {'✅ Configurada' if os.getenv('OPENROUTER_API_KEY') else '❌ Não configurada'}")

if __name__ == "__main__":
    test_rag_and_web_sources()