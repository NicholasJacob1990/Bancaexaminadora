# 🎓 Banca Examinadora Virtual - Sistema Web Standalone

Um sistema web avançado que simula uma banca examinadora com diferentes perfis de professores/examinadores, cada um com seu estilo próprio de cobrança, bibliografia e critérios de avaliação. **Agora com integração completa para Claude Desktop!**

## ✨ Funcionalidades Principais

### 🧠 Sistema Inteligente
- **Banco de Vetores**: Busca semântica avançada usando ChromaDB e sentence-transformers
- **Perfis Dinâmicos**: Examinadores personalizáveis com prompts específicos e critérios únicos
- **Base de Conhecimento Modular**: Organizada por tipo (documentos, jurisprudência, doutrina, legislação)
- **Cache Inteligente**: Recarga automática de perfis e materiais das pastas

### 🖥️ Integração Claude Desktop
- **Gerenciamento via Interface**: Crie e edite perfis diretamente no Claude Desktop
- **Upload de Materiais**: Cole conteúdo diretamente na conversa para adicionar à base
- **Navegação de Arquivos**: Liste, visualize e edite arquivos através da interface
- **Validação Automática**: Verifique a integridade do sistema via comandos

### 📚 Gestão de Conteúdo
- **Perfis YAML**: Configuração estruturada e editável de examinadores
- **Prompts Personalizados**: Arquivos TXT específicos para cada examinador
- **Materiais Organizados**: Estrutura de pastas por área do conhecimento
- **Busca Contextual**: Encontre documentos relevantes automaticamente

## 🚀 Instalação

1. **Clone/baixe o projeto**
2. **Instale as dependências**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Execute a configuração inicial**:
   ```bash
   python setup.py
   ```

## 📖 Como Usar

### 1. Iniciar o Sistema Web
```bash
python iniciar_dashboard_rag.py
```

### 2. Ferramentas Disponíveis

#### `listar_examinadores()`
Lista todos os examinadores disponíveis com seus perfis.

#### `consultar_examinador(pergunta, examinador_id, contexto_adicional="")`
Consulta a base de conhecimento através do perfil de um examinador específico.

**Parâmetros:**
- `pergunta`: A pergunta a ser feita
- `examinador_id`: ID do examinador (ex: 'prof_silva', 'dra_santos')
- `contexto_adicional`: Contexto adicional para a consulta

#### `adicionar_examinador(...)`
Adiciona um novo examinador ao sistema.

#### `carregar_documento(caminho_arquivo, titulo, tags)`
Carrega um documento para a base de conhecimento.

## 👨‍🏫 Examinadores Pré-configurados

### Prof. Dr. João Silva - Direito Constitucional
- **Estilo**: Rigoroso e técnico
- **Foco**: Fundamentação jurídica, jurisprudência STF
- **Bibliografia**: Mendes, Barroso, José Afonso da Silva

### Dra. Maria Santos - Direito Civil
- **Estilo**: Prático e aplicado
- **Foco**: Casos cotidianos, contratos, responsabilidade civil
- **Bibliografia**: Gonçalves, Venosa, Gagliano

### Prof. Dr. Carlos Oliveira - Direito Penal
- **Estilo**: Analítico e sistemático
- **Foco**: Teoria do crime, tipificação, princípios penais
- **Bibliografia**: Capez, Bitencourt, Greco

## 📁 Estrutura do Projeto

```
windsurf-project/
├── frontend_examinadores.py  # Sistema web principal
├── examinadores.json      # Configuração dos examinadores
├── requirements.txt       # Dependências Python
├── setup.py              # Script de configuração inicial
├── cliente_exemplo.py     # Exemplo de uso
├── README.md             # Esta documentação
├── documentos/           # Base de conhecimento
│   └── principios_constitucionais.txt
├── logs/                 # Logs do sistema
└── config/              # Configurações adicionais
```

## 🔧 Personalização

### Adicionar Novo Examinador

Edite o arquivo `examinadores.json` ou use a ferramenta `adicionar_examinador()`:

```json
{
  "novo_examinador": {
    "nome": "Prof. Dr. Novo Examinador",
    "area_especialidade": "Área de Especialidade",
    "prompt_sistema": "Prompt personalizado...",
    "bibliografia": ["Livro 1", "Livro 2"],
    "estilo_cobranca": "Descrição do estilo",
    "criterios_avaliacao": ["Critério 1", "Critério 2"]
  }
}
```

### Adicionar Documentos

Coloque seus documentos na pasta `documentos/` e use a ferramenta `carregar_documento()` para indexá-los.

## 🎓 Exemplo de Uso

```python
# Listar examinadores disponíveis
examinadores = await listar_examinadores()

# Fazer uma consulta específica
resposta = await consultar_examinador(
    pergunta="O que é o princípio da supremacia da Constituição?",
    examinador_id="prof_silva",
    contexto_adicional="Concurso para Procurador do Estado"
)
```

## 🔍 Funcionalidades Futuras

- [ ] Extração automática de texto de PDFs e DOCX
- [ ] Sistema de busca mais avançado (embeddings)
- [ ] Interface web para interação
- [ ] Histórico de consultas
- [ ] Avaliação automática de respostas
- [ ] Integração com bases de dados jurídicas

## 📝 Licença

Este projeto é de código aberto. Use e modifique conforme necessário.

## 🤝 Contribuições

Contribuições são bem-vindas! Sinta-se à vontade para:
- Adicionar novos perfis de examinadores
- Melhorar o sistema de busca
- Implementar extração de texto de documentos
- Criar interfaces de usuário

---

**Desenvolvido para simular bancas examinadoras realistas e ajudar na preparação para concursos e provas.**
