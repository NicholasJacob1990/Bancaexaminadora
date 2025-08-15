#!/usr/bin/env python3
"""
Chat Frontend com Agentes LangGraph para Banca Examinadora Virtual
Interface de chat conversacional com agentes especializados.

Funcionalidades:
- Interface de chat moderna e responsiva
- Agentes LangGraph para geração de questões e correção
- Integração com RAG e perfis de examinadores existentes
- Geração de questões objetivas e discursivas
- Criação de espelhos de resposta
- Correção individualizada baseada em perfil

Autor: Sistema Banca Examinadora Virtual
"""

import os
import sys
import json
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
import uuid

# Importações LangGraph e LangChain
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.pydantic_v1 import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.runnables import RunnableLambda
from typing_extensions import TypedDict

# Importações para ferramentas web
try:
    from tavily import TavilyClient
    import wikipedia
    import arxiv
    import requests
    from bs4 import BeautifulSoup
    from serpapi import GoogleSearch
    WEB_TOOLS_AVAILABLE = True
    print("✅ Ferramentas web disponíveis")
except ImportError:
    print("⚠️ Ferramentas web não disponíveis - usando versão simulada")
    WEB_TOOLS_AVAILABLE = False

# Importações OpenRouter
try:
    from openai import OpenAI
    OPENROUTER_AVAILABLE = True
    print("✅ OpenRouter disponível")
except ImportError:
    print("⚠️ OpenRouter não disponível - usando fallback")
    OPENROUTER_AVAILABLE = False

# Importações locais
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config_manager import ConfigManager, ExaminadorConfig
from vector_db import MultiVectorManager

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'chat_banca_examinadora_2024'
socketio = SocketIO(app, cors_allowed_origins="*")

# Estado global
config_manager: Optional[ConfigManager] = None
vector_manager: Optional[MultiVectorManager] = None
agent_graph = None

# Clientes para ferramentas web
tavily_client = None
serper_api_key = None

# Configuração OpenRouter - Modelos de ponta especializados
OPENROUTER_MODELS = {
    "gerador": "meta-llama/llama-4-scout",  # Llama 4 Scout - Contexto 10M tokens + web search
    "corretor": "anthropic/claude-sonnet-4",  # Claude Sonnet 4.0 - Análise crítica superior
    "revisor": "openai/gpt-5"  # GPT-5 - Raciocínio complexo e validação final
}

# Função para criar LLM nativo OpenRouter (padrão único para todos os modelos)
def criar_llm_openrouter_nativo(agente_tipo: str, temperatura: float = 0.7):
    """
    Cria LLM usando OpenRouter nativamente no LangGraph
    Padrão único: ChatOpenAI + base_url OpenRouter + model específico
    """
    
    # Verificar se OpenRouter está disponível
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    if not openrouter_key:
        logger.warning(f"⚠️ OPENROUTER_API_KEY não encontrada para {agente_tipo}")
        return None
    
    # Obter modelo especializado
    modelo_especializado = OPENROUTER_MODELS.get(agente_tipo, "openai/gpt-4o")
    
    try:
        # Padrão único para todos os modelos de ponta via OpenRouter
        llm = ChatOpenAI(
            model=modelo_especializado,
            openai_api_key=openrouter_key,
            openai_api_base="https://openrouter.ai/api/v1",
            temperature=temperatura,
            timeout=60,  # Modelos de ponta podem precisar mais tempo
            default_headers={
                "HTTP-Referer": "https://banca-examinadora.local",
                "X-Title": "Banca Examinadora Virtual - LangGraph"
            }
        )
        
        logger.info(f"✅ {agente_tipo.capitalize()} usando {modelo_especializado} via OpenRouter nativo")
        return llm
        
    except Exception as e:
        logger.error(f"❌ Erro ao criar LLM OpenRouter para {agente_tipo}: {e}")
        return None

