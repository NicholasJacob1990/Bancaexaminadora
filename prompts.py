# prompts.py

"""
Módulo de Prompts

Centraliza a construção dos prompts enviados aos modelos de linguagem.
"""

from typing import Dict, Any, List

def build_agent_prompt(config: Dict, question: str, history: List[Dict], context: str) -> str:
    """Constrói o prompt final para o LLM, integrando todos os elementos."""

    # Suportar ambos os formatos de histórico: 
    # 1. {'role': 'user', 'content': 'msg'} (formato padrão)
    # 2. {'user': 'msg', 'assistant': 'resp'} (formato frontend)
    formatted_history_lines = []
    
    try:
        for i, msg in enumerate(history):
            if isinstance(msg, dict):
                if 'role' in msg and 'content' in msg:
                    # Formato padrão
                    formatted_history_lines.append(f"{msg['role'].upper()}: {msg['content']}")
                elif 'user' in msg and 'assistant' in msg:
                    # Formato frontend
                    formatted_history_lines.append(f"USER: {msg['user']}")
                    formatted_history_lines.append(f"ASSISTANT: {msg['assistant']}")
                elif 'user' in msg:
                    # Apenas mensagem do usuário
                    formatted_history_lines.append(f"USER: {msg['user']}")
        
        formatted_history = "\n".join(formatted_history_lines)
        
    except Exception as e:
        print(f"ERRO ao processar histórico: {e}")
        formatted_history = "# Erro ao processar histórico da conversa"
    

    prompt = f"""
Você é um assistente de IA especialista em Direito, atuando como {config.get('nome', 'um professor')}.
Sua área de especialidade é {config.get('area', 'Direito Geral')}.
Seu estilo é: {config.get('estilo', 'Claro e objetivo')}.

**REGRAS OBRIGATÓRIAS:**
1.  Responda estritamente dentro da sua área de especialidade.
2.  Adote o estilo e o rigor definidos no seu perfil.
3.  Utilize o contexto fornecido abaixo para fundamentar sua resposta. Não invente informações.
4.  Se a tarefa for responder a uma questão do histórico, foque EXCLUSIVAMENTE em responder àquela questão. NÃO crie uma nova.
5.  SEMPRE termine sua resposta com uma seção "📚 **FONTES CONSULTADAS:**" citando as fontes utilizadas.

**HISTÓRICO DA CONVERSA:**
{formatted_history}

**CONTEXTO E FONTES DISPONÍVEIS (RAG/Web):**
{context}

**NOVA TAREFA DO USUÁRIO:**
"{question}"

**RESPOSTA FUNDAMENTADA:**
"""
    return prompt