#!/usr/bin/env python3
"""
Teste abrangente para verificar se os agentes estão usando:
1. Prompts personalizados
2. Perfil do examinador
3. RAG (materiais da base de conhecimento)
4. Web search
5. Integração correta
"""

import os
import sys
sys.path.append('.')

def test_examiner_profile():
    """Testa carregamento do perfil do examinador"""
    print("🧑‍🏫 TESTE 1: Carregamento do Perfil do Examinador")
    print("="*60)
    
    try:
        from frontend_examinadores import config_manager
        
        # Testar carregamento do examinador Maria Santos (ID correto: dra_santos)
        examinador = config_manager.carregar_examinador_sync('dra_santos')
        
        if examinador:
            print(f"✅ Nome: {examinador.nome}")
            print(f"📚 Área: {examinador.area_especialidade}")
            print(f"🎯 Estilo: {examinador.estilo_cobranca}")
            print(f"📏 Rigor: {getattr(examinador, 'nivel_rigor', 'N/A')}")
            print(f"📋 Critérios: {len(getattr(examinador, 'criterios_avaliacao', []))} critérios")
            print(f"📖 Bibliografia: {len(getattr(examinador, 'bibliografia', []))} itens")
            
            # Verificar prompt personalizado
            prompt_sistema = getattr(examinador, 'prompt_sistema', '')
            if prompt_sistema:
                print(f"💬 Prompt personalizado: {len(prompt_sistema)} caracteres")
                print(f"📝 Preview: {prompt_sistema[:200]}...")
                return True, examinador
            else:
                print("❌ Prompt personalizado não encontrado")
                return False, examinador
        else:
            print("❌ Examinador não encontrado")
            return False, None
            
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False, None

def test_rag_integration():
    """Testa integração com RAG"""
    print("\n📚 TESTE 2: Integração RAG")
    print("="*60)
    
    try:
        from frontend_examinadores import buscar_materiais_rag
        
        # Testar busca RAG (ID correto: dra_santos)
        result = buscar_materiais_rag('dra_santos', 'contratos inadimplemento', 'Direito Civil', top_k=3)
        
        if result and len(result) > 50:
            print(f"✅ RAG funcionando: {len(result)} caracteres")
            print(f"📄 Conteúdo: {result[:300]}...")
            return True, result
        else:
            print(f"⚠️ RAG com pouco conteúdo: {len(result) if result else 0} caracteres")
            return False, result
            
    except Exception as e:
        print(f"❌ Erro RAG: {e}")
        return False, None

def test_web_search():
    """Testa web search"""
    print("\n🔍 TESTE 3: Web Search")
    print("="*60)
    
    try:
        from frontend_examinadores import realizar_web_search
        
        # Testar web search
        result = realizar_web_search('contratos inadimplemento', 'Direito Civil')
        
        if result and len(result) > 100:
            print(f"✅ Web Search funcionando: {len(result)} caracteres")
            print(f"🔗 Fontes encontradas: {'🔗' in result}")
            print(f"📄 Preview: {result[:400]}...")
            return True, result
        else:
            print(f"⚠️ Web Search com pouco conteúdo: {len(result) if result else 0} caracteres")
            return False, result
            
    except Exception as e:
        print(f"❌ Erro Web Search: {e}")
        return False, None

def test_prompt_construction():
    """Testa construção de prompts"""
    print("\n📝 TESTE 4: Construção de Prompts")
    print("="*60)
    
    try:
        from langgraph_rag_system import build_question_prompt, build_correction_prompt
        
        # Mock config do examinador
        config = {
            'nome': 'Dra. Maria Santos',
            'area': 'Direito Civil',
            'estilo': 'Rigoroso e detalhista',
            'nivel_rigor': 'Alto',
            'prompt_sistema': 'Você é a Dra. Maria Santos, especialista em Direito Civil com 15 anos de experiência...'
        }
        
        # Mock context
        context = "=== MATERIAIS RAG ===\nContratos: inadimplemento...\n=== WEB SEARCH ===\nJurisprudência STJ..."
        
        # Testar prompt de questão
        question_prompt = build_question_prompt(config, "elabore uma questão sobre contratos", context)
        print(f"✅ Prompt de questão: {len(question_prompt)} caracteres")
        print(f"📝 Inclui nome: {'Dra. Maria Santos' in question_prompt}")
        print(f"📚 Inclui área: {'Direito Civil' in question_prompt}")
        print(f"🎯 Inclui estilo: {'Rigoroso' in question_prompt}")
        print(f"📄 Inclui contexto: {len(context) > 0 and context[:50] in question_prompt}")
        
        # Testar prompt de correção
        correction_prompt = build_correction_prompt(config, "elabore uma resposta de espelho", context)
        print(f"✅ Prompt de correção: {len(correction_prompt)} caracteres")
        print(f"📝 Inclui perfil: {'Dra. Maria Santos' in correction_prompt}")
        
        return True, (question_prompt, correction_prompt)
        
    except Exception as e:
        print(f"❌ Erro construção prompts: {e}")
        return False, None

def test_langgraph_integration():
    """Testa integração completa do LangGraph"""
    print("\n🔄 TESTE 5: Integração LangGraph Completa")
    print("="*60)
    
    try:
        from langgraph_rag_system import execute_advanced_rag_system
        
        # Testar execução completa (ID correto: dra_santos)
        result = execute_advanced_rag_system(
            question="elabore uma questão sobre contratos",
            examinador_id="dra_santos",
            operation_type="gerar_questao",
            uploaded_documents=[]
        )
        
        print(f"✅ Sistema executado")
        print(f"📄 Resposta: {len(result.get('response', ''))} caracteres")
        print(f"📚 Fontes: {len(result.get('sources_used', []))} fontes")
        print(f"🤖 Modelos: {result.get('models_used', [])}")
        print(f"🔄 Caminho: {result.get('execution_path', [])}")
        print(f"⏱️ Tempo: {result.get('processing_time', 0):.2f}s")
        
        # Verificar se resposta contém elementos esperados
        response = result.get('response', '')
        if response:
            print(f"📝 Preview: {response[:200]}...")
            
        return True, result
        
    except Exception as e:
        print(f"❌ Erro LangGraph: {e}")
        return False, None

def main():
    """Executa todos os testes"""
    print("🧪 TESTE ABRANGENTE DOS AGENTES")
    print("="*80)
    
    # Configurar ambiente
    os.environ['TAVILY_API_KEY'] = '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'
    os.environ['SERPER_API_KEY'] = 'e0db9de22ff1992c17fc91b0d3c2641eb05e06ae'
    os.environ['OPENROUTER_API_KEY'] = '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'
    
    results = {}
    
    # Executar testes
    results['profile'] = test_examiner_profile()
    results['rag'] = test_rag_integration()
    results['web_search'] = test_web_search()
    results['prompts'] = test_prompt_construction()
    results['langgraph'] = test_langgraph_integration()
    
    # Resumo final
    print("\n🎯 RESUMO DOS TESTES")
    print("="*80)
    
    passed = 0
    total = len(results)
    
    for test_name, (success, _) in results.items():
        status = "✅ PASSOU" if success else "❌ FALHOU"
        print(f"{test_name.upper()}: {status}")
        if success:
            passed += 1
    
    print(f"\n📊 RESULTADO FINAL: {passed}/{total} testes passaram")
    
    if passed == total:
        print("🎉 TODOS OS COMPONENTES ESTÃO FUNCIONANDO CORRETAMENTE!")
    else:
        print("⚠️ ALGUNS COMPONENTES PRECISAM DE ATENÇÃO")
    
    return results

if __name__ == "__main__":
    main()
