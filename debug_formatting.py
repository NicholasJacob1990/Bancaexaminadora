#!/usr/bin/env python3
"""
Debug da formatação das respostas
"""

from langgraph_rag_system import execute_advanced_rag_system

def debug_formatting():
    """Debug do problema de formatação"""
    
    print("🔍 DEBUGANDO FORMATAÇÃO DAS RESPOSTAS")
    print("="*60)
    
    # Testar com a mesma pergunta do usuário
    result = execute_advanced_rag_system(
        question="Elabore uma questão sobre supremacia da Constituição",
        examinador_id="prof_silva",
        operation_type="gerar_questao"
    )
    
    print("📋 RESPOSTA RAW:")
    print("="*40)
    print(repr(result['response']))  # Ver caracteres especiais
    
    print("\n📋 RESPOSTA FORMATADA:")
    print("="*40)
    print(result['response'])
    
    print("\n🔗 FONTES BRUTAS:")
    print("="*40)
    for i, fonte in enumerate(result['sources_used'], 1):
        print(f"{i}. {repr(fonte)}")
    
    print("\n📊 METADADOS:")
    print("="*40)
    print(f"Tamanho da resposta: {len(result['response'])} chars")
    print(f"Tem 📚: {'📚' in result['response']}")
    print(f"Tem REFERÊNCIAS: {'REFERÊNCIAS' in result['response']}")
    print(f"Tem ABNT: {'ABNT' in result['response']}")
    
    # Testar as funções individuais
    print("\n🧪 TESTANDO FUNÇÕES INDIVIDUAIS:")
    print("="*40)
    
    from langgraph_rag_system import _format_abnt_references
    
    test_sources = ["Base de Conhecimento RAG (prof_silva)", "Web: https://example.com"]
    test_web_sources = [{"title": "Teste", "url": "https://example.com", "provider": "test"}]
    
    abnt_test = _format_abnt_references(test_sources, test_web_sources)
    print("Resultado ABNT:", repr(abnt_test))

if __name__ == "__main__":
    debug_formatting()