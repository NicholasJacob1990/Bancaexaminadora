#!/usr/bin/env python3
"""
Teste simples da API LLM para verificar se está funcionando
"""

import requests
import os
import json

def test_openrouter():
    """Teste direto da API OpenRouter"""
    print("🧪 TESTE: OpenRouter API")
    print("=" * 50)
    
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("❌ OPENROUTER_API_KEY não configurada")
        return False
        
    print(f"✅ API Key encontrada: {api_key[:10]}...")
    
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "http://localhost:5001",
            "X-Title": "Banca Examinadora Virtual Test",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "google/gemini-2.5-pro",
            "messages": [
                {"role": "system", "content": "Você é um assistente especialista em Direito brasileiro."},
                {"role": "user", "content": "Responda brevemente: O que é Direito Administrativo?"}
            ],
            "max_tokens": 200,
            "temperature": 0.7
        }
        
        print("🚀 Enviando request para OpenRouter...")
        print(f"📡 Model: {data['model']}")
        print(f"📝 Message: {data['messages'][1]['content']}")
        
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=30  # Timeout mais curto para teste
        )
        
        print(f"📊 Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            print(f"✅ Resposta recebida:")
            print(f"📄 Content: {content[:200]}...")
            return True
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            print(f"📄 Response: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ TIMEOUT: API demorou mais de 30s para responder")
        return False
    except requests.exceptions.ConnectionError:
        print("❌ CONEXÃO: Erro de conexão com a API")
        return False
    except Exception as e:
        print(f"❌ ERRO: {e}")
        return False

if __name__ == "__main__":
    test_openrouter()