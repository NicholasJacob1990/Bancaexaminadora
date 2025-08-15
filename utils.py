# utils.py

"""
Módulo de Utilidades

Contém funções auxiliares para formatação, gerenciamento de histórico e outras tarefas comuns.
"""
import uuid
from datetime import datetime
from typing import List, Dict, Any

def create_session_id() -> str:
    """Cria um ID de sessão único."""
    return str(uuid.uuid4())

def add_to_history(history: List[Dict], role: str, content: str) -> List[Dict]:
    """Adiciona uma mensagem ao histórico de conversa."""
    history.append({"role": role, "content": content, "timestamp": datetime.now().isoformat()})
    return history

def format_abnt_references(sources: List[str]) -> str:
    """Formata uma lista de URLs em um estilo simplificado tipo ABNT."""
    if not sources:
        return ""
    
    hoje = datetime.now().strftime("%d %b. %Y").lower()
    referencias_formatadas = []
    
    for i, url in enumerate(sources, 1):
        # Em um sistema real, você poderia extrair o título da página aqui
        titulo = f"DOCUMENTO ONLINE {i}"
        referencias_formatadas.append(
            f"{titulo}. Disponível em: <{url}>. Acesso em: {hoje}."
        )
        
    return "\n\n📚 **Referências (ABNT):**\n" + "\n".join(referencias_formatadas)