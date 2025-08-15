#!/usr/bin/env python3
"""
Teste específico para verificar fontes web reais
"""

from langgraph_rag_system import execute_advanced_rag_system

def test_web_sources():
    """Testa busca web com diferentes queries para ver fontes reais"""
    
    queries = [
        "Jurisprudência do STF sobre direitos fundamentais na pandemia",
        "Lei Geral de Proteção de Dados LGPD aplicação prática",
        "Marco Civil da Internet aspectos controversos",
        "Código de Processo Civil eletrônico audiências virtuais"
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n{'='*60}")
        print(f"🔍 TESTE {i}: {query}")
        print('='*60)
        
        result = execute_advanced_rag_system(
            question=query,
            examinador_id="maria_santos",
            operation_type="consultar"
        )
        
        print(f"⏱️ Tempo: {result['processing_time']:.2f}s")
        print(f"📊 Qualidade: {result['information_quality']}")
        print(f"🌐 Total de fontes: {len(result['sources_used'])}")
        
        # Mostrar fontes web reais
        web_sources = [s for s in result['sources_used'] if s.startswith('Web:')]
        print(f"🔗 Fontes web reais: {len(web_sources)}")
        
        for source in web_sources:
            print(f"   - {source}")
        
        if not web_sources:
            print("   ⚠️ Nenhuma fonte web real encontrada")

if __name__ == "__main__":
    test_web_sources()