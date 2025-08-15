#!/usr/bin/env python3
"""
Teste completo do sistema LangGraph com todos os fluxos
"""

import os
from langgraph_rag_system import execute_advanced_rag_system

def test_scenarios():
    """Testa diferentes cenários do sistema"""
    
    print("🧪 INICIANDO TESTES COMPLETOS DO SISTEMA LANGGRAPH")
    print("=" * 60)
    
    # Teste 1: Consulta (atual working)
    print("\n📋 TESTE 1: CONSULTA GERAL")
    result1 = execute_advanced_rag_system(
        question="Explique os princípios fundamentais do direito constitucional brasileiro",
        examinador_id="maria_santos",
        operation_type="consultar"
    )
    print(f"✅ Caminho: {result1['execution_path']}")
    print(f"✅ Qualidade: {result1['information_quality']}")
    print(f"✅ Tempo: {result1['processing_time']:.2f}s")
    print(f"✅ Fontes: {len(result1['sources_used'])} fontes")
    
    # Teste 2: Gerar questão 
    print("\n📋 TESTE 2: GERAR QUESTÃO")
    result2 = execute_advanced_rag_system(
        question="Elabore uma questão objetiva sobre os direitos fundamentais na Constituição",
        examinador_id="maria_santos",
        operation_type="gerar_questao"
    )
    print(f"✅ Caminho: {result2['execution_path']}")
    print(f"✅ Modelos: {result2['models_used']}")
    print(f"✅ Resposta contém 'Aguardo': {'Aguardo' in result2['response']}")
    
    # Teste 3: Corrigir resposta (deve ativar collaborative review)
    print("\n📋 TESTE 3: CORRIGIR RESPOSTA (COLLABORATIVE REVIEW)")
    result3 = execute_advanced_rag_system(
        question="Corrija esta resposta: 'Os direitos fundamentais são apenas aqueles previstos no art. 5º da CF'",
        examinador_id="maria_santos",
        operation_type="corrigir_resposta"
    )
    print(f"✅ Caminho: {result3['execution_path']}")
    print(f"✅ Collaborative review ativa: {'collaborative_review' in result3['execution_path']}")
    print(f"✅ Agentes usados: {len(result3.get('agent_responses', []))}")
    print(f"✅ Contém revisão: {'REVISÃO PEDAGÓGICA' in result3['response']}")
    
    # Teste 4: Análise
    print("\n📋 TESTE 4: ANÁLISE")
    result4 = execute_advanced_rag_system(
        question="Analise a evolução dos direitos fundamentais na jurisprudência do STF",
        examinador_id="maria_santos", 
        operation_type="analisar"
    )
    print(f"✅ Caminho: {result4['execution_path']}")
    print(f"✅ Qualidade: {result4['information_quality']}")
    
    print("\n🎯 RESUMO DOS TESTES:")
    print("=" * 60)
    print(f"1. Consulta - Qualidade: {result1['information_quality']:.2f}")
    print(f"2. Gerar Questão - Aguardo presente: {'Aguardo' in result2['response']}")
    print(f"3. Correção - Review colaborativa: {'collaborative_review' in result3['execution_path']}")
    print(f"4. Análise - Qualidade: {result4['information_quality']:.2f}")
    
    # Verificar se Tavily foi usado
    all_sources = result1['sources_used'] + result2['sources_used'] + result3['sources_used'] + result4['sources_used']
    tavily_used = any('tavily' in str(source).lower() for source in all_sources)
    print(f"🌐 Tavily detectado nos testes: {tavily_used}")
    
    print("\n✅ TODOS OS TESTES CONCLUÍDOS!")

if __name__ == "__main__":
    test_scenarios()