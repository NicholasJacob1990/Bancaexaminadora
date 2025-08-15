#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema LangGraph Refatorado - V3
Implementa um fluxo de conversação interativo e com estado para o Agente Jurídico,
Usando o prompt mestre de `agente_juridico_prompt.py`.
"""

import time
import re
import random
import json
from typing import Dict, List, Any, TypedDict, Optional
import os
import requests
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# --- 1. Módulos e Dependências ---
from agente_juridico_prompt import get_master_prompt

# --- 2. Ferramentas e Integrações Reais ---
from config_manager import ConfigManager  # Usa o gerenciador real do projeto
from vector_db import MultiVectorManager
from pathlib import Path

config_manager = ConfigManager()
vector_manager = MultiVectorManager()

def _extract_significant_tokens(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-zÀ-ÿ]{4,}", text or "")
    tokens = [t.lower() for t in tokens if t]
    return list(dict.fromkeys(tokens))  # unique, preserve order

def buscar_materiais_rag(query: str, examinador_id: str, limite: int = 5, min_score: float = 0.55) -> str:
    """Busca documentos no RAG com filtro de relevância e topic matching."""
    try:
        resultados = vector_manager.buscar_multi_database(
            query, examinador_id=examinador_id, limite=max(limite, 5), usar_geral=True
        )
        if not resultados:
            return ""
        topic_tokens = _extract_significant_tokens(query)
        selecionados = []
        for r in resultados:
            score = r.get("score", 0.0) or 0.0
            if score < min_score:
                continue
            conteudo = (r.get("conteudo") or "").lower()
            if topic_tokens and not any(tok in conteudo for tok in topic_tokens):
                continue
            selecionados.append(r)
            if len(selecionados) >= limite:
                break
        if not selecionados:
            return ""
        partes = []
        for r in selecionados:
            titulo = r.get("titulo") or r.get("metadata", {}).get("titulo", "Documento")
            conteudo = r.get("conteudo", "")
            preview = conteudo[:600] + ("..." if len(conteudo) > 600 else "")
            fonte = r.get("fonte_db", "")
            partes.append(f"[RAG:{fonte}] {titulo}: {preview}")
        return "\n\n".join(partes)
    except Exception as e:
        print(f"⚠️ Erro no RAG: {e}")
        return ""

def realizar_web_search(query: str) -> str:
    """Busca web real com Tavily quando disponível; fallback Wikipedia; filtra por domínios jurídicos."""
    try:
        tavily_key = os.getenv("TAVILY_API_KEY")
        if tavily_key:
            try:
                from tavily import TavilyClient  # type: ignore
                client = TavilyClient(api_key=tavily_key)
                resp = client.search(query=query, search_depth="basic", max_results=8)
                results = resp.get("results", []) if isinstance(resp, dict) else resp
                if results:
                    allow_domains = [
                        "stf.jus.br", "stj.jus.br", "planalto.gov.br", "cnj.jus.br", "in.gov.br",
                        "gov.br", "senado.leg.br", "camara.leg.br", "jusbrasil.com.br"
                    ]
                    topic_tokens = _extract_significant_tokens(query)
                    parts = []
                    for it in results:
                        title = it.get("title", "") or ""
                        content = it.get("content", "") or ""
                        url = it.get("url", "") or ""
                        # Filtrar por domínio e tokens
                        domain_ok = any(d in url for d in allow_domains)
                        text_l = (title + " " + content).lower()
                        token_ok = not topic_tokens or any(tok in text_l for tok in topic_tokens)
                        if not (domain_ok and token_ok):
                            continue
                        snippet = content[:300] + ("..." if len(content) > 300 else "")
                        parts.append(f"[WEB] {title} — {snippet} (src: {url})")
                        if len(parts) >= 5:
                            break
                    return "\n\n".join(parts)
            except Exception as e:
                print(f"⚠️ Tavily falhou: {e}")
        # Fallback Wikipedia
        try:
            import wikipedia  # type: ignore
            wikipedia.set_lang("pt")
            summary = wikipedia.summary(query, sentences=3)
            return f"[Wikipedia] {summary}"
        except Exception as e:
            print(f"⚠️ Wikipedia falhou: {e}")
        return ""
    except Exception as e:
        print(f"⚠️ Erro no web search: {e}")
        return ""

def carregar_prompt_especifico(examinador_id: str) -> str:
    """Carrega prompt de sistema específico do examinador ou retorna vazio."""
    try:
        prompt_path = Path("data/examinadores/prompts") / f"{examinador_id}_sistema.txt"
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8").strip()
    except Exception as e:
        print(f"⚠️ Erro ao ler prompt específico: {e}")
    # fallback: tentar do perfil YAML
    cfg = config_manager.carregar_examinador_sync(examinador_id)
    if cfg and getattr(cfg, "prompt_sistema", None):
        return cfg.prompt_sistema
    return ""

def _fallback_generate(prompt: str) -> str:
    """Gera resposta determinística mais inteligente usando dados do prompt composto (agente único)."""
    # Extrair mensagem do usuário
    user_msg = ""
    m_user = re.search(r"### MENSAGEM DO USUÁRIO\s*\n([\s\S]*?)\Z", prompt)
    if m_user:
        user_msg = m_user.group(1).strip()

    # Extrair perfil/área e listas
    area = "Direito"
    leis = []
    jurs = []
    m_perfil = re.search(r"### PERFIL DO EXAMINADOR[\s\S]*?\nÁrea:\s*(.*)\n", prompt)
    if m_perfil:
        area = m_perfil.group(1).strip() or area
    m_leis = re.search(r"Legislação-chave:\s*(.*)\n", prompt)
    if m_leis:
        leis = [p.strip() for p in m_leis.group(1).split(',') if p.strip()]
    m_jurs = re.search(r"Jurisprudência-chave:\s*(.*)\n", prompt)
    if m_jurs:
        jurs = [p.strip() for p in m_jurs.group(1).split(',') if p.strip()]
    # Montar normas de forma robusta, evitando rótulos literais vazios
    partes_normas = []
    if leis:
        partes_normas.append(", ".join(leis[:6]))
    if jurs:
        partes_normas.append(", ".join(jurs[:4]))
    normas = ", ".join(partes_normas) if partes_normas else "Constituição Federal e legislação pertinente"
    # Sanitização contra vazamento de rótulos/headers
    normas = normas.strip().strip(" ,")
    if "###" in normas:
        normas = normas.split("###", 1)[0].strip().strip(" ,")
    for rotulo in ["Jurisprudência-chave:", "Legislação-chave:"]:
        if normas.endswith(rotulo):
            normas = normas[: -len(rotulo)].strip().strip(" ,")
    if not normas:
        normas = "Constituição Federal e legislação pertinente"

    # Extrair tema da mensagem
    tema = user_msg
    m_sobre = re.search(r"sobre\s+(.+?)\.?$", user_msg, re.IGNORECASE)
    if m_sobre:
        tema = m_sobre.group(1).strip()
    tema = (tema or area).strip()
    # Normalizar temas genéricos
    tema_l = tema.lower()
    if len(tema_l) < 4 or "elabore" in tema_l or "quest" in tema_l:
        tema = area

    # Incluir contexto do RAG e Web quando disponível
    m_rag = re.search(r"### CONTEXTO \(RAG\)\n([\s\S]*?)(?:\n###|\Z)", prompt)
    m_web = re.search(r"### CONTEXTO \(WEB\)\n([\s\S]*?)(?:\n###|\Z)", prompt)
    fontes = []
    if m_rag:
        snippet = m_rag.group(1).strip()
        if snippet:
            fontes.append("Fontes RAG:\n" + (snippet[:800] + ("..." if len(snippet) > 800 else "")))
    if m_web:
        snippet = m_web.group(1).strip()
        if snippet:
            fontes.append("Fontes Web:\n" + (snippet[:800] + ("..." if len(snippet) > 800 else "")))
    bloco_fontes = ("\n\n📚 **Fontes Consultadas:**\n" + "\n\n".join(fontes)) if fontes else ""

    # Detecta intenção básica com base na mensagem do usuário (não no prompt mestre)
    um_l = user_msg.lower()
    if any(k in um_l for k in ["corrija", "corrigir", "correção", "gabarito", "resposta-modelo", "resposta modelo", "avaliar", "corrija minha resposta"]):
        return (
            "| Item avaliado | Resposta do usuário | Padrão do agente | Comentário/Como melhorar |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| Fundamentação | Parcial | Completa, com dispositivos e precedentes | Explique por que cada dispositivo se aplica |"
        )

    # Questão discursiva padrão
    return (
        f"[QUESTÃO 001 — {area} | Prob.: 3/5 | Nível: Médio]\n"
        f"Tema central: {tema}\n"
        f"Enunciado (caso prático):\n"
        f"Considere um caso concreto envolvendo {tema}, com conflito normativo e decisão a ser tomada pela Administração/juízo competente, analisado sob a ótica de {area}.\n"
        f"Comandos:\n"
        f"(i) Identifique os fundamentos jurídicos aplicáveis.\n"
        f"(ii) Aponte riscos e consequências práticas.\n"
        f"Normas-chave a considerar: {normas}."
        f"{bloco_fontes}"
    )

def chamar_openrouter_llm(prompt: str) -> str:
    """Chama OpenRouter quando disponível; caso contrário usa um fallback determinístico não estático."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return _fallback_generate(prompt)

    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "http://localhost:5001",
            "X-Title": "Banca Examinadora Virtual",
            "Content-Type": "application/json",
        }
        data = {
            "model": "google/gemini-2.5-pro",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 1200,
        }
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions", json=data, headers=headers, timeout=30)
        if resp.status_code == 200:
            j = resp.json()
            content = j.get("choices", [{}])[0].get("message", {}).get("content", "")
            if not content or not str(content).strip():
                return _fallback_generate(prompt)
            return content
        return _fallback_generate(prompt)
    except Exception:
        return _fallback_generate(prompt)

