# 📚 Guia do Usuário - Banca Examinadora Virtual

## 🎯 Como Gerenciar Perfis de Examinadores

### 📁 Estrutura de Pastas

O sistema organiza os dados em pastas específicas para facilitar o gerenciamento:

```
data/
├── examinadores/
│   ├── perfis/              # Arquivos YAML com perfis dos examinadores
│   │   ├── prof_silva.yaml
│   │   ├── dra_santos.yaml
│   │   └── seu_examinador.yaml
│   └── prompts/             # Prompts específicos por examinador
│       ├── prof_silva_sistema.txt
│       ├── dra_santos_sistema.txt
│       └── seu_examinador_sistema.txt
├── materiais/
│   ├── documentos/          # Documentos base de conhecimento
│   ├── jurisprudencia/      # Jurisprudência específica
│   ├── doutrina/           # Textos doutrinários
│   └── legislacao/         # Textos de leis
├── prompts/
│   └── sistema/            # Prompts genéricos do sistema
└── vectordb/               # Banco de vetores (gerenciado automaticamente)
```

## 👨‍🏫 Criando um Novo Examinador

### 1. Criar o Perfil do Examinador

Crie um arquivo YAML em `data/examinadores/perfis/` com o seguinte formato:

```yaml
# Exemplo: data/examinadores/perfis/prof_exemplo.yaml
nome: "Prof. Dr. João Exemplo"
area_especialidade: "Direito Penal"
prompt_sistema: "Você é o Prof. Dr. João Exemplo, especialista em Direito Penal com 15 anos de experiência."
prompt_contexto: "Suas respostas devem ser técnicas, citando artigos do Código Penal e jurisprudência relevante."
bibliografia:
  - "CAPEZ, Fernando. Curso de Direito Penal"
  - "BITENCOURT, Cezar Roberto. Tratado de Direito Penal"
  - "GRECO, Rogério. Curso de Direito Penal"
estilo_cobranca: "Rigoroso e sistemático, exige conhecimento da teoria do crime e tipificação precisa"
criterios_avaliacao:
  - "Domínio da teoria geral do crime"
  - "Conhecimento dos tipos penais"
  - "Aplicação dos princípios constitucionais penais"
  - "Capacidade de subsunção do fato à norma"
peso_bibliografia: 1.5
peso_jurisprudencia: 2.0
nivel_rigor: "alto"  # baixo, medio, alto
preferencias_resposta:
  incluir_artigos: true
  citar_precedentes: true
  estilo_formal: true
```

### 2. Criar Prompt Específico (Opcional)

Crie um arquivo TXT em `data/examinadores/prompts/` para prompts mais detalhados:

```
# Exemplo: data/examinadores/prompts/prof_exemplo_sistema.txt
Você é o Prof. Dr. João Exemplo, renomado especialista em Direito Penal.

PERFIL ACADÊMICO:
- 15 anos de experiência no magistério superior
- Especialista em teoria do crime e direito penal econômico
- Autor de diversos artigos sobre tipificação penal

ESTILO DE ENSINO:
- Metodologia socrática: faça perguntas que levem o aluno ao raciocínio
- Sempre cite a base legal (artigos do CP, CPP, CF)
- Exija precisão técnica na linguagem jurídica
- Valorize o conhecimento de jurisprudência dos tribunais superiores

CRITÉRIOS DE AVALIAÇÃO:
1. Precisão na tipificação penal
2. Conhecimento dos elementos do tipo
3. Domínio das excludentes de ilicitude
4. Capacidade de análise de casos concretos

Suas respostas devem ser estruturadas, didáticas e tecnicamente precisas.
```

## 📖 Adicionando Materiais à Base de Conhecimento

### 1. Documentos Gerais
Coloque arquivos `.txt` ou `.md` em `data/materiais/documentos/`

### 2. Jurisprudência
Coloque decisões e súmulas em `data/materiais/jurisprudencia/`

### 3. Doutrina
Coloque textos doutrinários em `data/materiais/doutrina/`

### 4. Legislação
Coloque textos de leis em `data/materiais/legislacao/`

## 🔄 Como o Sistema Consulta os Dados

### Fluxo de Consulta:

1. **Recebe pergunta** do usuário
2. **Carrega perfil** do examinador selecionado (`.yaml`)
3. **Carrega prompt específico** (se existir `.txt`)
4. **Busca documentos relevantes** no banco de vetores
5. **Aplica filtros** baseados no perfil do examinador
6. **Gera resposta contextualizada** seguindo o estilo do examinador

### Exemplo de Consulta:

```python
# O sistema automaticamente:
# 1. Lê data/examinadores/perfis/prof_silva.yaml
# 2. Lê data/examinadores/prompts/prof_silva_sistema.txt (se existir)
# 3. Busca documentos relevantes na base
# 4. Aplica o estilo e critérios do Prof. Silva
# 5. Gera resposta personalizada

resposta = await consultar_examinador(
    pergunta="Explique o princípio da legalidade penal",
    examinador_id="prof_silva",
    contexto_adicional="Concurso para Delegado"
)
```

## 🛠️ Comandos Úteis

### Recarregar Perfis de Examinadores
```bash
# O sistema recarrega automaticamente, mas você pode forçar:
source venv/bin/activate && python -c "
import asyncio
from config_manager import ConfigManager
async def reload():
    cm = ConfigManager()
    exams = await cm.listar_examinadores()
    print(f'Examinadores encontrados: {exams}')
asyncio.run(reload())
"
```

### Adicionar Documentos à Base
```bash
source venv/bin/activate && python -c "
import asyncio
from vector_db import VectorDatabase, carregar_documentos_pasta
async def load_docs():
    vdb = VectorDatabase()
    carregar_documentos_pasta(vdb, './data/materiais/documentos')
    stats = vdb.obter_estatisticas()
    print(f'Total de documentos: {stats[\"total_documentos\"]}')
asyncio.run(load_docs())
"
```

### Testar Examinador
```bash
source venv/bin/activate && python exemplo_uso.py
```

## 📝 Dicas de Boas Práticas

### Para Perfis de Examinadores:
- Use nomes descritivos para os arquivos (ex: `prof_constitucional_rigoroso.yaml`)
- Seja específico nos critérios de avaliação
- Ajuste o `nivel_rigor` conforme o contexto (concurso = alto, aula = medio)
- Use `peso_bibliografia` e `peso_jurisprudencia` para personalizar

### Para Materiais:
- Organize por área do direito em subpastas
- Use nomes descritivos nos arquivos
- Inclua tags relevantes nos metadados
- Mantenha documentos atualizados

### Para Prompts:
- Seja específico sobre o estilo de resposta desejado
- Inclua exemplos de como o examinador deve se comportar
- Mencione preferências de citação e formatação
- Defina claramente os critérios de avaliação

## 🚀 Exemplo Prático Completo

### 1. Criar Examinador de Direito Tributário

**Arquivo:** `data/examinadores/perfis/prof_tributario.yaml`
```yaml
nome: "Prof. Dr. Carlos Tributário"
area_especialidade: "Direito Tributário"
prompt_sistema: "Especialista em Direito Tributário com foco em CTN e jurisprudência do STJ"
prompt_contexto: "Sempre cite artigos do CTN e precedentes do STJ/STF relevantes"
bibliografia:
  - "MACHADO, Hugo de Brito. Curso de Direito Tributário"
  - "CARVALHO, Paulo de Barros. Curso de Direito Tributário"
estilo_cobranca: "Técnico e prático, com foco em casos concretos"
criterios_avaliacao:
  - "Conhecimento do CTN"
  - "Domínio dos princípios tributários"
  - "Capacidade de análise de casos práticos"
nivel_rigor: "alto"
```

### 2. Adicionar Material Específico

**Arquivo:** `data/materiais/legislacao/ctn_principios.md`
```markdown
# Princípios do Direito Tributário - CTN

## Art. 150, CF/88
Sem prejuízo de outras garantias asseguradas ao contribuinte...
```

### 3. Testar o Sistema
```bash
source venv/bin/activate && python iniciar_dashboard_rag.py
```

O sistema automaticamente detectará o novo examinador e materiais!

---

**💡 Lembre-se:** O sistema sempre consulta os arquivos mais recentes nas pastas antes de gerar respostas, então suas modificações são aplicadas imediatamente!