# Função de fallback para compatibilidade
def criar_llm_com_fallback(agente_tipo: str, temperatura: float = 0.7):
    """
    Fallback inteligente: OpenRouter Nativo → API Direta → Simulação
    Prioriza OpenRouter com modelos de ponta
    """
    
    # 1. Tentar OpenRouter nativo primeiro (modelos de ponta)
    llm_openrouter = criar_llm_openrouter_nativo(agente_tipo, temperatura)
    if llm_openrouter:
        return llm_openrouter
    
    # 2. Fallback para API direta (modelos padrão)
    try:
        logger.warning(f"⚠️ OpenRouter falhou, tentando API direta para {agente_tipo}")
        
        if agente_tipo == "corretor":
            # Tentar Anthropic direto para corretor
            return ChatOpenAI(
                model="gpt-4o",  # Fallback genérico
                temperature=temperatura,
                timeout=30
            )
        else:
            # OpenAI direto para outros
            return ChatOpenAI(
                model="gpt-4o",
                temperature=temperatura,
                timeout=30
            )
            
    except Exception as e:
        logger.warning(f"⚠️ API direta falhou para {agente_tipo}: {e}")
    
    # 3. Último recurso: LLM simulado
    logger.warning(f"⚠️ Usando LLM simulado para {agente_tipo}")
    return None  # Será tratado no agente

# Cliente OpenRouter
openrouter_client = None

# Modelos Pydantic para estruturação de dados
class QuestaoObjetiva(BaseModel):
    """Modelo para questão objetiva"""
    enunciado: str = Field(description="Enunciado da questão")
    alternativas: List[str] = Field(description="Lista de alternativas (A, B, C, D, E)")
    resposta_correta: str = Field(description="Letra da resposta correta")
    justificativa: str = Field(description="Justificativa da resposta correta")
    nivel_dificuldade: str = Field(description="Nível: básico, intermediário, avançado")
    topicos: List[str] = Field(description="Tópicos abordados na questão")

class QuestaoDiscursiva(BaseModel):
    """Modelo para questão discursiva"""
    enunciado: str = Field(description="Enunciado da questão")
    espelho_resposta: str = Field(description="Espelho de resposta detalhado")
    criterios_avaliacao: List[str] = Field(description="Critérios de avaliação")
    pontuacao_maxima: int = Field(description="Pontuação máxima da questão")
    nivel_dificuldade: str = Field(description="Nível: básico, intermediário, avançado")
    topicos: List[str] = Field(description="Tópicos abordados na questão")

class CorrecaoIndividualizada(BaseModel):
    """Modelo para correção individualizada"""
    resposta_candidato: str = Field(description="Resposta do candidato")
    pontuacao_obtida: float = Field(description="Pontuação obtida")
    pontuacao_maxima: float = Field(description="Pontuação máxima")
    feedback_detalhado: str = Field(description="Feedback detalhado da correção")
    pontos_fortes: List[str] = Field(description="Pontos fortes identificados")
    pontos_melhoria: List[str] = Field(description="Pontos para melhoria")
    sugestoes_estudo: List[str] = Field(description="Sugestões de estudo")

# Estado do agente LangGraph
class AgentState(TypedDict):
    messages: List[Union[HumanMessage, AIMessage, SystemMessage]]
    examinador_id: str
    tipo_operacao: str  # "gerar_questao", "corrigir_resposta", "consultar"
    contexto_adicional: Dict[str, Any]
    resultado: Optional[Dict[str, Any]]

# Ferramentas para os agentes
@tool
def buscar_documentos_relevantes(query: str, examinador_id: str, limite: int = 5) -> List[Dict[str, Any]]:
    """Busca documentos relevantes na base de conhecimento do examinador"""
    try:
        if not vector_manager:
            return []
        
        # Buscar no banco específico do examinador
        resultados = vector_manager.buscar_documentos(
            examinador_id, query, limite
        )
        
        return [
            {
                "titulo": doc.get("titulo", ""),
                "conteudo": doc.get("conteudo", "")[:500] + "...",
                "score": doc.get("score", 0),
                "metadata": doc.get("metadata", {})
            }
            for doc in resultados
        ]
    except Exception as e:
        logger.error(f"Erro ao buscar documentos: {e}")
        return []

@tool
def obter_perfil_examinador(examinador_id: str) -> Dict[str, Any]:
    """Obtém o perfil completo do examinador"""
    try:
        if not config_manager:
            return {}
        
        examinador = config_manager.obter_examinador(examinador_id)
        if not examinador:
            return {}
        
        return {
            "nome": examinador.nome,
            "area_especialidade": examinador.area_especialidade,
            "prompt_sistema": examinador.prompt_sistema,
            "estilo_cobranca": examinador.estilo_cobranca,
            "criterios_avaliacao": examinador.criterios_avaliacao,
            "nivel_rigor": examinador.nivel_rigor,
            "bibliografia": examinador.bibliografia
        }
    except Exception as e:
        logger.error(f"Erro ao obter perfil: {e}")
        return {}

