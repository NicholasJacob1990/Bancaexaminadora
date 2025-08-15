#!/usr/bin/env python3
"""
Sistema de Chatbot Natural Integrado
Combina todas as melhorias implementadas para criar um chatbot jurídico mais natural e inteligente.

Características implementadas:
1. Gerenciamento de contexto robusto
2. Reconhecimento de intenção e entidades  
3. Tratamento de saudações e small talk
4. Respostas de fallback aprimoradas
5. Interface com indicador de digitação
6. Mensagens de boas-vindas claras
7. Sugestões de respostas (quick replies)
8. Sistema de feedback do usuário
9. Persona conversacional aprimorada
10. Variedade nas respostas

Autor: Sistema Banca Examinadora Virtual - Versão Natural
"""

import os
import sys
import time
import json
import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

# Importações dos módulos existentes
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from langgraph_rag_system import (
    execute_advanced_rag_system, 
    ConversationContext,
    classify_intent,
    handle_small_talk,
    update_conversation_context,
    generate_contextual_response_variations
)
from prompts_sistema_padrao import (
    get_conversational_prompt,
    get_response_variations,
    get_structured_prompt
)

@dataclass
class ChatSession:
    """Classe para gerenciar sessões de chat com contexto persistente"""
    session_id: str
    examinador_id: str
    conversation_context: ConversationContext
    conversation_history: List[Dict[str, Any]]
    created_at: str
    last_activity: str
    
    def __post_init__(self):
        if not self.conversation_history:
            self.conversation_history = []
        if not self.created_at:
            self.created_at = time.strftime("%Y-%m-%d %H:%M:%S")
        self.last_activity = time.strftime("%Y-%m-%d %H:%M:%S")

