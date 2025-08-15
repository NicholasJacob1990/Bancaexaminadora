# main.py

"""
Ponto de Entrada Principal

Inicia o agente e gerencia o loop de interação com o usuário no console.
"""

import time

# Importações dos nossos módulos
from workflow import create_workflow
from state import AgentState
from utils import create_session_id, add_to_history

def run_chat_session():
    """Inicia uma sessão de chat interativa no console."""
    
    # 1. Cria e compila o workflow do agente
    app = create_workflow()
    
    # 2. Configura a sessão
    session_id = create_session_id()
    config = {"configurable": {"thread_id": session_id}}
    conversation_history = []
    
    print("\n--- Assistente Jurídico Avançado ---")
    print("Olá! Sou seu assistente de IA. Digite 'sair' para terminar.")
    
    # 3. Seleção do Examinador
    examinador_id = "prof_joao_silva" # Pode ser substituído por um input()
    print(f"Examinador selecionado: {examinador_id}")
    
    # 4. Loop de conversação
    while True:
        question = input("\nVocê: ")
        if question.lower() == 'sair':
            print("Até logo!")
            break
            
        start_time = time.time()
        
        # Adiciona a pergunta do usuário ao histórico
        conversation_history = add_to_history(conversation_history, "user", question)
        
        # 5. Prepara o estado inicial para esta execução
        initial_state: AgentState = {
            "question": question,
            "examinador_id": examinador_id,
            "session_id": session_id,
            "conversation_history": conversation_history,
        }
        
        # 6. Invoca o workflow
        final_state = app.invoke(initial_state, config=config)
        
        # 7. Exibe a resposta e atualiza o histórico
        response = final_state.get('final_response', "Desculpe, não consegui gerar uma resposta.")
        conversation_history = add_to_history(conversation_history, "assistant", response)
        
        end_time = time.time()
        
        print(f"\nAssistente: {response}")
        print(f"(Fontes: {final_state.get('sources_used', [])})")
        print(f"(Caminho: {final_state.get('execution_path', [])})")
        print(f"(Tempo: {end_time - start_time:.2f}s)")

if __name__ == "__main__":
    run_chat_session()