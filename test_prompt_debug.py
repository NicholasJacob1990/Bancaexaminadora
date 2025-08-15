#!/usr/bin/env python3
"""
Teste de debug para o sistema de prompts
"""

import sys
sys.path.append('.')

from prompts import build_agent_prompt

def test_prompt_with_history():
    """Testa a construção de prompt com histórico"""
    
    config = {
        'nome': 'Prof. Dr. Carlos Pereira',
        'area': 'Direito Administrativo',
        'estilo': 'Analítico'
    }
    
    question = "elabore a resposta"
    
    history = [
        {
            "user": "elabore uma questão discursiva",
            "assistant": "QUESTÃO DISCURSIVA - O Município..."
        }
    ]
    
    context = "Contexto teste..."
    
    print("🧪 TESTE: build_agent_prompt com histórico")
    print("=" * 50)
    print(f"Config: {config}")
    print(f"Question: {question}")
    print(f"History: {history}")
    print(f"Context: {context[:50]}...")
    print("-" * 50)
    
    try:
        prompt = build_agent_prompt(config, question, history, context)
        print("✅ Prompt gerado com sucesso!")
        print(f"📏 Tamanho: {len(prompt)} caracteres")
        print("📝 Prompt (primeiros 500 chars):")
        print(prompt[:500])
        print("...")
        return True
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_prompt_with_history()