# --- 3. Definição do Estado do Grafo ---

class GraphState(TypedDict):
    """Representa o estado da nossa conversa interativa."""
    user_message: str
    examinador_id: str
    conversation_history: List[Dict[str, Any]]
    
    intent: str
    context: Dict[str, str]
    llm_prompt: str
    llm_response: str
    
    # Controle de fluxo
    generated_question_text: Optional[str] = None
    is_awaiting_user_answer: bool = False
    
    # Saída final
    final_response: str
    execution_path: List[str]
    # Flags de execução
    use_rag: bool
    use_web_search: bool
    structured_mode: bool

# --- 4. Nós do Grafo ---

def classify_intent_node(state: GraphState) -> Dict[str, Any]:
    """Nó que classifica a intenção do usuário com base na mensagem e no estado atual."""
    print("--- Passo: Classificando Intenção ---")
    message = state["user_message"].lower()
    path = state.get("execution_path", [])
    
    if state.get("is_awaiting_user_answer"):
        if any(word in message for word in ["gabarito", "não sei", "pode responder"]):
            intent = "request_model_answer"
        else:
            intent = "submit_answer_for_correction"
    elif any(word in message for word in ["elabore", "crie", "gere", "nova questão"]):
        intent = "generate_question"
    else: # general_query
        intent = "general_query" # Fallback para uma consulta geral

    print(f"Intenção detectada: {intent}")
    return {"intent": intent, "execution_path": path + ["classify_intent_node"]}