# Ferramentas web avançadas
@tool
def pesquisar_tavily_academico(query: str, search_depth: str = "advanced") -> List[Dict[str, Any]]:
    """Pesquisa acadêmica avançada usando Tavily"""
    try:
        if not WEB_TOOLS_AVAILABLE or not tavily_client:
            return [{
                "fonte": "tavily_simulado",
                "titulo": f"Pesquisa acadêmica: {query}",
                "conteudo": f"Resultado acadêmico simulado para {query}",
                "url": "https://example.com/simulado",
                "score": 0.8,
                "tipo": "pesquisa_academica"
            }]
        
        response = tavily_client.search(
            query=f"academic research {query}",
            search_depth=search_depth,
            max_results=5,
            include_domains=["scholar.google.com", "jstor.org", "sciencedirect.com"]
        )
        
        resultados = []
        for item in response.get('results', []):
            resultados.append({
                "fonte": "tavily_academico",
                "titulo": item.get('title', ''),
                "conteudo": item.get('content', '')[:400] + "...",
                "url": item.get('url', ''),
                "score": item.get('score', 0),
                "tipo": "pesquisa_academica"
            })
        
        logger.info(f"✅ Tavily acadêmico: {len(resultados)} resultados para '{query}'")
        return resultados
        
    except Exception as e:
        logger.error(f"❌ Erro no Tavily acadêmico: {e}")
        return []

@tool
def pesquisar_serper_google(query: str) -> List[Dict[str, Any]]:
    """Busca geral no Google via Serper API"""
    try:
        if not WEB_TOOLS_AVAILABLE or not serper_api_key:
            return [{
                "fonte": "serper_simulado",
                "titulo": f"Busca Google: {query}",
                "conteudo": f"Resultado Google simulado para {query}",
                "url": "https://google.com/simulado",
                "score": 0.9,
                "tipo": "busca_geral"
            }]
        
        search = GoogleSearch({
            "q": query,
            "api_key": serper_api_key,
            "num": 5
        })
        
        results = search.get_dict()
        resultados = []
        
        for item in results.get('organic_results', []):
            resultados.append({
                "fonte": "serper_google",
                "titulo": item.get('title', ''),
                "conteudo": item.get('snippet', '')[:400] + "...",
                "url": item.get('link', ''),
                "score": 0.8,
                "tipo": "busca_geral"
            })
        
        logger.info(f"✅ Serper Google: {len(resultados)} resultados para '{query}'")
        return resultados
        
    except Exception as e:
        logger.error(f"❌ Erro no Serper Google: {e}")
        return []

@tool
def consultar_wikipedia(query: str, lang: str = "pt") -> List[Dict[str, Any]]:
    """Consulta enciclopédica na Wikipedia"""
    try:
        if not WEB_TOOLS_AVAILABLE:
            return [{
                "fonte": "wikipedia_simulado",
                "titulo": f"Wikipedia: {query}",
                "conteudo": f"Conteúdo enciclopédico simulado sobre {query}",
                "url": "https://pt.wikipedia.org/simulado",
                "score": 0.9,
                "tipo": "enciclopedia"
            }]
        
        wikipedia.set_lang(lang)
        search_results = wikipedia.search(query, results=3)
        resultados = []
        
        for title in search_results:
            try:
                page = wikipedia.page(title)
                summary = wikipedia.summary(title, sentences=3)
                
                resultados.append({
                    "fonte": "wikipedia",
                    "titulo": page.title,
                    "conteudo": summary[:400] + "...",
                    "url": page.url,
                    "score": 0.9,
                    "tipo": "enciclopedia"
                })
            except wikipedia.exceptions.DisambiguationError as e:
                try:
                    page = wikipedia.page(e.options[0])
                    summary = wikipedia.summary(e.options[0], sentences=2)
                    
                    resultados.append({
                        "fonte": "wikipedia",
                        "titulo": page.title,
                        "conteudo": summary[:400] + "...",
                        "url": page.url,
                        "score": 0.8,
                        "tipo": "enciclopedia"
                    })
                except:
                    continue
            except:
                continue
        
        logger.info(f"✅ Wikipedia: {len(resultados)} resultados para '{query}'")
        return resultados
        
    except Exception as e:
        logger.error(f"❌ Erro na Wikipedia: {e}")
        return []

