#!/usr/bin/env python3
"""
Teste do sistema modular - executa algumas interações de exemplo
"""

import time
from workflow import create_workflow
from state import AgentState
from utils import create_session_id, add_to_history

def test_modular_system():
    """Testa o sistema modular com algumas perguntas de exemplo."""
    
    print("🧪 TESTE DO SISTEMA MODULAR")
    print("="*50)
    
    # 1. Cria e compila o workflow
    app = create_workflow()
    
    # 2. Configura a sessão
    session_id = create_session_id()
    config = {"configurable": {"thread_id": session_id}}
    conversation_history = []
    
    # 3. Lista de perguntas para testar
    perguntas = [
        "Elabore uma questão sobre princípios constitucionais",
        "Explique o princípio da legalidade",
        "O que são direitos fundamentais?"
    ]
    
    examinador_id = "prof_joao_silva"
    print(f"📚 Examinador selecionado: {examinador_id}\n")
    
    # 4. Testa cada pergunta
    for i, pergunta in enumerate(perguntas, 1):
        print(f"🔍 TESTE {i}: {pergunta}")
        print("-" * 40)
        
        start_time = time.time()
        
        # Adiciona ao histórico
        conversation_history = add_to_history(conversation_history, "user", pergunta)
        
        # Prepara estado inicial
        initial_state: AgentState = {
            "question": pergunta,
            "examinador_id": examinador_id,
            "session_id": session_id,
            "conversation_history": conversation_history,
        }
        
        try:
            # Invoca o workflow
            final_state = app.invoke(initial_state, config=config)
            
            # Exibe resultados
            response = final_state.get('final_response', "Erro: resposta não gerada")
            conversation_history = add_to_history(conversation_history, "assistant", response)
            
            end_time = time.time()
            
            print(f"💬 Resposta: {response}")
            print(f"📊 Fontes: {len(final_state.get('sources_used', []))} fontes")
            print(f"🔄 Caminho: {' → '.join(final_state.get('execution_path', []))}")
            print(f"⏱️  Tempo: {end_time - start_time:.2f}s")
            print(f"🎯 Intenção detectada: {final_state.get('intent', 'N/A')}")
            
        except Exception as e:
            print(f"❌ Erro no teste {i}: {e}")
            import traceback
            traceback.print_exc()
        
        print("\n" + "="*50 + "\n")
    
    print("✅ Teste concluído!")

if __name__ == "__main__":
    test_modular_system()