#!/usr/bin/env python3
"""
Teste do sistema de chat unificado sem LangGraph
"""

import requests
import json

# URL base do servidor
BASE_URL = "http://localhost:5001"

def testar_chat_unificado():
    """Testa o novo sistema de chat unificado"""
    
    # Dados de teste
    payload = {
        "message": "Olá! Como você está hoje?",
        "examinador_id": "examinador_teste",
        "tipo_operacao": "consultar",
        "use_web_search": False,
        "use_rag": True,
        "history": [],
        "documents": []
    }
    
    print("🧪 Testando sistema de chat unificado...")
    print(f"📤 Enviando: {payload['message']}")
    
    try:
        # Fazer requisição
        response = requests.post(
            f"{BASE_URL}/api/chat/invoke",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Resposta recebida com sucesso!")
            print(f"📥 Resposta: {result.get('response', 'Sem resposta')[:200]}...")
            print(f"🎯 Tipo de operação: {result.get('tipo_operacao')}")
            print(f"👨‍🏫 Examinador: {result.get('examinador')}")
            print(f"📚 Área: {result.get('area')}")
            print(f"🔧 Recursos usados: {result.get('recursos_usados')}")
        else:
            print(f"❌ Erro na requisição: {response.status_code}")
            print(f"Detalhes: {response.text}")
            
    except Exception as e:
        print(f"❌ Erro ao conectar: {str(e)}")
        print("Certifique-se de que o servidor está rodando em http://localhost:5001")

def testar_geracao_questao():
    """Testa a geração de questão"""
    
    payload = {
        "message": "Elabore uma questão sobre direito constitucional",
        "examinador_id": "examinador_teste",
        "tipo_operacao": "gerar_questao",
        "use_web_search": True,
        "use_rag": True,
        "history": [],
        "documents": []
    }
    
    print("\n🧪 Testando geração de questão...")
    print(f"📤 Solicitando: {payload['message']}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/chat/invoke",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Questão gerada com sucesso!")
            print(f"📝 Questão: {result.get('response', 'Sem resposta')[:300]}...")
        else:
            print(f"❌ Erro: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Erro ao conectar: {str(e)}")

def testar_correcao():
    """Testa a correção de resposta"""
    
    payload = {
        "message": "O princípio da dignidade humana é fundamental na Constituição de 1988",
        "examinador_id": "examinador_teste",
        "tipo_operacao": "corrigir_resposta",
        "use_web_search": False,
        "use_rag": True,
        "history": [],
        "documents": []
    }
    
    print("\n🧪 Testando correção de resposta...")
    print(f"📤 Resposta do aluno: {payload['message']}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/chat/invoke",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Correção realizada!")
            print(f"📊 Correção: {result.get('response', 'Sem resposta')[:300]}...")
        else:
            print(f"❌ Erro: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Erro ao conectar: {str(e)}")

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 TESTE DO SISTEMA DE CHAT UNIFICADO (SEM LANGGRAPH)")
    print("=" * 60)
    
    # Executar testes
    testar_chat_unificado()
    testar_geracao_questao()
    testar_correcao()
    
    print("\n" + "=" * 60)
    print("✅ Testes concluídos!")
    print("=" * 60)