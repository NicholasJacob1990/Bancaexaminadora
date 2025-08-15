# 🎓 Dashboard RAG - Banca Examinadora Virtual

## 🚀 Uso Standalone (Independente do Claude Desktop)

Este sistema pode ser usado de forma **completamente independente** do Claude Desktop, funcionando como uma aplicação web standalone com todas as funcionalidades RAG integradas.

## 📦 Instalação Rápida

### Opção 1: Instalação Automática
```bash
python instalar_dashboard.py
```

### Opção 2: Instalação Manual
```bash
pip install -r requirements.txt
python dashboard.py
```

## 🌐 Execução

### Métodos de Inicialização:

#### 1. **Launcher Simples** (Recomendado)
```bash
python dashboard.py
```

#### 2. **Launcher Completo** (Com diagnósticos)
```bash
python iniciar_dashboard_rag.py
```

#### 3. **Atalho da Área de Trabalho**
- Execute `instalar_dashboard.py` para criar atalhos automáticos
- Clique duplo no atalho criado

#### 4. **Scripts do Sistema**
- **Windows**: `Dashboard_RAG.bat`
- **macOS/Linux**: `Dashboard_RAG.sh`

## 🎯 Funcionalidades Disponíveis

### 📊 Dashboard Web Completo
- **URL**: http://localhost:5001
- **Interface moderna** com ícones personalizados
- **Gerenciamento visual** de todos os componentes

### 🧠 Sistema RAG Integrado
- ✅ **Upload de documentos** (PDF, TXT, MD)
- ✅ **Processamento automático** com embeddings
- ✅ **Busca semântica** inteligente
- ✅ **Banco vetorial** individual por examinador
- ✅ **Progresso em tempo real** do processamento

### 👥 Gerenciamento de Examinadores
- ✅ **Criar examinadores** com perfis personalizados
- ✅ **Editar perfis** existentes
- ✅ **Associar materiais** específicos
- ✅ **Configurar prompts** individualizados
- ✅ **Estatísticas detalhadas** por examinador

### 📚 Processamento de Materiais
- ✅ **Múltiplos formatos**: PDF, TXT, Markdown
- ✅ **Categorização automática**: Legislação, Jurisprudência, Doutrina
- ✅ **Ingestão RAG robusta** com validação
- ✅ **Feedback visual** do progresso
- ✅ **Histórico de uploads** por examinador

## ⚙️ Configuração

### 🔧 Variáveis de Ambiente (Opcionais)
```bash
# Diretório de dados (padrão: ./data)
export DATA_DIR="/caminho/para/dados"

# API OpenAI para embeddings avançados (opcional)
export OPENAI_API_KEY="sua_api_key_aqui"
```

### 📁 Estrutura de Dados
```
data/
├── examinadores/
│   ├── perfis/          # Perfis YAML dos examinadores
│   ├── prompts/         # Prompts personalizados
│   ├── materiais/       # Materiais por examinador
│   └── vectordb/        # Bancos vetoriais individuais
├── materiais/           # Materiais gerais
│   ├── documentos/
│   ├── legislacao/
│   ├── jurisprudencia/
│   └── doutrina/
└── vectordb/           # Banco vetorial geral
```

## 🎨 Interface Visual

### 🌐 Dashboard Principal
- **Cards informativos** com estatísticas
- **Lista de examinadores** com status
- **Botões de ação** intuitivos
- **Ícone personalizado** do dashboard

### 📄 Páginas Disponíveis
- **Dashboard**: Visão geral do sistema
- **Criar Examinador**: Formulário completo
- **Detalhes do Examinador**: Perfil, materiais, estatísticas
- **Editar Perfil**: Modificação de configurações
- **Upload de Materiais**: Interface de arrastar e soltar
- **Progresso RAG**: Acompanhamento em tempo real

## 🔧 Recursos Avançados

### 🧠 Sistema RAG Robusto
- **Embeddings locais** (sentence-transformers)
- **Embeddings OpenAI** (se configurado)
- **Chunking inteligente** de documentos
- **Busca híbrida** (semântica + keyword)
- **Reranking** por relevância

### 📊 Estatísticas Detalhadas
- **Total de documentos** por examinador
- **Status do banco vetorial**
- **Histórico de uploads**
- **Performance de busca**

### 🔄 Atualizações Dinâmicas
- **Recarga automática** de perfis
- **Atualização em tempo real** do banco vetorial
- **Cache inteligente** para performance

## 🚨 Solução de Problemas

### ❌ Erro: "Dependências não encontradas"
```bash
pip install -r requirements.txt
```

### ❌ Erro: "Porta 5001 em uso"
- Feche outros serviços na porta 5001
- Ou modifique a porta em `frontend_examinadores.py`

### ❌ Erro: "Diretório de dados não encontrado"
```bash
# Execute o instalador para criar estrutura
python instalar_dashboard.py
```

### ❌ Performance lenta no RAG
- Configure `OPENAI_API_KEY` para embeddings mais rápidos
- Reduza o tamanho dos documentos
- Use documentos em formato texto quando possível

## 🎯 Casos de Uso

### 👨‍🏫 Para Educadores
- **Criar bancas especializadas** por matéria
- **Organizar materiais** de referência
- **Simular avaliações** contextualizadas

### 👨‍💼 Para Profissionais
- **Base de conhecimento** jurídico personalizada
- **Consultas especializadas** por área
- **Organização de jurisprudência** e doutrina

### 🎓 Para Estudantes
- **Estudo direcionado** com examinadores virtuais
- **Prática de questões** contextualizadas
- **Acesso a materiais** organizados

## 📈 Performance

### ⚡ Otimizações Implementadas
- **Cache inteligente** de embeddings
- **Processamento assíncrono** de documentos
- **Compressão automática** de vetores
- **Índices otimizados** para busca

### 📊 Métricas Típicas
- **Tempo de upload**: ~2-5s por documento PDF
- **Tempo de busca**: ~100-500ms
- **Uso de memória**: ~200-500MB
- **Armazenamento**: ~10-50MB por examinador

## 🔒 Segurança e Privacidade

### 🛡️ Dados Locais
- **Processamento local** de documentos
- **Sem envio** de dados para serviços externos
- **Controle total** sobre informações sensíveis

### 🔐 API Keys
- **Armazenamento seguro** em variáveis de ambiente
- **Uso opcional** da API OpenAI
- **Fallback local** sempre disponível

---

## 🎉 Resultado

Um sistema completo de **Banca Examinadora Virtual** com:
- ✅ **Interface web moderna** e intuitiva
- ✅ **Sistema RAG robusto** e eficiente
- ✅ **Uso standalone** independente
- ✅ **Instalação simples** em qualquer sistema
- ✅ **Funcionalidades completas** preservadas

**Pronto para uso profissional e educacional!** 🚀
