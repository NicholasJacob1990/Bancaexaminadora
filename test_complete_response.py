#!/usr/bin/env python3
"""
Teste para ver a resposta completa
"""

from langgraph_rag_system import execute_advanced_rag_system

result = execute_advanced_rag_system(
    question="Elabore uma questão sobre princípios contratuais",
    examinador_id="maria_santos",
    operation_type="gerar_questao"
)

print("RESPOSTA COMPLETA:")
print("="*80)
print(result['response'])
print("="*80)
print(f"Tamanho: {len(result['response'])} chars")
print(f"Tem ABNT: {'ABNT' in result['response']}")
print(f"Tem Referências: {'REFERÊNCIAS' in result['response']}")