@tool
def pesquisar_arxiv(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """Busca artigos acadêmicos no ArXiv"""
    try:
        if not WEB_TOOLS_AVAILABLE:
            return [{
                "fonte": "arxiv_simulado",
                "titulo": f"ArXiv: {query}",
                "conteudo": f"Artigo acadêmico simulado sobre {query}",
                "url": "https://arxiv.org/simulado",
                "score": 0.8,
                "tipo": "artigo_academico"
            }]
        
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance
        )
        
        resultados = []
        for paper in search.results():
            resultados.append({
                "fonte": "arxiv",
                "titulo": paper.title,
                "conteudo": paper.summary[:400] + "...",
                "url": paper.entry_id,
                "autores": [author.name for author in paper.authors],
                "score": 0.8,
                "tipo": "artigo_academico",
                "data_publicacao": paper.published.strftime("%Y-%m-%d") if paper.published else None
            })
        
        logger.info(f"✅ ArXiv: {len(resultados)} resultados para '{query}'")
        return resultados
        
    except Exception as e:
        logger.error(f"❌ Erro no ArXiv: {e}")
        return []

@tool
def pesquisar_web_completa(query: str, examinador_id: str) -> Dict[str, Any]:
    """Pesquisa completa combinando todas as fontes web + local"""
    try:
        logger.info(f"🔍 Iniciando pesquisa completa para: {query}")
        
        # Pesquisa local (base RAG)
        resultados_locais = buscar_documentos_relevantes.invoke({
            "query": query,
            "examinador_id": examinador_id,
            "limite": 3
        })
        
        # Pesquisas web paralelas
        resultados_tavily = pesquisar_tavily_academico.invoke({
            "query": query,
            "search_depth": "advanced"
        })
        
        resultados_serper = pesquisar_serper_google.invoke({
            "query": query
        })
        
        resultados_wikipedia = consultar_wikipedia.invoke({
            "query": query,
            "lang": "pt"
        })
        
        resultados_arxiv = pesquisar_arxiv.invoke({
            "query": query,
            "max_results": 2
        })
        
        # Compilar todos os resultados
        pesquisa_completa = {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "fontes": {
                "base_local": resultados_locais,
                "tavily_academico": resultados_tavily,
                "serper_google": resultados_serper,
                "wikipedia": resultados_wikipedia,
                "arxiv": resultados_arxiv
            },
            "total_resultados": (
                len(resultados_locais) + len(resultados_tavily) + 
                len(resultados_serper) + len(resultados_wikipedia) + 
                len(resultados_arxiv)
            ),
            "resumo_fontes": {
                "local": len(resultados_locais),
                "academico": len(resultados_tavily) + len(resultados_arxiv),
                "geral": len(resultados_serper),
                "enciclopedico": len(resultados_wikipedia)
            }
        }
        
        logger.info(f"✅ Pesquisa completa finalizada: {pesquisa_completa['total_resultados']} resultados")
        return pesquisa_completa
        
    except Exception as e:
        logger.error(f"❌ Erro na pesquisa completa: {e}")
        return {"erro": str(e), "query": query}

