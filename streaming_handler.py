#!/usr/bin/env python3
"""
Handler para streaming de respostas do LLM em tempo real
"""

import json
import time
from typing import Generator, Dict, Any
import requests
import os

def stream_openrouter_response(prompt: str, model: str = "google/gemini-2.5-pro") -> Generator[str, None, None]:
    """
    Faz chamada streaming para OpenRouter e retorna um gerador de chunks
    """
    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        yield "data: " + json.dumps({"error": "OpenRouter API key não configurada"}) + "\n\n"
        return
    
    headers = {
        "Authorization": f"Bearer {api_key}",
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
        "max_tokens": 2500,
        "temperature": 0.7,
        "stream": True  # IMPORTANTE: Habilita streaming
    }
    
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=data,
            stream=True  # IMPORTANTE: Stream a resposta
        )
        response.raise_for_status()
        
        # Processar chunks de streaming
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:]  # Remove 'data: '
                    
                    if data_str == '[DONE]':
                        yield "data: " + json.dumps({"done": True}) + "\n\n"
                        break
                    
                    try:
                        chunk_data = json.loads(data_str)
                        if 'choices' in chunk_data and chunk_data['choices']:
                            content = chunk_data['choices'][0].get('delta', {}).get('content', '')
                            if content:
                                # Envia o chunk para o cliente
                                yield "data: " + json.dumps({"content": content}) + "\n\n"
                    except json.JSONDecodeError:
                        continue
                        
    except Exception as e:
        yield "data: " + json.dumps({"error": str(e)}) + "\n\n"

def stream_mock_response(prompt: str) -> Generator[str, None, None]:
    """
    Mock de streaming para testes sem API
    """
    # Resposta simulada baseada no prompt
    if "responda" in prompt.lower() or "TAREFA: Responda" in prompt:
        response_text = """Prezados(as),

Excelente questão. Procedo agora à análise detalhada com a devida fundamentação legal e jurisprudencial.

**a) Análise da Procedência da Pretensão de Carlos**

Não, a pretensão de Carlos não é procedente. 

Com o advento da Lei nº 13.467/2017 (Reforma Trabalhista), o Art. 611-A da CLT passou a prever, em seu inciso III, que a convenção coletiva e o acordo coletivo de trabalho têm prevalência sobre a lei quando dispuserem sobre "intervalo intrajornada, respeitado o limite mínimo de trinta minutos para jornadas superiores a seis horas".

O STF, no julgamento do Tema 1.046 de Repercussão Geral (ARE 1121633), confirmou a validade de tais acordos, fixando a tese de que são constitucionais os acordos e convenções coletivas que pactuam limitações de direitos trabalhistas, desde que respeitados os direitos absolutamente indisponíveis.

**b) Tensão entre Proteção e Autonomia Coletiva**

Este caso ilustra a tensão moderna entre o princípio da proteção ao trabalhador e o princípio da autonomia da vontade coletiva. A Reforma Trabalhista representa um movimento de valorização da negociação coletiva.

**c) Diferença para Supressão do 13º Salário**

A supressão do 13º salário seria nula, pois é direito constitucional (Art. 7º, VIII, CF) e está no Art. 611-B, X, da CLT como direito indisponível.

---
📚 **FONTES CONSULTADAS:**
• Material interno: CLT Arts. 611-A e 611-B
• Web: STF Tema 1.046 - ARE 1121633
• Bibliografia: Mauricio Godinho Delgado - Curso de Direito do Trabalho"""
    else:
        response_text = "Analisando sua pergunta com base nas fontes consultadas, posso afirmar que..."
    
    # Simula streaming palavra por palavra
    words = response_text.split()
    for i, word in enumerate(words):
        # Envia palavra com espaço
        yield "data: " + json.dumps({"content": word + " "}) + "\n\n"
        time.sleep(0.03)  # Simula velocidade de digitação
    
    # Sinaliza fim do streaming
    yield "data: " + json.dumps({"done": True}) + "\n\n"