class NaturalChatbotSystem:
    """Sistema principal do chatbot natural e inteligente"""
    
    def __init__(self):
        self.active_sessions = {}
        self.response_variations = get_response_variations()
        self.conversational_prompt = get_conversational_prompt()
    
    def create_session(self, session_id: str, examinador_id: str) -> ChatSession:
        """Cria uma nova sessão de chat"""
        session = ChatSession(
            session_id=session_id,
            examinador_id=examinador_id,
            conversation_context=ConversationContext(),
            conversation_history=[],
            created_at=time.strftime("%Y-%m-%d %H:%M:%S"),
            last_activity=time.strftime("%Y-%m-%d %H:%M:%S")
        )
        
        self.active_sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Obtém uma sessão existente"""
        return self.active_sessions.get(session_id)
    
    def get_welcome_message(self, examinador_id: str = "") -> Dict[str, Any]:
        """Gera mensagem de boas-vindas personalizada"""
        base_messages = [
            "Olá! Sou seu assistente jurídico especializado. Como posso ajudá-lo hoje?",
            "Bem-vindo! Estou aqui para auxiliar com questões jurídicas. Em que posso ajudar?",
            "Olá! Sou especializado em análise jurídica. Qual o tema que gostaria de abordar?"
        ]
        
        quick_suggestions = [
            "Me fale sobre princípios constitucionais",
            "Elabore uma questão sobre direito civil", 
            "Como funciona a responsabilidade civil?",
            "Explique a teoria da imprevisão",
            "Crie uma questão discursiva de direito penal"
        ]
        
        return {
            "message": random.choice(base_messages),
            "quick_suggestions": random.sample(quick_suggestions, 3),
            "examinador_info": f"Examinador ativo: {examinador_id}" if examinador_id else "",
            "capabilities": [
                "Responder perguntas jurídicas",
                "Elaborar questões objetivas e discursivas",
                "Corrigir respostas de forma individualizada",
                "Explicar conceitos complexos de forma didática"
            ]
        }
    
    def generate_quick_replies(self, last_response: str, intent: str) -> List[str]:
        """Gera sugestões de respostas rápidas baseadas no contexto"""
        quick_replies_map = {
            "question": [
                "Me dê mais detalhes",
                "Dê um exemplo prático", 
                "Como isso se aplica na prática?",
                "Qual a jurisprudência sobre isso?"
            ],
            "request_elaboration": [
                "Elabore outra questão",
                "Faça uma versão discursiva",
                "Crie uma questão mais difícil",
                "Qual seria o gabarito?"
            ],
            "request_answer": [
                "Explique melhor os erros",
                "Como melhorar a resposta?",
                "Dê sugestões de estudo",
                "Mostre a resposta modelo"
            ],
            "follow_up": [
                "E sobre outros aspectos?",
                "Há exceções a essa regra?",
                "Como isso mudou recentemente?",
                "Quais os casos polêmicos?"
            ]
        }
        
        # Respostas genéricas sempre disponíveis
        generic_replies = [
            "Me conte mais sobre isso",
            "Dê um exemplo",
            "Como aplicar na prática?",
            "Elabore uma questão sobre esse tema"
        ]
        
        specific_replies = quick_replies_map.get(intent, generic_replies)
        return random.sample(specific_replies, min(3, len(specific_replies)))
    
    def process_message(
        self, 
        session_id: str,
        message: str,
        examinador_id: str,
        operation_type: str = "consultar"
    ) -> Dict[str, Any]:
        """Processa uma mensagem do usuário de forma natural e inteligente"""
        
        # Obter ou criar sessão
        session = self.get_session(session_id)
        if not session:
            session = self.create_session(session_id, examinador_id)
        
        # Atualizar atividade da sessão
        session.last_activity = time.strftime("%Y-%m-%d %H:%M:%S")
        
        try:
            # Classificar intenção com contexto da sessão
            intent_info = classify_intent(message, session.conversation_context)
            
            # Gerar variação de resposta natural
            acknowledgment = random.choice(self.response_variations["acknowledgment"])
            
            # Processar com o sistema RAG aprimorado
            result = execute_advanced_rag_system(
                question=message,
                examinador_id=examinador_id,
                operation_type=operation_type,
                session_id=session_id,
                conversation_history=session.conversation_history,
                conversation_context=session.conversation_context
            )
            
            # Atualizar contexto da sessão
            session.conversation_context = ConversationContext(**result.get("conversation_context", {}))
            session.conversation_history = result.get("conversation_history", [])
            
            # Gerar quick replies baseadas na intenção
            quick_replies = self.generate_quick_replies(
                result.get("response", ""), 
                intent_info["primary_intent"]
            )
            
            # Adicionar elementos conversacionais naturais
            enhanced_result = {
                **result,
                "natural_response": f"{acknowledgment} {result.get('response', '')}",
                "quick_replies": quick_replies,
                "intent_detected": intent_info["primary_intent"],
                "confidence": intent_info["confidence"],
                "conversation_enhanced": True,
                "feedback_enabled": True,
                "session_info": {
                    "session_id": session_id,
                    "messages_count": len(session.conversation_history),
                    "current_topic": session.conversation_context.current_topic,
                    "last_activity": session.last_activity
                }
            }
            
            return enhanced_result
            
        except Exception as e:
            # Fallback gracioso
            error_variations = [
                "Peço desculpas, mas encontrei uma dificuldade técnica.",
                "Infelizmente, houve um problema interno no sistema.",
                "Algo inesperado aconteceu. Poderia tentar reformular?"
            ]
            
            return {
                "response": f"{random.choice(error_variations)} {str(e)}",
                "error": True,
                "quick_replies": ["Tentar novamente", "Mudar de assunto", "Falar com suporte"],
                "session_info": {"session_id": session_id}
            }
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Obtém um resumo da sessão de chat"""
        session = self.get_session(session_id)
        if not session:
            return {"error": "Sessão não encontrada"}
        
        return {
            "session_id": session_id,
            "examinador_id": session.examinador_id,
            "created_at": session.created_at,
            "last_activity": session.last_activity,
            "total_messages": len(session.conversation_history),
            "current_topic": session.conversation_context.current_topic,
            "intent_history": session.conversation_context.intent_history[-5:],  # Últimas 5
            "entities_mentioned": dict(list(session.conversation_context.entities_mentioned.items())[:3])  # Top 3
        }
    
    def clear_session(self, session_id: str) -> bool:
        """Limpa uma sessão de chat"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            return True
        return False
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Obtém informações de todas as sessões ativas"""
        return [
            {
                "session_id": session_id,
                "examinador_id": session.examinador_id,
                "last_activity": session.last_activity,
                "message_count": len(session.conversation_history)
            }
            for session_id, session in self.active_sessions.items()
        ]

# Instância global do sistema
natural_chatbot = NaturalChatbotSystem()

def get_natural_chatbot_instance():
    """Função para obter a instância global do chatbot natural"""
    return natural_chatbot

def quick_chat_test(message: str, examinador_id: str = "dra_juliana"):
    """Função de teste rápido para o sistema de chat natural"""
    session_id = f"test_{int(time.time())}"
    
    result = natural_chatbot.process_message(
        session_id=session_id,
        message=message,
        examinador_id=examinador_id
    )
    
    print(f"🤖 Resposta: {result.get('response', 'Sem resposta')}")
    print(f"💡 Quick Replies: {result.get('quick_replies', [])}")
    print(f"🎯 Intenção: {result.get('intent_detected', 'N/A')} ({result.get('confidence', 0):.2f})")
    
    return result

if __name__ == "__main__":
    print("🚀 Sistema de Chatbot Natural Inicializado!")
    print("📝 Teste rápido:")
    
    # Teste básico
    quick_chat_test("Olá! Me fale sobre responsabilidade civil")
    print("\n" + "="*50 + "\n")
    quick_chat_test("E suas principais características?")