#!/usr/bin/env python3
"""
Teste para verificar exatamente o que o frontend retorna ao usuário
"""

from langgraph_rag_system import execute_advanced_rag_system
import json

def test_frontend_output():
    """Testa o que o sistema retorna e como pode ser melhorado"""
    
    print("🔍 TESTANDO SAÍDA ATUAL DO SISTEMA")
    print("="*60)
    
    result = execute_advanced_rag_system(
        question="Explique o princípio da dignidade humana na Constituição brasileira",
        examinador_id="maria_santos",
        operation_type="consultar"
    )
    
    print("\n📋 ESTRUTURA COMPLETA DO RETORNO:")
    print("="*40)
    for key, value in result.items():
        print(f"{key}: {type(value)} - {len(str(value))} chars")
    
    print("\n📝 RESPOSTA GERADA:")
    print("="*40)
    print(result['response'][:500] + "..." if len(result['response']) > 500 else result['response'])
    
    print("\n🔗 FONTES UTILIZADAS:")
    print("="*40)
    for i, fonte in enumerate(result['sources_used'], 1):
        print(f"{i}. {fonte}")
    
    print("\n⚙️ METADADOS TÉCNICOS:")
    print("="*40)
    print(f"Modelos: {result['models_used']}")
    print(f"Caminho: {result['execution_path']}")
    print(f"Qualidade: {result['information_quality']}")
    print(f"Tempo: {result['processing_time']:.2f}s")
    
    print("\n🎯 ANÁLISE DE FORMATAÇÃO:")
    print("="*40)
    
    # Verificar se há links web reais
    web_links = [s for s in result['sources_used'] if s.startswith('Web:')]
    print(f"✅ Links web encontrados: {len(web_links)}")
    
    # Verificar se há referências RAG
    rag_refs = [s for s in result['sources_used'] if 'RAG' in s]
    print(f"✅ Referências RAG: {len(rag_refs)}")
    
    # Verificar se há citações na resposta
    response_text = result['response'].lower()
    has_citations = any(word in response_text for word in ['fonte:', 'disponível em:', 'acesso em:', 'cf.', 'vide'])
    print(f"✅ Citações na resposta: {has_citations}")
    
    print("\n📚 SUGESTÕES DE MELHORIA:")
    print("="*40)
    if not has_citations:
        print("❌ Resposta não inclui citações diretas")
    if len(web_links) == 0:
        print("❌ Nenhum link web específico")
    else:
        print("✅ Links web presentes")
        
    print("\n🔍 EXEMPLO DE MELHORIA NECESSÁRIA:")
    print("="*40)
    print("ATUAL: 'Base de Conhecimento RAG (maria_santos)'")
    print("IDEAL: 'SILVA, José. Direito Constitucional. 15ª ed. São Paulo: Saraiva, 2023.'")
    print("ATUAL: 'Web: https://portal.stf.jus.br/...'") 
    print("IDEAL: 'BRASIL. Supremo Tribunal Federal. Disponível em: <https://portal.stf.jus.br/...>. Acesso em: 13 ago. 2025.'")

if __name__ == "__main__":
    test_frontend_output()