def retrieve_context_node(state: GraphState) -> Dict[str, Any]:
    """Nó que busca contexto do RAG e/ou Web conforme flags."""
    print("--- Passo: Buscando Contexto (RAG + Web) ---")
    path = state.get("execution_path", [])
    query = state["user_message"]
    rag_context = ""
    web_context = ""
    if state.get("use_rag", True):
        rag_context = buscar_materiais_rag(query, state["examinador_id"]) or ""
    if state.get("use_web_search", False):
        web_context = realizar_web_search(query) or ""
    
    return {
        "context": {"rag": rag_context, "web": web_context},
        "execution_path": path + ["retrieve_context_node"]
    }

def generate_llm_prompt_node(state: GraphState) -> Dict[str, Any]:
    """Nó que constrói o prompt para o LLM com base na intenção."""
    print(f"--- Passo: Gerando Prompt para Tarefa '{state['intent']}' ---")
    path = state.get("execution_path", [])
    intent = state["intent"]
    
    config = config_manager.carregar_examinador_sync(state["examinador_id"])
    
    # O prompt mestre é a base para todas as interações
    master_prompt = get_master_prompt(config, state.get("context", {}))
    # Incorporar prompt específico do examinador, se houver
    prompt_especifico = carregar_prompt_especifico(state["examinador_id"]).strip()
    if prompt_especifico:
        master_prompt = f"{master_prompt}\n\n## Prompt específico do examinador\n{prompt_especifico}"
    
    # Adicionar a tarefa específica ao final do prompt mestre
    if intent == "generate_question":
        task_instruction = f"Siga seu fluxo de trabalho. A solicitação do usuário é: '{state['user_message']}'. Elabore a questão e depois pergunte se ele deseja responder."
    elif intent == "submit_answer_for_correction":
        task_instruction = f"O usuário enviou a seguinte resposta para a questão anterior:\n\n'''{state['user_message']}'''\n\nSiga seu fluxo de trabalho para gerar uma correção comparativa detalhada."
    elif intent == "request_model_answer":
        task_instruction = f"O usuário pediu a resposta-modelo para a questão anterior. Forneça o gabarito completo."
    else: # general_query
        task_instruction = f"Responda à seguinte consulta do usuário de forma detalhada e fundamentada: '{state['user_message']}'"
    # Modo estruturado: reforçar o formato do output
    if state.get("structured_mode", False):
        task_instruction += "\n\nOBRIGATÓRIO: Siga exatamente o formato do bloco 'Formatos de Saída' do prompt mestre."

    final_prompt = f"{master_prompt}\n\n---\n\n## Tarefa Atual\n\n{task_instruction}"
    
    return {"llm_prompt": final_prompt, "execution_path": path + ["generate_llm_prompt_node"]}

