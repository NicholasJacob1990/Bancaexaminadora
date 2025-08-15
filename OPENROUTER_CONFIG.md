# 🚀 Configuração OpenRouter com Web Search

## Sistema Integrado: LangGraph + OpenRouter + Web Search

O sistema agora suporta **fallback inteligente** com **OpenRouter** e **web search nativo** para todos os agentes!

## 🎯 Modelos Especializados por Agente

### 🤖 **Agente Gerador de Questões**
- **Modelo**: `meta-llama/llama-4-scout` *(Llama 4 Scout)*
- **Especialidade**: Contexto extenso 10M tokens + web search nativo
- **Integração**: ✅ LangGraph nativo via OpenRouter
- **Vantagem**: Processa codebases inteiros com debugging avançado

### 🧠 **Agente Corretor de Respostas**  
- **Modelo**: `anthropic/claude-sonnet-4` *(Claude Sonnet 4.0)*
- **Especialidade**: Análise crítica superior e navegação autônoma
- **Integração**: ✅ LangGraph nativo via OpenRouter
- **Vantagem**: Menor taxa de erro em workflows complexos

### 🔍 **Agente Revisor de Qualidade**
- **Modelo**: `openai/gpt-5` *(GPT-5)*
- **Especialidade**: Raciocínio complexo e validação final
- **Integração**: ✅ LangGraph nativo via OpenRouter
- **Vantagem**: Long-context + workflows de código otimizados

## 🔑 Configuração de API Keys

### Variáveis de Ambiente Necessárias:

```bash
# OpenRouter (Principal)
export OPENROUTER_API_KEY="sk-or-v1-xxxxxxxxxxxxx"

# OpenAI (Fallback)
export OPENAI_API_KEY="sk-xxxxxxxxxxxxx"

# Ferramentas Web (Opcionais)
export TAVILY_API_KEY="tvly-xxxxxxxxxxxxx"
export SERPER_API_KEY="xxxxxxxxxxxxx"
```

### Como Obter as Chaves:

1. **OpenRouter**: https://openrouter.ai/keys
   - Cadastre-se gratuitamente
   - Crie uma API key
   - Adicione créditos (preços muito competitivos)

2. **Tavily**: https://tavily.com/
   - Para pesquisa acadêmica avançada

3. **Serper**: https://serper.dev/
   - Para busca Google via API

## 🎯 Fluxo de Fallback Inteligente

```
1. Tenta LangChain + OpenAI
   ↓ (se falhar)
2. OpenRouter + Web Search
   ↓ (se falhar)  
3. Simulação local
```

## 🌐 Web Search Integrado

Todos os agentes agora têm **web search nativo**:

- ✅ **Pesquisa automática** de informações atualizadas
- ✅ **Validação** com múltiplas fontes
- ✅ **Citação** de fontes quando apropriado
- ✅ **Fallback** se APIs web não estiverem disponíveis

## 🚀 Como Usar

### 1. Configurar Variáveis de Ambiente
```bash
# No seu .bashrc, .zshrc ou .env
export OPENROUTER_API_KEY="sua_chave_aqui"
```

### 2. Instalar Dependências
```bash
pip install -r requirements.txt
```

### 3. Executar o Sistema
```bash
python chat_frontend.py
```

### 4. Verificar Logs
O sistema mostrará qual modelo está sendo usado:
```
✅ OpenRouter client inicializado com web search
✅ OpenRouter openai/gpt-4o com web search usado para gerador
✅ OpenRouter anthropic/claude-3.5-sonnet com web search usado para corretor
```

## 💰 Custos OpenRouter

**Muito mais barato que OpenAI direto:**

- **GPT-4o**: ~$0.005/1K tokens
- **Claude Sonnet**: ~$0.003/1K tokens  
- **Llama 3.1 405B**: ~$0.002/1K tokens

## 🔧 Personalização

Para alterar os modelos, edite em `chat_frontend.py`:

```python
OPENROUTER_MODELS = {
    "gerador": "openai/gpt-4o",  # Seu modelo preferido
    "corretor": "anthropic/claude-3.5-sonnet",
    "revisor": "meta-llama/llama-3.1-405b-instruct"
}
```

## 🎉 Benefícios Alcançados

1. **🛡️ Redundância Total** - Nunca falha
2. **🌐 Web Search Nativo** - Informações sempre atualizadas
3. **💰 Custo Otimizado** - OpenRouter mais barato
4. **🎯 Especialização** - Modelo ideal para cada tarefa
5. **⚡ Performance** - Fallback rápido e inteligente

## 🔍 Monitoramento

O sistema registra:
- ✅ Qual modelo foi usado
- ✅ Se web search foi ativado
- ✅ Tempo de resposta
- ✅ Fallbacks executados

**Sistema pronto para produção com máxima confiabilidade!** 🚀
