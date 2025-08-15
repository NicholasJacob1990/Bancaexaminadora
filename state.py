# state.py

"""
Módulo de Estado

Define a estrutura de dados (AgentState) que é passada entre os nós do grafo.
"""

from typing import List, Dict, Any, TypedDict, Optional

class AgentState(TypedDict, total=False):
    """Representa o estado completo do fluxo do agente."""
    # Entradas do usuário
    question: str
    examinador_id: str
    
    # Gerenciamento de sessão
    session_id: str
    conversation_history: List[Dict[str, Any]]

    # Configuração carregada
    examinador_config: Dict[str, Any]

    # Dados coletados
    rag_results: List[Dict[str, Any]]
    web_results: List[Dict[str, Any]]
    
    # Análise e Rota
    intent: str
    
    # Saída final
    final_response: str
    
    # Metadados da execução
    execution_path: List[str]
    sources_used: List[str]