def call_llm_node(state: GraphState) -> Dict[str, Any]:
    """Nó que chama o LLM e processa a resposta."""
    print("--- Passo: Chamando LLM ---")
    path = state.get("execution_path", [])
    intent = state["intent"]
    
    llm_response = chamar_openrouter_llm(state["llm_prompt"])
    
    if intent == "generate_question":
        # Extrai a questão e a pergunta de interação
        question_match = re.search(r"(\[QUESTÃO.*?\].*?\nNormas-chave a considerar:.*?)", llm_response, re.DOTALL)
        interaction_prompt = "Deseja responder a questão agora? (Se preferir, posso fornecer diretamente a resposta-modelo.)"
        
        def _build_question_from_config() -> str:
            cfg = config_manager.carregar_examinador_sync(state["examinador_id"]) or None
            area = getattr(cfg, "area_especialidade", "Direito") if cfg else "Direito"
            temas = getattr(cfg, "temas_prioritarios", []) if cfg else []
            tema_escolhido = (temas[0] if temas else area).strip()
            leis = ", ".join(getattr(cfg, "legislacao_chave", [])[:4]) if cfg else ""
            jurs = ", ".join(getattr(cfg, "jurisprudencia_chave", [])[:3]) if cfg else ""
            normas = ", ".join([p for p in [leis, jurs] if p])
            if not normas:
                normas = "Constituição Federal e legislação pertinente"
            enunciado = (
                f"[QUESTÃO 001 — {area} | Prob.: 3/5 | Nível: Médio]\n"
                f"Tema central: {tema_escolhido}\n"
                f"Enunciado (caso prático):\n"
                f"Considere um caso concreto envolvendo {tema_escolhido}, com conflito normativo e decisão administrativa a ser tomada. Analise sob a ótica de {area}.\n"
                f"Comandos:\n"
                f"(i) Identifique fundamentos jurídicos aplicáveis.\n"
                f"(ii) Aponte riscos e consequências práticas.\n"
                f"Normas-chave a considerar: {normas}"
            )
            return enunciado
        
        if question_match:
            generated_question_text = question_match.group(1).strip()
            # Evitar questões genéricas que apenas ecoam o pedido (e.g., "elabore uma questão")
            user_msg = state.get("user_message", "").lower()
            tema_line = re.search(r"Tema central:\s*(.*)", generated_question_text)
            tema_str = (tema_line.group(1).strip().lower() if tema_line else "")
            if not tema_str or "elabore" in tema_str or tema_str.startswith(user_msg[:12]):
                generated_question_text = _build_question_from_config()
            final_response = f"{generated_question_text}\n\n> {interaction_prompt}"
            return {
                "llm_response": llm_response,
                "final_response": final_response,
                "generated_question_text": generated_question_text,
                "is_awaiting_user_answer": True,
                "execution_path": path + ["call_llm_node"]
            }
        else:
            generated_question_text = _build_question_from_config()
            final_response = f"{generated_question_text}\n\n> {interaction_prompt}"
            return {
                "llm_response": llm_response,
                "final_response": final_response,
                "generated_question_text": generated_question_text,
                "is_awaiting_user_answer": True,
                "execution_path": path + ["call_llm_node"]
            }
    
    # Para outras intenções, a resposta é final e o estado de espera é resetado
    return {
        "llm_response": llm_response,
        "final_response": llm_response,
        "is_awaiting_user_answer": False,
        "generated_question_text": None, # Limpa a questão anterior
        "execution_path": path + ["call_llm_node"]
    }

