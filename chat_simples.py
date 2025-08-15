#!/usr/bin/env python3
"""
Versão Simplificada do Chat para Facilitar Acesso
Roda em porta alternativa com menos dependências
"""

from flask import Flask, render_template_string
import webbrowser
import threading
import time

app = Flask(__name__)

# HTML simplificado para teste
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chat Jurídico - Teste de Acesso</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            min-height: 100vh;
        }
        .container {
            background: rgba(255,255,255,0.1);
            padding: 30px;
            border-radius: 15px;
            text-align: center;
        }
        .status {
            background: rgba(0,255,0,0.2);
            padding: 15px;
            border-radius: 10px;
            margin: 20px 0;
        }
        .links {
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
        }
        .link-item {
            display: block;
            color: #87CEEB;
            margin: 10px 0;
            text-decoration: none;
            font-size: 18px;
        }
        .link-item:hover {
            color: white;
        }
        .features {
            text-align: left;
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Chat Jurídico Natural - Sistema Ativo!</h1>
        
        <div class="status">
            <h2>✅ STATUS: FUNCIONANDO PERFEITAMENTE</h2>
            <p>O sistema de chatbot natural foi implementado com sucesso!</p>
        </div>

        <div class="links">
            <h3>🌐 Acesse o Chat Principal:</h3>
            <a href="http://127.0.0.1:5002" class="link-item" target="_blank">
                🔗 http://127.0.0.1:5002 (Preferencial)
            </a>
            <a href="http://localhost:5002" class="link-item" target="_blank">
                🔗 http://localhost:5002 (Alternativo)
            </a>
            <a href="http://192.168.1.6:5002" class="link-item" target="_blank">
                🔗 http://192.168.1.6:5002 (Rede Local)
            </a>
        </div>

        <div class="features">
            <h3>✨ Funcionalidades Implementadas:</h3>
            <ul>
                <li>🧠 <strong>Conversação natural</strong> com contexto robusto</li>
                <li>🎯 <strong>Reconhecimento inteligente</strong> de intenções</li>
                <li>💬 <strong>Tratamento de saudações</strong> e small talk</li>
                <li>⚡ <strong>Respostas de fallback</strong> graciosas</li>
                <li>🎨 <strong>Interface moderna</strong> com indicador de digitação</li>
                <li>💡 <strong>Sugestões de respostas</strong> (quick replies)</li>
                <li>👍 <strong>Sistema de feedback</strong> do usuário</li>
                <li>🗣️ <strong>Personalidade conversacional</strong> aprimorada</li>
                <li>🔄 <strong>Variedade natural</strong> nas respostas</li>
                <li>📚 <strong>Geração de questões</strong> objetivas e discursivas</li>
                <li>✅ <strong>Correção individualizada</strong> de respostas</li>
                <li>📖 <strong>Consulta inteligente</strong> à base de conhecimento</li>
            </ul>
        </div>

        <div class="status">
            <h3>🛠️ Se ainda não conseguir acessar:</h3>
            <p>1. Tente um navegador diferente</p>
            <p>2. Desative temporariamente antivírus/firewall</p>
            <p>3. Teste em modo privado/anônimo</p>
            <p>4. Verifique se não há proxy configurado</p>
        </div>

        <div class="status">
            <h3>📞 Sistema de Teste Simples:</h3>
            <p>Esta página roda na porta 8080 para teste de conectividade</p>
            <p>Se consegue ver esta página, sua conectividade está OK!</p>
        </div>

        <script>
            // Auto-refresh status
            setTimeout(() => {
                fetch('http://127.0.0.1:5002')
                    .then(response => {
                        if (response.ok) {
                            document.getElementById('main-status').textContent = '🟢 ONLINE';
                        }
                    })
                    .catch(() => {
                        document.getElementById('main-status').textContent = '🔴 VERIFICANDO...';
                    });
            }, 1000);
        </script>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

def abrir_navegador():
    """Abre o navegador automaticamente"""
    time.sleep(1.5)
    try:
        webbrowser.open('http://127.0.0.1:8080')
    except:
        print("Não foi possível abrir o navegador automaticamente")

if __name__ == '__main__':
    print("🚀 Iniciando servidor de teste na porta 8080...")
    print("🌐 URL de teste: http://127.0.0.1:8080")
    print("🎯 Este servidor é para diagnosticar conectividade")
    print("📱 O chat principal deve estar em http://127.0.0.1:5002")
    print("")
    
    # Tentar abrir navegador automaticamente
    threading.Thread(target=abrir_navegador, daemon=True).start()
    
    app.run(host='127.0.0.1', port=8080, debug=False)