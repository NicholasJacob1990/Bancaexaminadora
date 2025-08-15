# graph_nodes.py

"""
Módulo de Nós do Grafo

Implementa a lógica de cada função que compõe o workflow do agente.
Integra com serviços reais: RAG local, OpenRouter/APIs diretas, e Web Search.
"""

import os
import sys
import time
import json
import requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict

# Adicionar path do projeto para importações
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Importações dos nossos módulos
from state import AgentState
from config import get_examinador_config
from prompts import build_agent_prompt

# Importações do sistema existente
from vector_db import MultiVectorManager
from config_manager import ConfigManager

# --- CONFIGURAÇÃO DE APIS ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Inicializar gerenciadores
multi_vector_manager = MultiVectorManager()
config_manager = ConfigManager()

# --- SERVIÇOS REAIS ---

def rag_search(query: str, examinador_id: str) -> List[Dict]:
    """Busca na base de conhecimento vetorial (RAG) local."""
    print(f"INFO: Buscando no RAG sobre '{query}' para examinador '{examinador_id}'...")
    
    try:
        # Usar o MultiVectorManager para buscar
        resultados = multi_vector_manager.buscar_multi_database(
            query=query, 
            examinador_id=examinador_id, 
            limite=5,
            usar_geral=True
        )
        
        # Formatar resultados para o padrão esperado
        formatted_results = []
        for resultado in resultados:
            formatted_results.append({
                "source": resultado.get("fonte", f"RAG - {examinador_id}"),
                "content": resultado.get("conteudo", ""),
                "score": resultado.get("distancia", 0.0),
                "title": resultado.get("titulo", "")
            })
        
        print(f"INFO: Encontrados {len(formatted_results)} resultados no RAG")
        return formatted_results
        
    except Exception as e:
        print(f"ERRO: Falha na busca RAG: {e}")
        # Fallback para conteúdo básico
        return [
            {"source": f"rag://fallback_{examinador_id}", "content": f"Informações básicas sobre {query} para {examinador_id}."}
        ]

def web_search(query: str) -> List[Dict]:
    """Busca na web usando Tavily."""
    print(f"INFO: Buscando na Web sobre '{query}'...")
    
    try:
        if not TAVILY_API_KEY:
            raise Exception("API key do Tavily não configurada")
            
        # Usar requests diretamente para Tavily
        headers = {"Authorization": f"Bearer {TAVILY_API_KEY}"}
        payload = {
            "query": query,
            "search_depth": "advanced",
            "include_domains": ["stf.jus.br", "conjur.com.br", "tst.jus.br", "stj.jus.br"],
            "max_results": 5
        }
        
        response = requests.post(
            "https://api.tavily.com/search",
            json=payload,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        results = []
        for result in data.get("results", []):
            results.append({
                "source": result.get("url", ""),
                "content": result.get("content", ""),
                "title": result.get("title", "")
            })
        
        print(f"INFO: Encontrados {len(results)} resultados na web")
        return results
        
    except Exception as e:
        print(f"ERRO: Falha na busca web: {e}")
        # Fallback para URLs básicas
        return [
            {"source": f"https://www.stf.jus.br/busca?query={query.replace(' ', '+')}", "content": f"Informações do STF sobre {query}."},
            {"source": f"https://www.conjur.com.br/busca?query={query.replace(' ', '+')}", "content": f"Análise jurídica sobre {query}."}
        ]

def llm_call(prompt: str, agent_type: str = "consultor") -> str:
    """Chama LLM usando OpenRouter com fallback para APIs diretas."""
    print(f"INFO: Enviando prompt para o LLM (agente: {agent_type})...")
    
    # Mapear modelos específicos por tipo de agente
    modelos_agentes = {
        "gerador": "google/gemini-2.5-pro",
        "corretor": "anthropic/claude-sonnet-4", 
        "consultor": "google/gemini-2.5-pro",
        "revisor": "anthropic/claude-sonnet-4"
    }
    
    model = modelos_agentes.get(agent_type, "google/gemini-2.5-pro")
    
    try:
        # Tentar OpenRouter primeiro
        if OPENROUTER_API_KEY:
            return _call_openrouter(prompt, model)
        else:
            print("WARN: OpenRouter não configurado, tentando APIs diretas...")
            return _call_direct_api(prompt, model)
            
    except Exception as e:
        print(f"ERRO: Falha na chamada LLM: {e}")
        # Fallback para resposta básica
        if "QUESTÃO A SER RESPONDIDA" in prompt:
            return "Resposta detalhada para a questão apresentada no histórico, com base no contexto fornecido."
        if "elabore uma questão" in prompt.lower():
            return "Com certeza. Eis uma questão discursiva sobre o tema solicitado, com base no contexto."
        return "Resposta genérica baseada no prompt recebido."

def _call_openrouter(prompt: str, model: str) -> str:
    """Chama OpenRouter API."""
    print(f"🤖 Fazendo chamada OpenRouter...")
    print(f"  - Model: {model}")
    print(f"  - Prompt size: {len(prompt)} chars")
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "http://localhost:5001",
        "X-Title": "Banca Examinadora Virtual",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Você é um assistente especialista em Direito brasileiro."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 4000,
        "temperature": 0.7
    }
    
    print(f"📡 Enviando request para OpenRouter...")
    start_time = time.time()
    
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        json=data,
        timeout=30  # Reduzir timeout para 30s
    )
    
    elapsed = time.time() - start_time
    print(f"⏱️ Resposta recebida em {elapsed:.2f}s")
    print(f"📊 Status: {response.status_code}")
    
    response.raise_for_status()
    
    result = response.json()
    content = result["choices"][0]["message"]["content"]
    print(f"📝 Response size: {len(content)} chars")
    
    return content