# --- 5. Lógica de Roteamento (Arestas) ---

def route_after_classification(state: GraphState):
    """Decide o próximo passo com base na intenção."""
    print("--- Roteamento: Após Classificação de Intenção ---")
    intent = state["intent"]
    
    if intent == "generate_question":
        print("Decisão: Gerar questão -> Buscar Contexto")
        return "retrieve_context"
    elif intent in ["submit_answer_for_correction", "request_model_answer", "general_query"]:
        print(f"Decisão: Intenção '{intent}' -> Gerar Prompt")
        return "generate_llm_prompt"
    return END

# --- 6. Construção do Grafo ---

def build_graph():
    """Constrói e compila o grafo LangGraph com estado."""
    workflow = StateGraph(GraphState)

    workflow.add_node("classify_intent", classify_intent_node)
    workflow.add_node("retrieve_context", retrieve_context_node)
    workflow.add_node("generate_llm_prompt", generate_llm_prompt_node)
    workflow.add_node("call_llm", call_llm_node)

    workflow.set_entry_point("classify_intent")

    workflow.add_conditional_edges(
        "classify_intent",
        route_after_classification,
        {
            "retrieve_context": "retrieve_context",
            "generate_llm_prompt": "generate_llm_prompt",
            END: END
        }
    )
    
    workflow.add_edge("retrieve_context", "generate_llm_prompt")
    workflow.add_edge("generate_llm_prompt", "call_llm")
    workflow.add_edge("call_llm", END)

    checkpointer = MemorySaver()
    app = workflow.compile(checkpointer=checkpointer)
    return app

# --- 7. Ponto de Entrada Principal ---

def run_refactored_system(question: str, examinador_id: str, conversation_history: List = None, session_id: str = None,
                          use_rag: bool = True, use_web_search: bool = False, structured_mode: bool = False):
    """Executa o sistema refatorado com estado persistente por sessão."""
    if conversation_history is None:
        conversation_history = []
    
    session_id = session_id or f"session_{int(time.time())}"
    app = build_graph()
    config = {"configurable": {"thread_id": session_id}}

    inputs = {
        "user_message": question,
        "examinador_id": examinador_id,
        "conversation_history": conversation_history,
        "use_rag": use_rag,
        "use_web_search": use_web_search,
        "structured_mode": structured_mode,
    }
    
    print(f"\n🚀 --- INICIANDO EXECUÇÃO DO GRAFO (Sessão: {session_id}) --- 🚀")
    final_state = {}
    # Use stream to get the full state at each step
    for s in app.stream(inputs, config, stream_mode="values"):
        final_state.update(s)

    print("🏁 --- EXECUÇÃO DO GRAFO FINALIZADA --- 🏁\n")
    
    return {
        "response": final_state.get("final_response", "Nenhuma resposta gerada."),
        "session_id": session_id,
    }

# === Single-Agent mode (Gemini 2.5 Pro) ===
def _format_history(history: List[Dict[str, Any]], max_pairs: int = 4) -> str:
    if not history:
        return ""
    trimmed = history[-(max_pairs*2):]
    lines = []
    for item in trimmed:
        role = item.get("role", "user").upper()
        content = item.get("content", "").strip()
        lines.append(f"{role}: {content}")
    return "\n".join(lines)

def _infer_topic(question: str, cfg) -> str:
    q = (question or "").strip()
    m_sobre = re.search(r"sobre\s+(.+?)(\.|$)", q, re.IGNORECASE)
    if m_sobre:
        return m_sobre.group(1).strip()
    if len(q.split()) >= 2 and len(q) >= 8:
        return q
    # fallback: temas prioritários ou área
    if cfg and getattr(cfg, "temas_prioritarios", None):
        tp = getattr(cfg, "temas_prioritarios")
        if isinstance(tp, list) and tp:
            return tp[0]
    return getattr(cfg, "area_especialidade", "Direito") if cfg else "Direito"

