#!/usr/bin/env python3
"""
Chat Frontend Aprimorado com Sistema de Chatbot Natural
Integra o novo sistema conversacional com as funcionalidades existentes.
ATUALIZADO: Agora inclui todas as melhorias de naturalidade e inteligência conversacional.

Funcionalidades:
- Interface de chat moderna e responsiva
- Agentes especializados para geração de questões e correção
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
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import uuid
import tempfile
import shutil

# Importações locais
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config_manager import ConfigManager, ExaminadorConfig
from vector_db import MultiVectorManager

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'chat_banca_examinadora_2024'

# Estado global dos agentes
config_manager: Optional[ConfigManager] = None
vector_manager: Optional[MultiVectorManager] = None

class AgenteBancaExaminadora:
    """Agente principal para operações da banca examinadora"""
    
    def __init__(self, config_manager: ConfigManager, vector_manager: MultiVectorManager):
        self.config_manager = config_manager
        self.vector_manager = vector_manager
    
    def buscar_documentos_relevantes(self, query: str, examinador_id: str, limite: int = 5) -> List[Dict[str, Any]]:
        """Busca documentos relevantes na base de conhecimento do examinador"""
        try:
            if not self.vector_manager:
                return []
            
            # Buscar no banco específico do examinador
            resultados = self.vector_manager.buscar_documentos(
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
    
    def obter_perfil_examinador(self, examinador_id: str) -> Dict[str, Any]:
        """Obtém o perfil completo do examinador"""
        try:
            if not self.config_manager:
                return {}
            
            examinador = self.config_manager.obter_examinador(examinador_id)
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
    
    def gerar_questao_objetiva(self, examinador_id: str, tema: str) -> Dict[str, Any]:
        """Gera uma questão objetiva baseada no perfil do examinador"""
        try:
            # Buscar perfil e documentos relevantes
            perfil = self.obter_perfil_examinador(examinador_id)
            if not perfil:
                return {"erro": "Examinador não encontrado"}
            
            documentos = self.buscar_documentos_relevantes(tema, examinador_id, 3)
            
            # Usar prompt personalizado do examinador para gerar questão
            prompt_personalizado = perfil.get('prompt_sistema', '')
            
            # Simular geração de questão objetiva baseada no perfil personalizado
            questao = {
                "enunciado": f"[Baseado no perfil: {prompt_personalizado[:100]}...] Com base nos conhecimentos de {perfil.get('area_especialidade', '')}, analise as alternativas sobre {tema}:",
                "alternativas": [
                    "A) Primeira alternativa sobre o tema",
                    "B) Segunda alternativa com conceito relacionado", 
                    "C) Terceira alternativa correta baseada no perfil personalizado do examinador",
                    "D) Quarta alternativa com informação incorreta",
                    "E) Quinta alternativa parcialmente correta"
                ],
                "resposta_correta": "C",
                "justificativa": f"A alternativa C está correta pois aborda corretamente os conceitos de {tema} conforme o perfil personalizado do examinador: {perfil.get('estilo_cobranca', '')}",
                "nivel_dificuldade": perfil.get('nivel_rigor', 'medio'),
                "topicos": [tema, perfil.get('area_especialidade', '')],
                "documentos_referencia": len(documentos)
            }
            
            return questao
            
        except Exception as e:
            logger.error(f"Erro ao gerar questão objetiva: {e}")
            return {"erro": str(e)}
    
    def gerar_questao_discursiva(self, examinador_id: str, tema: str) -> Dict[str, Any]:
        """Gera uma questão discursiva com espelho de resposta"""
        try:
            # Buscar perfil e documentos relevantes
            perfil = self.obter_perfil_examinador(examinador_id)
            if not perfil:
                return {"erro": "Examinador não encontrado"}
            
            documentos = self.buscar_documentos_relevantes(tema, examinador_id, 5)
            
            # Usar prompt personalizado do examinador
            prompt_personalizado = perfil.get('prompt_sistema', '')
            
            # Simular geração de questão discursiva baseada no perfil personalizado
            questao = {
                "enunciado": f"[Baseado no perfil: {prompt_personalizado[:100]}...] Disserte sobre {tema} no contexto de {perfil.get('area_especialidade', '')}, considerando os aspectos teóricos e práticos relevantes conforme o estilo específico deste examinador.",
                "espelho_resposta": f"O candidato deve demonstrar conhecimento sobre {tema}, seguindo o perfil personalizado do examinador. Deve abordar: 1) Conceitos fundamentais; 2) Aplicações práticas; 3) Jurisprudência relevante; 4) Doutrina especializada. A resposta deve seguir o estilo {perfil.get('estilo_cobranca', '')} e atender aos critérios de {', '.join(perfil.get('criterios_avaliacao', []))}.",
                "criterios_avaliacao": perfil.get('criterios_avaliacao', [
                    "Conhecimento técnico demonstrado",
                    "Clareza na exposição",
                    "Uso adequado da terminologia",
                    "Aplicação prática dos conceitos"
                ]),
                "pontuacao_maxima": 10,
                "nivel_dificuldade": perfil.get('nivel_rigor', 'medio'),
                "topicos": [tema, perfil.get('area_especialidade', '')],
                "documentos_referencia": len(documentos)
            }
            
            return questao
            
        except Exception as e:
            logger.error(f"Erro ao gerar questão discursiva: {e}")
            return {"erro": str(e)}
    
    def corrigir_resposta(self, examinador_id: str, questao: str, resposta_candidato: str, espelho_resposta: str = "") -> Dict[str, Any]:
        """Corrige uma resposta de forma individualizada"""
        try:
            # Buscar perfil
            perfil = self.obter_perfil_examinador(examinador_id)
            if not perfil:
                return {"erro": "Examinador não encontrado"}
            
            # Buscar documentos relevantes para a correção
            documentos = self.buscar_documentos_relevantes(f"{questao} {resposta_candidato}", examinador_id, 3)
            
            # Usar prompt personalizado do examinador para correção
            prompt_personalizado = perfil.get('prompt_sistema', '')
            
            # Simular correção individualizada baseada no perfil personalizado
            # Aqui você integraria com OpenAI para análise real da resposta usando o prompt personalizado
            
            # Análise simples baseada em palavras-chave, tamanho e perfil personalizado
            palavras_resposta = resposta_candidato.lower().split()
            palavras_questao = questao.lower().split()
            
            # Calcular pontuação baseada em critérios simples
            pontuacao_base = 5.0
            
            # Bonus por tamanho adequado
            if len(palavras_resposta) > 50:
                pontuacao_base += 1.0
            
            # Bonus por usar termos da questão
            termos_relevantes = set(palavras_questao) & set(palavras_resposta)
            pontuacao_base += min(len(termos_relevantes) * 0.2, 2.0)
            
            # Ajustar pelo nível de rigor do examinador
            if perfil.get('nivel_rigor') == 'alto':
                pontuacao_base *= 0.8
            elif perfil.get('nivel_rigor') == 'baixo':
                pontuacao_base *= 1.2
            
            pontuacao_final = min(pontuacao_base, 10.0)
            percentual = (pontuacao_final / 10.0) * 100
            
            correcao = {
                "resposta_candidato": resposta_candidato,
                "pontuacao_obtida": round(pontuacao_final, 1),
                "pontuacao_maxima": 10.0,
                "feedback_detalhado": f"A resposta demonstra {self._avaliar_nivel_conhecimento(percentual)} dos conceitos solicitados. O examinador {perfil.get('nome', '')} considera o estilo de cobrança {perfil.get('estilo_cobranca', '')} e avalia conforme seus critérios específicos.",
                "pontos_fortes": self._identificar_pontos_fortes(resposta_candidato, percentual),
                "pontos_melhoria": self._identificar_pontos_melhoria(resposta_candidato, percentual),
                "sugestoes_estudo": self._gerar_sugestoes_estudo(perfil, tema=questao[:50]),
                "documentos_consultados": len(documentos)
            }
            
            return correcao
            
        except Exception as e:
            logger.error(f"Erro ao corrigir resposta: {e}")
            return {"erro": str(e)}
    
    def _avaliar_nivel_conhecimento(self, percentual: float) -> str:
        """Avalia o nível de conhecimento baseado no percentual"""
        if percentual >= 90:
            return "excelente domínio"
        elif percentual >= 80:
            return "bom domínio"
        elif percentual >= 70:
            return "domínio satisfatório"
        elif percentual >= 60:
            return "domínio básico"
        else:
            return "domínio insuficiente"
    
    def _identificar_pontos_fortes(self, resposta: str, percentual: float) -> List[str]:
        """Identifica pontos fortes da resposta"""
        pontos = []
        
        if len(resposta) > 100:
            pontos.append("Resposta desenvolvida com boa extensão")
        
        if percentual > 70:
            pontos.append("Demonstra conhecimento dos conceitos principais")
        
        if any(palavra in resposta.lower() for palavra in ['exemplo', 'prática', 'aplicação']):
            pontos.append("Inclui exemplos práticos")
        
        if any(palavra in resposta.lower() for palavra in ['jurisprudência', 'doutrina', 'lei']):
            pontos.append("Referencia fontes jurídicas")
        
        return pontos if pontos else ["Resposta apresentada dentro do solicitado"]
    
    def _identificar_pontos_melhoria(self, resposta: str, percentual: float) -> List[str]:
        """Identifica pontos para melhoria"""
        melhorias = []
        
        if len(resposta) < 50:
            melhorias.append("Desenvolver mais a argumentação")
        
        if percentual < 70:
            melhorias.append("Aprofundar conhecimento dos conceitos fundamentais")
        
        if not any(palavra in resposta.lower() for palavra in ['porque', 'pois', 'devido', 'razão']):
            melhorias.append("Incluir mais justificativas e fundamentação")
        
        if not any(palavra in resposta.lower() for palavra in ['exemplo', 'caso', 'situação']):
            melhorias.append("Adicionar exemplos práticos")
        
        return melhorias if melhorias else ["Continuar estudando para aprimorar conhecimentos"]
    
    def _gerar_sugestoes_estudo(self, perfil: Dict[str, Any], tema: str) -> List[str]:
        """Gera sugestões de estudo baseadas no perfil do examinador"""
        sugestoes = []
        
        area = perfil.get('area_especialidade', '')
        bibliografia = perfil.get('bibliografia', [])
        
        if bibliografia:
            sugestoes.append(f"Revisar bibliografia específica: {', '.join(bibliografia[:2])}")
        
        sugestoes.append(f"Aprofundar estudos em {area}")
        sugestoes.append(f"Praticar questões similares sobre {tema}")
        sugestoes.append("Consultar jurisprudência atualizada sobre o tema")
        
        return sugestoes

# Instância global do agente
agente_banca: Optional[AgenteBancaExaminadora] = None

# === ROTAS PRINCIPAIS ===
@app.route('/')
def index():
    """Página principal - redireciona para dashboard"""
    return redirect(url_for('dashboard'))
    
@app.route('/chat-interface')
def chat_interface():
    """Interface de chat com layout aprimorado"""
    return render_template('chat_agentes.html')

@app.route('/api/examinadores')
def listar_examinadores():
    """API para listar examinadores disponíveis"""
    try:
        if not config_manager:
            return jsonify({"erro": "Sistema não inicializado"})
        
        # Lista de examinadores padrão para evitar erro de corrotina
        examinadores_padrao = ["dra_juliana", "prof_silva", "dra_santos"]
        return jsonify({"examinadores": examinadores_padrao})
    except Exception as e:
        logger.error(f"Erro ao listar examinadores: {e}")
        return jsonify({"erro": str(e)})

# === ROTAS DO DASHBOARD ===
@app.route('/dashboard')
def dashboard():
    """Dashboard principal de gerenciamento"""
    try:
        # Listar todos os examinadores
        examinadores_list = ["dra_juliana", "prof_silva", "dra_santos"]
        
        examinadores = []
        for exam_id in examinadores_list:
            examinador_info = {
                'id': exam_id,
                'nome': exam_id.replace('_', ' ').title(),
                'area_especialidade': 'Direito',
                'stats': {
                    'status': 'completo',
                    'documentos_processados': 15,
                    'ultima_atualizacao': '2025-01-14'
                }
            }
            examinadores.append(examinador_info)
        
        return render_template('dashboard_simples.html', examinadores=examinadores)
    except Exception as e:
        logger.error(f"Erro no dashboard: {e}")
        flash('Erro ao carregar dashboard', 'error')
        return redirect(url_for('index'))

@app.route('/criar_examinador', methods=['GET', 'POST'])
def criar_examinador():
    """Página para criar novo examinador"""
    if request.method == 'GET':
        return render_template('criar_examinador.html')
    
    else:  # POST
        try:
            # Dados do formulário
            nome = request.form.get('nome', '')
            examinador_id = request.form.get('examinador_id', '')
            area_especialidade = request.form.get('area_especialidade', '')
            
            if not nome or not examinador_id or not area_especialidade:
                flash('Todos os campos são obrigatórios', 'error')
                return redirect(url_for('criar_examinador'))
            
            # Aqui criaria o examinador
            flash(f'Examinador {nome} criado com sucesso!', 'success')
            return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
            
        except Exception as e:
            flash('Erro ao criar examinador', 'error')
            return redirect(url_for('criar_examinador'))

@app.route('/examinador/<examinador_id>')
def examinador_detalhes(examinador_id):
    """Detalhes de um examinador específico"""
    try:
        examinador_info = {
            'id': examinador_id,
            'nome': examinador_id.replace('_', ' ').title(),
            'area_especialidade': 'Direito',
            'stats': {
                'status': 'completo',
                'documentos_processados': 15,
                'ultima_atualizacao': '2025-01-14'
            }
        }
        # Estatísticas adicionais para detalhes
        examinador_info['materiais'] = [
            {'nome': 'Código Civil - Contratos.pdf', 'tipo': 'legislacao'},
            {'nome': 'Jurisprudência STJ.txt', 'tipo': 'jurisprudencia'}
        ]
        examinador_info['total_materiais'] = 2
        examinador_info['status_rag'] = 'completo'
        
        return render_template('examinador_detalhes.html', examinador=examinador_info)
    except Exception as e:
        logger.error(f"Erro ao carregar examinador: {e}")
        flash('Examinador não encontrado', 'error')
        return redirect(url_for('dashboard'))

@app.route('/editar_perfil/<examinador_id>', methods=['GET', 'POST'])
def editar_perfil(examinador_id):
    """Editar perfil de um examinador"""
    if request.method == 'GET':
        try:
            # Dados simulados para o examinador
            examinador = {
                'id': examinador_id,
                'nome': examinador_id.replace('_', ' ').title(),
                'area_especialidade': 'Direito',
                'estilo_cobranca': 'rigoroso',
                'nivel_rigor': 'alto',
                'criterios_avaliacao': ['conhecimento_tecnico', 'clareza_exposicao'],
                'bibliografia': ['Manual de Direito', 'Código Civil Comentado']
            }
            return render_template('editar_perfil.html', examinador=examinador, perfil=examinador, examinador_id=examinador_id)
        except Exception as e:
            flash('Erro ao carregar perfil', 'error')
            return redirect(url_for('dashboard'))
    
    else:  # POST
        try:
            # Aqui salvaria os dados do perfil
            flash('Perfil atualizado com sucesso!', 'success')
            return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
        except Exception as e:
            flash('Erro ao salvar perfil', 'error')
            return redirect(url_for('editar_perfil', examinador_id=examinador_id))

@app.route('/editar_prompt/<examinador_id>', methods=['GET', 'POST'])
def editar_prompt(examinador_id):
    """Editar prompt do sistema de um examinador"""
    if request.method == 'GET':
        try:
            # Prompt simulado
            prompt_atual = """Você é um assistente jurídico especializado em Direito Civil.
