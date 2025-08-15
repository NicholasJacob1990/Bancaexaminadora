#!/usr/bin/env python3
"""
Teste para verificar se o streaming está funcionando
"""

import sys
import requests
import json
import time

def test_streaming_endpoint():
    """Testa o endpoint de streaming"""
    
    print("🔄 TESTE: Streaming Response")
    print("=" * 50)
    
    # Dados de teste
    test_data = {
        "message": "Explique os princípios do direito constitucional",
        "examinador_id": "dra_santos",
        "history": [],
        "use_web_search": True,
        "use_rag": True,
        "structured_mode": False
    }
    
    print(f"📨 Enviando: {test_data['message']}")
    print(f"👨‍🏫 Examinador: {test_data['examinador_id']}")
    print(f"🌐 Web Search: {'✅' if test_data['use_web_search'] else '❌'}")
    print(f"📚 RAG: {'✅' if test_data['use_rag'] else '❌'}")
    print("-" * 50)
    
    try:
        # Fazer requisição de streaming
        response = requests.post(
            'http://localhost:5001/api/chat/stream',
            json=test_data,
            stream=True,
            timeout=60
        )
        
        if response.status_code == 200:
            print("✅ Conexão SSE estabelecida")
            print("📡 Recebendo stream:")
            print("-" * 30)
            
            # Processar chunks SSE
            content_received = []
            status_updates = []
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])
                            
                            if data.get('type') == 'start':
                                print(f"🚀 INÍCIO: {data.get('message', '')}")
                            elif data.get('type') == 'status':
                                status_msg = data.get('message', '')
                                print(f"📊 STATUS: {status_msg}")
                                status_updates.append(status_msg)
                            elif data.get('type') == 'content':
                                content = data.get('content', '')
                                print(content, end='', flush=True)
                                content_received.append(content)
                            elif data.get('type') == 'done':
                                sources = data.get('sources', [])
                                print(f"\n✅ CONCLUÍDO")
                                if sources:
                                    print(f"📚 Fontes citadas: {len(sources)}")
                                break
                            elif data.get('type') == 'error':
                                print(f"\n❌ ERRO: {data.get('message', '')}")
                                break
                                
                        except json.JSONDecodeError as e:
                            print(f"⚠️  Erro ao parsear JSON: {e}")
                            continue
            
            print("\n" + "=" * 50)
            print("📊 RESUMO DO TESTE:")
            print(f"• Status updates recebidos: {len(status_updates)}")
            print(f"• Chunks de conteúdo: {len(content_received)}")
            print(f"• Total de caracteres: {len(''.join(content_received))}")
            
            if len(content_received) > 0:
                print("✅ Streaming funcionando corretamente!")
                return True
            else:
                print("❌ Nenhum conteúdo recebido")
                return False
                
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            print(f"Resposta: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro de conexão: {e}")
        return False
    except Exception as e:
        print(f"❌ Erro geral: {e}")
        return False

def test_regular_endpoint():
    """Testa o endpoint regular para comparação"""
    
    print("\n🔄 TESTE: Endpoint Regular (comparação)")
    print("=" * 50)
    
    test_data = {
        "message": "O que é devido processo legal?",
        "examinador_id": "dra_santos",
        "history": [],
        "use_web_search": False,
        "use_rag": True,
        "structured_mode": False
    }
    
    try:
        response = requests.post(
            'http://localhost:5001/api/chat/invoke',
            json=test_data,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Endpoint regular funcionando")
            print(f"📝 Resposta: {len(data.get('response', ''))} caracteres")
            return True
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False

if __name__ == "__main__":
    print("🧪 TESTE DE FUNCIONALIDADE DE STREAMING")
    print("=" * 60)
    
    # Verificar se o servidor está rodando
    try:
        health_check = requests.get('http://localhost:5001/', timeout=5)
        print("✅ Servidor Flask está executando")
    except:
        print("❌ Servidor Flask não está executando")
        print("   Execute: python frontend_examinadores.py")
        sys.exit(1)
    
    # Executar testes
    streaming_ok = test_streaming_endpoint()
    regular_ok = test_regular_endpoint()
    
    print("\n" + "=" * 60)
    print("🏁 RESULTADO FINAL:")
    print(f"• Streaming: {'✅ OK' if streaming_ok else '❌ FALHOU'}")
    print(f"• Regular: {'✅ OK' if regular_ok else '❌ FALHOU'}")
    
    if streaming_ok and regular_ok:
        print("\n🎉 Todos os testes passaram! Sistema pronto para uso.")
    else:
        print("\n⚠️  Alguns testes falharam. Verifique a configuração.")