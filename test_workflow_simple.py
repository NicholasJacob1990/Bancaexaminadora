#!/usr/bin/env python3
"""
Teste simples para verificar se o workflow está funcionando
"""

import sys
import os
sys.path.append('.')

from workflow import create_workflow
from state import AgentState

def test_simple_workflow():
    """Teste simples do workflow"""
    print("🧪 TESTE: Workflow simples")
    print("=" * 50)
    
    try:
        # Criar workflow
        workflow = create_workflow()
        print("✅ Workflow criado com sucesso")
        
        # Estado inicial
        initial_state = AgentState(
            question="elabore uma questão discursiva",
            examinador_id="prof_pereira",
            session_id="test_123",
            conversation_history=[],
            rag_results=[],
            web_results=[],
            intent="",
            final_response="",
            execution_path=[],
            sources_used=[]
        )
        print("✅ Estado inicial criado")
        
        # Configuração
        config = {
            "configurable": {
                "thread_id": "test_thread_123"
            }
        }
        print("✅ Configuração preparada")
        
        # Executar workflow
        print("🚀 Executando workflow...")
        steps_count = 0
        final_result = None
        
        for step in workflow.stream(initial_state, config=config):
            steps_count += 1
            print(f"📍 Step {steps_count}: {list(step.keys())}")
            final_result = step
            
            # Limite para evitar loop infinito
            if steps_count > 10:
                print("⚠️ Muitos steps, interrompendo...")
                break
        
        print(f"✅ Workflow concluído com {steps_count} steps")
        
        # Verificar resultado
        if final_result:
            state_key = list(final_result.keys())[0]
            final_state = final_result[state_key]
            response = final_state.get('final_response', 'Não encontrado')
            print(f"📝 Resposta final: {response[:100]}...")
            return True
        else:
            print("❌ Nenhum resultado final")
            return False
            
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_simple_workflow()