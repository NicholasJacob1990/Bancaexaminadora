# Sistema de Banca Examinadora - Versão Modular

## Visão Geral

Este projeto foi refatorado em uma estrutura modular usando LangGraph, com chamadas reais para APIs de LLM, RAG e busca web. O sistema permite criar assistentes jurídicos especializados que podem gerar questões, responder perguntas e fornecer consultas baseadas em conhecimento jurídico.

## Estrutura dos Arquivos

```
BancaExaminadora/
├── config.py          # Configuração dos examinadores
├── state.py           # Definição do estado do grafo
├── utils.py           # Funções utilitárias
├── prompts.py         # Templates de prompts
├── graph_nodes.py     # Lógica dos nós do workflow
├── workflow.py        # Definição do grafo LangGraph
├── main.py           # Ponto de entrada da aplicação
├── requirements.txt  # Dependências Python
├── .env.example     # Variáveis de ambiente
└── README_MODULAR.md # Esta documentação
```

## Funcionalidades

- **Múltiplos Examinadores**: Cada um com perfil, área de especialidade e estilo próprios
- **Busca RAG**: Integração com base de conhecimento vetorial
- **Busca Web**: Pesquisa em sites jurídicos usando Tavily
- **Detecção de Intenção**: Identifica automaticamente o tipo de solicitação
- **Execução Paralela**: RAG e Web Search executam simultaneamente
- **Histórico de Conversa**: Mantém contexto entre interações

## Instalação

### 1. Instalar Dependências

As dependências já estão no `requirements.txt` existente do projeto:

```bash
pip install -r requirements.txt
```

**Nota**: O sistema usa o RAG e gerenciadores já existentes no projeto.

### 2. Configurar Variáveis de Ambiente

Copie o arquivo de exemplo e configure suas chaves de API:

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas chaves reais:

```env
# Chave principal (recomendado)
OPENROUTER_API_KEY=sk-or-your-openrouter-key-here

# Chaves de fallback (opcionais mas recomendadas)
GOOGLE_API_KEY=your-google-api-key-here
ANTHROPIC_API_KEY=your-anthropic-api-key-here
OPENAI_API_KEY=sk-your-openai-api-key-here

# Para busca web
TAVILY_API_KEY=tvly-your-tavily-api-key-here
```

### 3. Executar o Sistema

```bash
python main.py
```

## Como Usar

### Comandos Básicos

1. **Gerar Questão**: "Elabore uma questão sobre princípios constitucionais"
2. **Responder Questão**: "Responda a questão anterior"
3. **Consulta Geral**: "Explique o princípio da legalidade"
4. **Sair**: Digite "sair" para terminar

### Exemplo de Uso

```
--- Assistente Jurídico Avançado ---
Olá! Sou seu assistente de IA. Digite 'sair' para terminar.
Examinador selecionado: prof_joao_silva

Você: Elabore uma questão sobre controle de constitucionalidade

-> Executando nó: load_examiner_node
-> Executando nó: intent_detection_node
INFO: Intenção detectada: gerar_questao
-> Executando nó: parallel_search_node
INFO: Buscando no RAG sobre 'Elabore uma questão sobre controle de constitucionalidade' na área 'Direito Constitucional'...
INFO: Buscando na Web sobre 'Elabore uma questão sobre controle de constitucionalidade'...
-> Executando nó: generate_response_node
INFO: Enviando prompt para o LLM...

Assistente: [Resposta elaborada do LLM com base no contexto RAG e Web]
```

## Personalização

### Adicionar Novo Examinador

Edite `config.py` e adicione um novo perfil:

```python
"novo_examinador": {
    "id": "novo_examinador",
    "nome": "Prof. Dr. Novo Examinador",
    "area": "Direito Civil",
    "estilo": "Prático e direto",
    "nivel_rigor": "Alto",
    "bibliografia": [...],
    "criterios_avaliacao": [...],
    "prompt_sistema": "Você é o Prof. Dr. Novo Examinador..."
}
```

### Modificar Prompts

Edite `prompts.py` para ajustar como o sistema interage com o LLM:

```python
def build_agent_prompt(config, question, history, context):
    # Personalize a construção do prompt aqui
    return prompt
```

### Integrar Novo Serviço

Edite `graph_nodes.py` para adicionar ou modificar integrações:

```python
def custom_search(query: str) -> List[Dict]:
    # Adicione sua integração aqui
    pass
```

## APIs Integradas

### OpenRouter (LLM Principal)
- **Modelos**: Gemini 2.5 Pro e Claude Sonnet 4
- **Uso**: Geração de respostas e questões com modelos específicos por agente
- **Configuração**: `OPENROUTER_API_KEY` no .env
- **Fallback**: APIs diretas (Google, Anthropic, OpenAI)

### Sistema RAG Local
- **Uso**: Busca na base de conhecimento local (ChromaDB)
- **Gerenciador**: MultiVectorManager integrado
- **Dados**: Materiais específicos por examinador + base geral
- **Sem configuração adicional**: Usa sistema existente

### Tavily (Web Search)
- **Uso**: Busca em sites jurídicos brasileiros
- **Sites**: STF, STJ, Conjur, TST
- **Configuração**: `TAVILY_API_KEY` no .env

## Fluxo de Execução

1. **load_examiner**: Carrega configuração do examinador
2. **intent_detection**: Detecta intenção (gerar questão, responder, consultar)
3. **parallel_search**: Executa RAG e Web Search em paralelo
4. **generate_response**: Constrói prompt e chama LLM

## Tratamento de Erros

O sistema possui fallbacks para quando APIs falham:

- **RAG**: Retorna conteúdo básico se o serviço estiver indisponível
- **Web Search**: URLs básicas se Tavily falhar
- **LLM**: Resposta simples se OpenAI falhar

## Extensões Futuras

- [ ] Interface web com Streamlit/Flask
- [ ] Múltiplos modelos de LLM
- [ ] Cache de respostas
- [ ] Métricas de uso
- [ ] Exportação para PDF
- [ ] Integração com mais fontes jurídicas

## Suporte

Para dúvidas ou problemas:
1. Verifique as configurações no `.env`
2. Confirme se as APIs estão funcionando
3. Consulte os logs de erro
4. Verifique a conectividade de rede

## Licença

Este projeto é para uso educacional e profissional em ambientes jurídicos.