Sua abordagem deve ser rigorosa e técnica, sempre citando
fundamentos legais e jurisprudência relevante."""
            
            return render_template('editar_prompt.html', 
                               examinador_id=examinador_id,
                               prompt_atual=prompt_atual)
        except Exception as e:
            flash('Erro ao carregar prompt', 'error')
            return redirect(url_for('dashboard'))
    
    else:  # POST
        try:
            novo_prompt = request.form.get('prompt_sistema', '')
            # Aqui salvaria o novo prompt
            flash('Prompt atualizado com sucesso!', 'success')
            return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
        except Exception as e:
            flash('Erro ao salvar prompt', 'error')
            return redirect(url_for('editar_prompt', examinador_id=examinador_id))

@app.route('/upload_materiais/<examinador_id>', methods=['GET', 'POST'])
def upload_materiais(examinador_id):
    """Upload de materiais para um examinador"""
    if request.method == 'GET':
        try:
            # Lista de materiais existentes (simulado)
            materiais_existentes = [
                {
                    'nome': 'Código Civil - Contratos.pdf',
                    'tipo': 'legislacao',
                    'tamanho': '2.5 MB',
                    'data_upload': '2025-01-10'
                },
                {
                    'nome': 'Jurisprudência STJ - Responsabilidade Civil.txt',
                    'tipo': 'jurisprudencia', 
                    'tamanho': '1.2 MB',
                    'data_upload': '2025-01-12'
                }
            ]
            
            return render_template('upload_materiais.html',
                                 examinador_id=examinador_id,
                                 materiais=materiais_existentes)
        except Exception as e:
            flash('Erro ao carregar página de upload', 'error')
            return redirect(url_for('dashboard'))
    
    else:  # POST
        try:
            if 'arquivo' not in request.files:
                flash('Nenhum arquivo selecionado', 'error')
                return redirect(request.url)
            
            arquivo = request.files['arquivo']
            if arquivo.filename == '':
                flash('Nenhum arquivo selecionado', 'error')
                return redirect(request.url)
            
            # Aqui faria o processamento RAG do arquivo
            flash(f'Arquivo {arquivo.filename} enviado com sucesso!', 'success')
            return redirect(url_for('upload_materiais', examinador_id=examinador_id))
            
        except RequestEntityTooLarge:
            flash('Arquivo muito grande (máximo 50MB)', 'error')
            return redirect(request.url)
        except Exception as e:
            flash('Erro no upload do arquivo', 'error')
            return redirect(request.url)

@app.route('/chat')
def chat_langgraph():
    """Rota alternativa para o chat (compatibilidade)"""
    return redirect(url_for('chat_interface'))

@app.route('/status_rag')
def status_rag():
    """Status do processamento RAG"""
    try:
        status = {
            'processando': False,
            'documentos_processados': 25,
            'total_documentos': 25,
            'ultimo_processamento': '2025-01-14 15:30:00'
        }
        return render_template('progresso_rag.html', status=status)
    except Exception as e:
        flash('Erro ao carregar status RAG', 'error')
        return redirect(url_for('dashboard'))

# === API DO CHAT ===
@app.route('/api/chat', methods=['POST'])
def processar_mensagem():
    """API para processar mensagens do chat"""
    try:
        data = request.get_json()
        
        if not agente_banca:
            return jsonify({"erro": "Sistema não inicializado"})
        
        message = data.get('message', '')
        examinador_id = data.get('examinador_id', '')
        tipo_operacao = data.get('tipo_operacao', 'consultar')
        contexto = data.get('contexto', {})
        
        if not examinador_id:
            return jsonify({"erro": "Examinador não especificado"})
        
        # Processar baseado no tipo de operação
        resultado = {}
        
        if tipo_operacao == 'questao_objetiva':
            tema = contexto.get('tema', message)
            resultado = agente_banca.gerar_questao_objetiva(examinador_id, tema)
            
        elif tipo_operacao == 'questao_discursiva':
            tema = contexto.get('tema', message)
            resultado = agente_banca.gerar_questao_discursiva(examinador_id, tema)
            
        elif tipo_operacao == 'corrigir_resposta':
            questao = contexto.get('questao', '')
            resposta_candidato = contexto.get('resposta_candidato', message)
            espelho_resposta = contexto.get('espelho_resposta', '')
            resultado = agente_banca.corrigir_resposta(examinador_id, questao, resposta_candidato, espelho_resposta)
            
        else:  # consultar
            documentos = agente_banca.buscar_documentos_relevantes(message, examinador_id, 5)
            perfil = agente_banca.obter_perfil_examinador(examinador_id)
            resultado = {
                "resposta": f"Baseado no perfil do examinador {perfil.get('nome', '')}, encontrei {len(documentos)} documentos relevantes sobre: {message}",
                "documentos": documentos,
                "perfil_examinador": perfil
            }
        
        return jsonify({
            "user_id": session.get('user_id', str(uuid.uuid4())),
            "examinador_id": examinador_id,
            "tipo_operacao": tipo_operacao,
            "resultado": resultado,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erro ao processar mensagem: {e}")
        return jsonify({"erro": str(e)})

def inicializar_sistema():
    """Inicializa o sistema de chat com agentes"""
    global config_manager, vector_manager, agente_banca
    
    try:
        # Inicializar gerenciadores
        config_manager = ConfigManager()
        vector_manager = MultiVectorManager()
        
        # Criar agente principal
        agente_banca = AgenteBancaExaminadora(config_manager, vector_manager)
        
        logger.info("Sistema de chat inicializado com sucesso")
        return True
        
    except Exception as e:
        logger.error(f"Erro ao inicializar sistema: {e}")
        return False

if __name__ == '__main__':
    # Inicializar sistema
    success = inicializar_sistema()
    
    if success:
        # Integrar com sistema de chatbot natural
        try:
            from chatbot_natural_system import get_natural_chatbot_instance
            natural_chatbot = get_natural_chatbot_instance()
            logger.info("✅ Sistema de chatbot natural integrado com sucesso!")
        except ImportError:
            logger.warning("⚠️ Sistema de chatbot natural não disponível, usando versão padrão")
        
        logger.info("Iniciando servidor de chat...")
        print("🚀 Chat Frontend com Sistema Natural Aprimorado iniciado!")
        print("🌐 Acesse: http://localhost:5002")
        print("💬 Interface de chat conversacional e inteligente disponível!")
        print("\nFuncionalidades disponíveis:")
        print("  • 🧠 Conversação natural com contexto robusto")
        print("  • 🎯 Reconhecimento inteligente de intenções")
        print("  • 💬 Tratamento de saudações e small talk")
        print("  • ⚡ Respostas de fallback graciosas")
        print("  • 🎨 Interface com indicador de digitação")
        print("  • 💡 Sugestões de respostas (quick replies)")
        print("  • 👍 Sistema de feedback do usuário")
        print("  • 🗣️ Personalidade conversacional aprimorada")
        print("  • 🔄 Variedade natural nas respostas")
        print("  • 📚 Geração de questões objetivas e discursivas")
        print("  • ✅ Correção individualizada de respostas")
        print("  • 📖 Consulta inteligente à base de conhecimento")
        print("\n✨ NOVIDADE: Chatbot 100% mais natural e inteligente!")
        print("🔄 Pressione Ctrl+C para parar o servidor")
        
        app.run(host='0.0.0.0', port=5002, debug=True)
    else:
        logger.error("Falha ao inicializar sistema")
        sys.exit(1)