# Função de fallback OpenRouter com web search
async def usar_openrouter_com_web(prompt: str, agente_tipo: str, query: str = "") -> str:
    """Usa OpenRouter com web search integrado como fallback"""
    try:
        if not OPENROUTER_AVAILABLE or not openrouter_client:
            return "Fallback não disponível - usando resposta simulada"
        
        modelo = OPENROUTER_MODELS.get(agente_tipo, "openai/gpt-4o")
        
        # Prompt com web search integrado
        prompt_com_web = f"""
        {prompt}
        
        IMPORTANTE: Use web search para buscar informações atualizadas sobre: {query}
        
        Instruções para web search:
        1. Busque informações recentes e relevantes
        2. Verifique múltiplas fontes confiáveis
        3. Inclua dados atualizados na sua resposta
        4. Cite as fontes quando apropriado
        
        Responda com base nas informações mais atuais disponíveis.
        """
        
        response = await openrouter_client.chat.completions.acreate(
            model=modelo,
            messages=[
                {"role": "system", "content": "Você é um assistente especializado com acesso a web search. Use sempre informações atualizadas."},
                {"role": "user", "content": prompt_com_web}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        resultado = response.choices[0].message.content
        logger.info(f"✅ OpenRouter {modelo} com web search usado para {agente_tipo}")
        return resultado
        
    except Exception as e:
        logger.error(f"❌ Erro no OpenRouter: {e}")
        return f"Erro no fallback OpenRouter: {str(e)}"

# Agentes especializados
class GeradorQuestoes:
    """Agente especializado em gerar questões objetivas e discursivas"""
    
    def __init__(self, llm=None):
        # Usar LLM com fallback inteligente
        self.llm = llm or criar_llm_com_fallback("gerador")
        self.tools = [buscar_documentos_relevantes, obter_perfil_examinador, 
                     pesquisar_tavily_academico, pesquisar_serper_google, consultar_wikipedia, 
                     pesquisar_arxiv, pesquisar_web_completa]
    
    async def gerar_questao_objetiva(self, state: AgentState) -> AgentState:
        """Gera uma questão objetiva baseada no perfil do examinador"""
        examinador_id = state["examinador_id"]
        contexto = state["contexto_adicional"]
        
        # Buscar perfil e documentos relevantes
        perfil = obter_perfil_examinador.invoke({"examinador_id": examinador_id})
        
        tema = contexto.get("tema", "")
        
        # Pesquisa completa: local + web
        if tema:
            # Buscar documentos locais
            documentos = buscar_documentos_relevantes.invoke({
                "query": tema,
                "examinador_id": examinador_id,
                "limite": 3
            })
            
            # Pesquisa web completa para enriquecer a questão
            pesquisa_web = pesquisar_web_completa.invoke({
                "query": tema,
                "examinador_id": examinador_id
            })
        else:
            documentos = []
            pesquisa_web = {"total_resultados": 0, "fontes": {}}
        
        # Usar o prompt personalizado do examinador
        prompt_personalizado = perfil.get('prompt_sistema', '')
        
        # Prompt para geração de questão objetiva usando prompt personalizado
        prompt = f"""
        {prompt_personalizado}
        
        CONTEXTO ADICIONAL:
        - Área de especialidade: {perfil.get('area_especialidade', '')}
        - Estilo de cobrança: {perfil.get('estilo_cobranca', '')}
        - Nível de rigor: {perfil.get('nivel_rigor', '')}
        
        Documentos de referência (Base Local):
        {json.dumps(documentos, indent=2, ensure_ascii=False)}
        
        Pesquisa Web Completa:
        {json.dumps(pesquisa_web, indent=2, ensure_ascii=False)}
        
        Gere uma questão objetiva sobre o tema: {tema}
        
        IMPORTANTE: Use as informações da pesquisa web para:
        1. Incluir dados atualizados e relevantes
        2. Referenciar fontes acadêmicas quando apropriado  
        3. Incorporar desenvolvimentos recentes no tema
        4. Garantir precisão técnica com base nas fontes web
        
        A questão deve:
        1. Ter 5 alternativas (A, B, C, D, E)
        2. Ser clara e objetiva
        3. Seguir o estilo de cobrança do examinador
        4. Ter nível de dificuldade apropriado
        5. Incluir justificativa da resposta correta
        
        Retorne no formato JSON seguindo a estrutura:
        {{
            "enunciado": "...",
            "alternativas": ["A) ...", "B) ...", "C) ...", "D) ...", "E) ..."],
            "resposta_correta": "A",
            "justificativa": "...",
            "nivel_dificuldade": "intermediário",
            "topicos": ["tópico1", "tópico2"]
        }}
        """
        
        try:
            # Tentar LangChain primeiro
            response = await self.llm.ainvoke([SystemMessage(content=prompt)])
            content = response.content
        except Exception as e:
            logger.warning(f"⚠️ LangChain falhou, usando OpenRouter com web search: {e}")
            # Fallback para OpenRouter com web search
            content = await usar_openrouter_com_web(prompt, "gerador", tema)
        
        try:
            resultado = json.loads(content)
            resultado["modelo_usado"] = "LangChain" if "response" in locals() else "OpenRouter"
            resultado["web_search_ativo"] = True
            state["resultado"] = resultado
        except json.JSONDecodeError:
            state["resultado"] = {
                "erro": "Erro ao gerar questão objetiva",
                "content_bruto": content[:200] + "..." if len(content) > 200 else content
            }
        
        return state
    
    async def gerar_questao_discursiva(self, state: AgentState) -> AgentState:
        """Gera uma questão discursiva com espelho de resposta"""
        examinador_id = state["examinador_id"]
        contexto = state["contexto_adicional"]
        
        # Buscar perfil e documentos relevantes
        perfil = obter_perfil_examinador.invoke({"examinador_id": examinador_id})
        
        tema = contexto.get("tema", "")
        if tema:
            documentos = buscar_documentos_relevantes.invoke({
                "query": tema,
                "examinador_id": examinador_id,
                "limite": 5
            })
        else:
            documentos = []
        
        # Usar o prompt personalizado do examinador
        prompt_personalizado = perfil.get('prompt_sistema', '')
        
        # Prompt para geração de questão discursiva usando prompt personalizado
        prompt = f"""
        {prompt_personalizado}
        
        CONTEXTO ADICIONAL:
        - Área de especialidade: {perfil.get('area_especialidade', '')}
        - Estilo de cobrança: {perfil.get('estilo_cobranca', '')}
        - Critérios de avaliação: {perfil.get('criterios_avaliacao', [])}
        - Nível de rigor: {perfil.get('nivel_rigor', '')}
        
        Documentos de referência:
        {json.dumps(documentos, indent=2, ensure_ascii=False)}
        
        Gere uma questão discursiva sobre o tema: {tema}
        
        A questão deve:
        1. Ser clara e bem estruturada
        2. Permitir demonstração de conhecimento aprofundado
        3. Seguir o estilo de cobrança do examinador
        4. Incluir espelho de resposta detalhado
        5. Definir critérios de avaliação específicos
        
        Retorne no formato JSON seguindo a estrutura:
        {{
            "enunciado": "...",
            "espelho_resposta": "...",
            "criterios_avaliacao": ["critério1", "critério2", "critério3"],
            "pontuacao_maxima": 10,
            "nivel_dificuldade": "avançado",
            "topicos": ["tópico1", "tópico2"]
        }}
        """
        
        response = await self.llm.ainvoke([SystemMessage(content=prompt)])
        
        try:
            resultado = json.loads(response.content)
            state["resultado"] = resultado
        except json.JSONDecodeError:
            state["resultado"] = {"erro": "Erro ao gerar questão discursiva"}
        
        return state

class CorretorResposta:
    """Agente especializado em correção individualizada de respostas"""
    
    def __init__(self, llm=None):
        # Usar LLM com fallback inteligente
        self.llm = llm or criar_llm_com_fallback("corretor")
        self.tools = [buscar_documentos_relevantes, obter_perfil_examinador,
                     pesquisar_tavily_academico, pesquisar_serper_google, 
                     consultar_wikipedia, pesquisar_arxiv, pesquisar_web_completa]
    
    async def corrigir_resposta(self, state: AgentState) -> AgentState:
        """Corrige uma resposta de forma individualizada"""
        examinador_id = state["examinador_id"]
        contexto = state["contexto_adicional"]
        
        # Buscar perfil
        perfil = obter_perfil_examinador.invoke({"examinador_id": examinador_id})
        
        questao = contexto.get("questao", "")
        resposta_candidato = contexto.get("resposta_candidato", "")
        espelho_resposta = contexto.get("espelho_resposta", "")
        
        # Buscar documentos relevantes para a correção
        documentos = buscar_documentos_relevantes.invoke({
            "query": f"{questao} {resposta_candidato}",
            "examinador_id": examinador_id,
            "limite": 3
        })
        
        # Pesquisa web para validação da correção
        validacao_web = pesquisar_web_completa.invoke({
            "query": f"{questao} validação resposta",
            "examinador_id": examinador_id
        })
        
        # Usar o prompt personalizado do examinador
        prompt_personalizado = perfil.get('prompt_sistema', '')
        
        # Prompt para correção individualizada usando prompt personalizado
        prompt = f"""
        {prompt_personalizado}
        
        CONTEXTO ADICIONAL:
        - Área de especialidade: {perfil.get('area_especialidade', '')}
        - Critérios de avaliação: {perfil.get('criterios_avaliacao', [])}
        - Nível de rigor: {perfil.get('nivel_rigor', '')}
        
        Questão:
        {questao}
        
        Espelho de Resposta:
        {espelho_resposta}
        
        Resposta do Candidato:
        {resposta_candidato}
        
        Documentos de referência:
        {json.dumps(documentos, indent=2, ensure_ascii=False)}
        
        Faça uma correção individualizada considerando:
        1. Comparação com o espelho de resposta
        2. Critérios de avaliação do examinador
        3. Pontos fortes e fracos da resposta
        4. Feedback construtivo e específico
        5. Sugestões de melhoria e estudo
        
        Retorne no formato JSON seguindo a estrutura:
        {{
            "resposta_candidato": "{resposta_candidato}",
            "pontuacao_obtida": 7.5,
            "pontuacao_maxima": 10.0,
            "feedback_detalhado": "...",
            "pontos_fortes": ["ponto1", "ponto2"],
            "pontos_melhoria": ["melhoria1", "melhoria2"],
            "sugestoes_estudo": ["sugestão1", "sugestão2"]
        }}
        """
        
        response = await self.llm.ainvoke([SystemMessage(content=prompt)])
        
        try:
            resultado = json.loads(response.content)
            state["resultado"] = resultado
        except json.JSONDecodeError:
            state["resultado"] = {"erro": "Erro ao corrigir resposta"}
        
        return state

# Grafo principal dos agentes
def criar_grafo_agentes():
    """Cria o grafo de agentes LangGraph"""
    
    # Inicializar LLM
    llm = ChatOpenAI(
        model="gpt-4",
        temperature=0.7,
        max_tokens=2000
    )
    
    # Criar agentes
    gerador = GeradorQuestoes(llm)
    corretor = CorretorResposta(llm)
    
    # Definir grafo
    workflow = StateGraph(AgentState)
    
    # Adicionar nós
    workflow.add_node("gerar_questao_objetiva", gerador.gerar_questao_objetiva)
    workflow.add_node("gerar_questao_discursiva", gerador.gerar_questao_discursiva)
    workflow.add_node("corrigir_resposta", corretor.corrigir_resposta)
    
    # Definir roteamento condicional
    def rotear_operacao(state: AgentState):
        tipo_operacao = state["tipo_operacao"]
        if tipo_operacao == "questao_objetiva":
            return "gerar_questao_objetiva"
        elif tipo_operacao == "questao_discursiva":
            return "gerar_questao_discursiva"
        elif tipo_operacao == "corrigir_resposta":
            return "corrigir_resposta"
        else:
            return END
    
    # Configurar entrada e saída
    workflow.set_entry_point("rotear_operacao")
    workflow.add_conditional_edges(
        "rotear_operacao",
        rotear_operacao,
        {
            "gerar_questao_objetiva": "gerar_questao_objetiva",
            "gerar_questao_discursiva": "gerar_questao_discursiva", 
            "corrigir_resposta": "corrigir_resposta"
        }
    )
    
    # Todas as operações terminam
    workflow.add_edge("gerar_questao_objetiva", END)
    workflow.add_edge("gerar_questao_discursiva", END)
    workflow.add_edge("corrigir_resposta", END)
    
    return workflow.compile()

# Instância global do grafo
agent_graph = None

# Sistema de chat para importação pelo frontend
sistema_chat = None

# Rotas da aplicação
@app.route('/')
def index():
    """Página principal do chat"""
    return render_template('chat_index.html')

@app.route('/api/examinadores')
def listar_examinadores():
    """API para listar examinadores disponíveis"""
    try:
        if not config_manager:
            return jsonify({"erro": "Sistema não inicializado"})
        
        examinadores = config_manager.listar_examinadores()
        return jsonify({"examinadores": examinadores})
    except Exception as e:
        logger.error(f"Erro ao listar examinadores: {e}")
        return jsonify({"erro": str(e)})

# Eventos WebSocket
@socketio.on('connect')
def handle_connect():
    """Usuário conectado ao chat"""
    session['user_id'] = str(uuid.uuid4())
    emit('connected', {'user_id': session['user_id']})
    logger.info(f"Usuário conectado: {session['user_id']}")

@socketio.on('disconnect')
def handle_disconnect():
    """Usuário desconectado do chat"""
    logger.info(f"Usuário desconectado: {session.get('user_id', 'unknown')}")

@socketio.on('message')
async def handle_message(data):
    """Processa mensagem do usuário"""
    try:
        user_id = session.get('user_id')
        message = data.get('message', '')
        examinador_id = data.get('examinador_id', '')
        tipo_operacao = data.get('tipo_operacao', 'consultar')
        contexto = data.get('contexto', {})
        
        logger.info(f"Mensagem recebida de {user_id}: {message}")
        
        # Emitir confirmação de recebimento
        emit('message_received', {
            'user_id': user_id,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
        
        # Processar com agentes LangGraph
        if agent_graph and examinador_id:
            state = AgentState(
                messages=[HumanMessage(content=message)],
                examinador_id=examinador_id,
                tipo_operacao=tipo_operacao,
                contexto_adicional=contexto,
                resultado=None
            )
            
            # Executar grafo de agentes
            result = await agent_graph.ainvoke(state)
            
            # Emitir resposta
            emit('agent_response', {
                'user_id': user_id,
                'examinador_id': examinador_id,
                'tipo_operacao': tipo_operacao,
                'resultado': result.get('resultado', {}),
                'timestamp': datetime.now().isoformat()
            })
        else:
            emit('error', {
                'message': 'Sistema não inicializado ou examinador não especificado'
            })
            
    except Exception as e:
        logger.error(f"Erro ao processar mensagem: {e}")
        emit('error', {'message': str(e)})

async def inicializar_sistema():
    """Inicializa o sistema de chat com agentes e ferramentas web"""
    global config_manager, vector_manager, agent_graph, tavily_client, serper_api_key, sistema_chat
    
    try:
        # Inicializar gerenciadores
        config_manager = ConfigManager()
        await config_manager.inicializar()
        
        vector_manager = MultiVectorManager()
        await vector_manager.inicializar()
        
        # Inicializar clientes web
        if WEB_TOOLS_AVAILABLE:
            # Tavily Client
            tavily_api_key = os.getenv('TAVILY_API_KEY')
            if tavily_api_key:
                tavily_client = TavilyClient(api_key=tavily_api_key)
                logger.info("✅ Tavily client inicializado")
            else:
                logger.warning("⚠️ TAVILY_API_KEY não encontrada - usando modo simulado")
            
        
        # Criar grafo de agentes
        agent_graph = criar_grafo_agentes()
        
        if not agent_graph:
            logger.error("❌ Falha ao criar grafo de agentes")
            return False
        
        logger.info("✅ Grafo de agentes criado com sucesso")
        
        # Definir sistema_chat como ativo
        sistema_chat = {
            'agent_graph': agent_graph,
            'status': 'active',
            'web_tools': WEB_TOOLS_AVAILABLE
        }
        
        # Testar ferramentas web se disponíveis
        if WEB_TOOLS_AVAILABLE:
            logger.info("🌐 Testando ferramentas web...")
            
            # Teste básico das ferramentas
            try:
                # Teste Wikipedia
                resultado_wiki = await consultar_wikipedia("teste", "pt")
                logger.info("✅ Wikipedia funcionando")
                
                # Teste ArXiv
                resultado_arxiv = await pesquisar_arxiv("machine learning", 1)
                logger.info("✅ ArXiv funcionando")
                
            except Exception as e:
                logger.warning(f"⚠️ Algumas ferramentas web podem não estar funcionando: {e}")
        
        logger.info("✅ Sistema de chat com ferramentas web inicializado com sucesso")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar sistema: {e}")
        sistema_chat = None
        return False

if __name__ == '__main__':
    # Inicializar sistema
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    success = loop.run_until_complete(inicializar_sistema())
    
    if success:
        logger.info("Iniciando servidor de chat...")
        socketio.run(app, host='0.0.0.0', port=5001, debug=True)
    else:
        logger.error("Falha ao inicializar sistema")
        sys.exit(1)