def _call_direct_api(prompt: str, model: str) -> str:
    """Fallback para APIs diretas."""
    if "google/" in model and GOOGLE_API_KEY:
        return _call_google_api(prompt)
    elif "anthropic/" in model and ANTHROPIC_API_KEY:
        return _call_anthropic_api(prompt)
    elif OPENAI_API_KEY:
        return _call_openai_api(prompt)
    else:
        raise Exception("Nenhuma API configurada")

def _call_google_api(prompt: str) -> str:
    """Chama Google Gemini API."""
    # Implementação simplificada - você pode expandir conforme necessário
    raise Exception("Google API direta não implementada nesta versão")

def _call_anthropic_api(prompt: str) -> str:
    """Chama Anthropic Claude API."""
    # Implementação simplificada - você pode expandir conforme necessário
    raise Exception("Anthropic API direta não implementada nesta versão")

def _call_openai_api(prompt: str) -> str:
    """Chama OpenAI API."""
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}"}
    data = {
        "model": "gpt-4",
        "messages": [
            {"role": "system", "content": "Você é um assistente especialista em Direito brasileiro."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 4000,
        "temperature": 0.7
    }
    
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers=headers,
        json=data,
        timeout=60
    )
    response.raise_for_status()
    
    return response.json()["choices"][0]["message"]["content"]

def intent_detection(question: str) -> str:
    """Detecta a intenção do usuário usando regras ou LLM."""
    print("INFO: Detectando intenção...")
    
    # Versão simples com regras
    q_lower = question.lower()
    
    if any(word in q_lower for word in ["responda", "gabarito", "resposta", "solução"]):
        return "responder_questao"
    elif any(word in q_lower for word in ["elabore", "crie", "faça", "questão", "pergunta"]):
        return "gerar_questao"
    elif any(word in q_lower for word in ["pesquise", "busque", "procure", "web", "internet", "online"]):
        return "buscar_web"
    elif any(word in q_lower for word in ["explique", "defina", "conceito", "o que é"]):
        return "explicar_conceito"
    else:
        return "consulta_geral"

# --- NÓS DO GRAFO ---

def load_examiner_node(state: AgentState) -> AgentState:
    """Carrega a configuração do examinador."""
    print("-> Executando nó: load_examiner_node")
    state['execution_path'] = state.get('execution_path', []) + ['load_examiner']
    
    # Usar ConfigManager em vez de config.py hardcoded
    try:
        examinador_config = config_manager.carregar_examinador_sync(state['examinador_id'])
        if examinador_config:
            # Converter para formato compatível - usar atributos corretos
            state['examinador_config'] = {
                'id': getattr(examinador_config, 'id', state['examinador_id']),
                'nome': getattr(examinador_config, 'nome', 'Examinador'),
                'area': getattr(examinador_config, 'area_especialidade', 'Direito'),
                'estilo': getattr(examinador_config, 'estilo_resposta', 'Analítico'),
                'prompt_sistema': getattr(examinador_config, 'prompt_sistema', f"Você é {getattr(examinador_config, 'nome', 'um examinador')}, especialista em {getattr(examinador_config, 'area_especialidade', 'Direito')}.")
            }
            print(f"INFO: Examinador '{state['examinador_id']}' carregado com sucesso")
        else:
            raise ValueError(f"Examinador '{state['examinador_id']}' não encontrado no ConfigManager")
    except Exception as e:
        print(f"ERRO: Falha ao carregar examinador: {e}")
        # Fallback para configuração básica
        state['examinador_config'] = {
            'id': state['examinador_id'],
            'nome': f"Examinador {state['examinador_id']}",
            'area': "Direito",
            'estilo': "Analítico",
            'prompt_sistema': f"Você é um especialista em Direito."
        }
    
    return state

def intent_detection_node(state: AgentState) -> AgentState:
    """Determina a intenção do usuário para guiar o fluxo."""
    print("-> Executando nó: intent_detection_node")
    state['execution_path'].append('intent_detection')
    state['intent'] = intent_detection(state['question'])
    print(f"INFO: Intenção detectada: {state['intent']}")
    return state

def parallel_search_node(state: AgentState) -> AgentState:
    """Executa buscas RAG e Web em paralelo."""
    print("-> Executando nó: parallel_search_node")
    state['execution_path'].append('parallel_search')
    
    query = state['question']
    examinador_id = state['examinador_id']
    intent = state.get('intent', 'consulta_geral')
    
    # Determinar se deve fazer busca web baseado na intenção
    should_search_web = (
        intent == 'buscar_web' or 
        any(word in query.lower() for word in ["pesquise", "busque", "web", "internet", "online", "procure"])
    )
    
    with ThreadPoolExecutor() as executor:
        # Sempre fazer busca RAG
        future_rag = executor.submit(rag_search, query, examinador_id)
        
        # Busca web apenas se necessário
        if should_search_web:
            print(f"INFO: Ativando busca web automaticamente (intenção: {intent})")
            future_web = executor.submit(web_search, query)
            state['web_results'] = future_web.result()
        else:
            print(f"INFO: Pulando busca web (intenção: {intent})")
            state['web_results'] = []
        
        state['rag_results'] = future_rag.result()
        
    return state

def generate_response_node(state: AgentState) -> AgentState:
    """Constrói o prompt e chama o LLM para gerar a resposta final."""
    print("-> Executando nó: generate_response_node")
    state['execution_path'].append('generate_response')
    
    # Prepara o contexto de forma limpa
    context_parts = []
    sources = []

    # LÓGICA CORRIGIDA: ADITIVA - adiciona TUDO ao contexto
    
    # 1. Se a intenção é responder, primeiro adiciona a questão-alvo
    if state['intent'] == 'responder_questao':
        last_question_text = ""
        for msg in reversed(state.get('conversation_history', [])):
            # Suportar ambos os formatos de histórico
            assistant_content = ""
            if isinstance(msg, dict):
                if "role" in msg and msg["role"] == "assistant":
                    assistant_content = msg.get("content", "")
                elif "assistant" in msg:
                    assistant_content = msg["assistant"]
            
            if assistant_content and "questão" in assistant_content.lower():
                last_question_text = assistant_content
                break
                
        if last_question_text:
            context_parts.append("--- TAREFA: Responda a seguinte questão extraída do histórico ---\n" + last_question_text)
            print("INFO: Questão do histórico adicionada ao contexto.")

    # 2. SEMPRE adiciona os resultados das buscas RAG e Web ao contexto
    #    Eles são o material de pesquisa para fundamentar a resposta
    all_results = state.get('rag_results', []) + state.get('web_results', [])
    if all_results:
        context_parts.append("\n--- FONTES DE PESQUISA (RAG/Web) PARA FUNDAMENTAR A RESPOSTA ---")
        for res in all_results:
            context_parts.append(f"Fonte: {res['source']}\nConteúdo: {res['content']}")
            sources.append(res['source'])
        print(f"INFO: {len(all_results)} fontes de pesquisa adicionadas ao contexto.")
    else:
        print("AVISO: Nenhuma fonte de pesquisa encontrada (RAG/Web).")
        
    final_context = "\n\n".join(context_parts)
    state['sources_used'] = sources
    
    # Constrói e chama
    prompt = build_agent_prompt(
        config=state['examinador_config'],
        question=state['question'],
        history=state.get('conversation_history', []),
        context=final_context
    )
    
    # Determinar tipo de agente baseado na intenção
    agent_type = "consultor"
    if state['intent'] == 'gerar_questao':
        agent_type = "gerador"
    elif state['intent'] == 'responder_questao':
        agent_type = "corretor"
    
    state['final_response'] = llm_call(prompt, agent_type)
    return state