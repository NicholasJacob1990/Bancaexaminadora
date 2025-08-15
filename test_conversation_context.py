#!/usr/bin/env python3
"""
Teste de preservação de contexto em conversa
"""

import requests
import json
import time

BASE_URL = "http://localhost:5001"

def test_streaming_conversation():
    """Testa preservação de contexto na conversa via streaming"""
    print("🧪 TESTE: Preservação de contexto via streaming")
    print("=" * 60)
    
    # Primeira mensagem: gerar questão
    print("\n📝 PASSO 1: Gerando questão...")
    
    history = []
    
    response1 = requests.post(
        f"{BASE_URL}/api/chat/stream",
        headers={"Content-Type": "application/json"},
        json={
            "message": "elabore uma questão discursiva sobre contratos administrativos",
            "examinador_id": "prof_pereira",
            "history": history,
            "use_web_search": False,
            "use_rag": True
        },
        timeout=45,
        stream=True
    )
    
    # Capturar resposta da questão
    question_response = ""
    for line in response1.iter_lines():
        if line:
            try:
                data = json.loads(line.decode('utf-8').replace('data: ', ''))
                if data.get('type') == 'content':
                    question_response += data.get('content', '')
                elif data.get('type') == 'done':
                    break
            except:
                continue
    
    print(f"✅ Questão gerada: {question_response[:100]}...")
    
    # Adicionar ao histórico
    history.append({
        "user": "elabore uma questão discursiva sobre contratos administrativos",
        "assistant": question_response
    })
    
    # Segunda mensagem: responder questão
    print("\n📝 PASSO 2: Respondendo à questão gerada...")
    
    response2 = requests.post(
        f"{BASE_URL}/api/chat/stream",
        headers={"Content-Type": "application/json"},
        json={
            "message": "responda essa questão",
            "examinador_id": "prof_pereira", 
            "history": history,
            "use_web_search": False,
            "use_rag": True
        },
        timeout=45,
        stream=True
    )
    
    # Capturar resposta
    answer_response = ""
    for line in response2.iter_lines():
        if line:
            try:
                data = json.loads(line.decode('utf-8').replace('data: ', ''))
                if data.get('type') == 'content':
                    answer_response += data.get('content', '')
                elif data.get('type') == 'done':
                    break
            except:
                continue
    
    print(f"✅ Resposta gerada: {answer_response[:100]}...")
    
    # Verificar se a resposta faz referência à questão
    if len(answer_response) > 50:
        if "questão" in answer_response.lower() or "pergunta" in answer_response.lower():
            print("✅ SUCESSO: Contexto preservado - resposta faz referência à questão")
            return True
        else:
            print("❌ FALHA: Contexto não preservado - resposta não reconhece a questão")
            return False
    else:
        print("❌ FALHA: Resposta muito curta ou inexistente")
        return False

if __name__ == "__main__":
    success = test_streaming_conversation()
    if success:
        print("\n🎉 TESTE PASSOU: Streaming mantém contexto corretamente!")
    else:
        print("\n❌ TESTE FALHOU: Problema de contexto no streaming")