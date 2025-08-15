#!/usr/bin/env python3
"""
Teste específico para ver as referências ABNT implementadas
"""

from langgraph_rag_system import execute_advanced_rag_system

def test_abnt_output():
    """Testa a saída com referências ABNT"""
    
    result = execute_advanced_rag_system(
        question="Explique o conceito de due process of law no direito brasileiro",
        examinador_id="maria_santos",
        operation_type="consultar"
    )
    
    print("📋 RESPOSTA COMPLETA COM REFERÊNCIAS ABNT:")
    print("="*80)
    print(result['response'])
    print("\n" + "="*80)
    print(f"📊 Qualidade: {result['information_quality']}")
    print(f"⏱️ Tempo: {result['processing_time']:.2f}s")
    print(f"🔗 Fontes: {result['sources_used']}")

if __name__ == "__main__":
    test_abnt_output()