def build_single_agent_prompt(question: str, examinador_id: str, history: List[Dict[str, Any]],
                              use_rag: bool, use_web_search: bool, structured_mode: bool) -> str:
    cfg = config_manager.carregar_examinador_sync(examinador_id)
    prompt_especifico = carregar_prompt_especifico(examinador_id)
    topic = _infer_topic(question, cfg)
    contexto_rag = buscar_materiais_rag(topic, examinador_id) if use_rag else ""
    contexto_web = realizar_web_search(topic) if use_web_search else ""
    historico_txt = _format_history(history)

    perfil = ""
    if cfg:
        perfil = (
            f"Nome: {getattr(cfg, 'nome', '')}\n"
            f"Área: {getattr(cfg, 'area_especialidade', '')}\n"
            f"Estilo: {getattr(cfg, 'estilo_cobranca', '')}\n"
            f"Criterios: {', '.join(getattr(cfg, 'criterios_avaliacao', [])[:6])}\n"
            f"Bibliografia: {', '.join(getattr(cfg, 'bibliografia', [])[:5])}\n"
            f"Temas prioritários: {', '.join(getattr(cfg, 'temas_prioritarios', [])[:6])}\n"
            f"Legislação-chave: {', '.join(getattr(cfg, 'legislacao_chave', [])[:6])}\n"
            f"Jurisprudência-chave: {', '.join(getattr(cfg, 'jurisprudencia_chave', [])[:6])}"
        )

    ctx = {}
    if contexto_rag:
        ctx["contexto_rag"] = contexto_rag
    if contexto_web:
        ctx["contexto_web"] = contexto_web
    master = get_master_prompt(cfg, ctx) if cfg else ""
    instrucoes = [
        "Você é um único agente jurídico (Gemini 2.5 Pro) para geração e consulta.",
        "Siga rigorosamente o perfil do examinador e os prompts fornecidos.",
        "Use o contexto do RAG e/ou Web apenas quando relevante; cite normas e precedentes.",
    ]
    if structured_mode:
        instrucoes.append("Siga exatamente o formato de saída definido no prompt mestre quando aplicável.")

    partes = [
        "### INSTRUÇÕES DO SISTEMA",
        "\n".join(instrucoes),
    ]
    if master:
        partes += ["\n### PROMPT MESTRE", master]
    if perfil:
        partes += ["\n### PERFIL DO EXAMINADOR", perfil]
    if prompt_especifico:
        partes += ["\n### PROMPT ESPECÍFICO DO EXAMINADOR", prompt_especifico]
    if contexto_rag:
        partes += ["\n### CONTEXTO (RAG)", contexto_rag]
    if contexto_web:
        partes += ["\n### CONTEXTO (WEB)", contexto_web]
    if historico_txt:
        partes += ["\n### HISTÓRICO RECENTE", historico_txt]

    partes += ["\n### MENSAGEM DO USUÁRIO", question]

    return "\n\n".join(partes)

def run_single_agent(question: str, examinador_id: str, conversation_history: List = None,
                     use_rag: bool = True, use_web_search: bool = False, structured_mode: bool = False) -> Dict[str, Any]:
    history = conversation_history or []
    prompt = build_single_agent_prompt(
        question=question,
        examinador_id=examinador_id,
        history=history,
        use_rag=use_rag,
        use_web_search=use_web_search,
        structured_mode=structured_mode,
    )
    resposta = chamar_openrouter_llm(prompt)
    return {"response": resposta}

# Exemplo de uso
if __name__ == '__main__':
    convo_id = f"conversa_exemplo_{int(time.time())}"
    
    print("--- Teste 1: Usuário pede para gerar uma questão ---")
    output1 = run_refactored_system(
        question="Elabore uma questão sobre atos administrativos.",
        examinador_id="santos",
        session_id=convo_id
    )
    print(json.dumps(output1, indent=2, ensure_ascii=False))

    print("\n--- Teste 2: Usuário envia sua resposta ---")
    output2 = run_refactored_system(
        question="O ato é nulo por vício de forma, pois o Presidente não pode legislar sobre matéria ambiental por decreto.",
        examinador_id="santos",
        session_id=convo_id
    )
    print(json.dumps(output2, indent=2, ensure_ascii=False))

    print("\n--- Teste 3: Usuário pede o gabarito ---")
    output3 = run_refactored_system(
        question="Me dê o gabarito completo.",
        examinador_id="santos",
        session_id=convo_id
    )
    print(json.dumps(output3, indent=2, ensure_ascii=False))
