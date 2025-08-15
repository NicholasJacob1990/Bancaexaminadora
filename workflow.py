# workflow.py

"""
Módulo do Workflow

Define e compila o grafo LangGraph que orquestra a execução dos nós.
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# Importações dos nossos módulos
from state import AgentState
from graph_nodes import (
    load_examiner_node,
    intent_detection_node,
    parallel_search_node,
    generate_response_node,
)

def create_workflow():
    """Cria e compila o grafo de execução do agente."""
    
    workflow = StateGraph(AgentState)

    # Adicionar os nós ao grafo
    workflow.add_node("load_examiner", load_examiner_node)
    workflow.add_node("intent_detection", intent_detection_node)
    workflow.add_node("parallel_search", parallel_search_node)
    workflow.add_node("generate_response", generate_response_node)

    # Definir as arestas (o fluxo)
    workflow.set_entry_point("load_examiner")
    workflow.add_edge("load_examiner", "intent_detection")
    workflow.add_edge("intent_detection", "parallel_search")
    workflow.add_edge("parallel_search", "generate_response")
    workflow.add_edge("generate_response", END)
    
    # Compilar o grafo com um "checkpointer" para memória
    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    
    print("INFO: Workflow do agente compilado com sucesso.")
    return app