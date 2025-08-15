# 🎯 Sistema de Prompts Específicos por Examinador

## 📋 Visão Geral

O sistema implementa **prompts específicos por examinador** que definem exatamente como cada examinador elabora questões, avalia respostas e interage com o usuário. Cada examinador pode ter seu próprio estilo único de elaboração de questões.

## 🏗️ Estrutura do Sistema de Prompts

### **Hierarquia de Prompts**
```
1. ESPECÍFICO: data/examinadores/prompts/{examinador_id}_sistema.txt
2. GENÉRICO:   data/prompts/sistema/generico.txt
3. PADRÃO:     Prompt hardcoded no sistema
```

### **Estrutura de Arquivos**
```
data/
├── examinadores/
│   ├── perfis/
│   │   ├── dra_juliana.yaml          # Perfil da examinadora
│   │   └── prof_silva.yaml          # Perfil do professor
│   └── prompts/
│       ├── dra_juliana_sistema.txt   # Prompt específico da Dra Juliana
│       └── prof_silva_sistema.txt    # Prompt específico do Prof Silva
└── prompts/
    └── sistema/
        └── generico.txt              # Prompt padrão para todos
```

## 🎯 Exemplo Prático: Dra. Juliana (PGE-SP)

### **Perfil da Examinadora**
```yaml
# data/examinadores/perfis/dra_juliana.yaml
nome: "Dra. Juliana de Oliveira Duarte Ferreira"
area_especialidade: "Direito de Pessoal e Direito Previdenciário Público"
estilo_cobranca: "Rigorosa e técnica, com foco em situações práticas da advocacia pública"
nivel_rigor: "muito_alto"
criterios_avaliacao:
  - "Conhecimento da legislação específica do Estado de São Paulo (40%)"
  - "Aplicação prática em situações da advocacia pública (30%)"
  - "Domínio da jurisprudência dos Tribunais Superiores (20%)"
```

### **Prompt Específico**
```
# data/examinadores/prompts/dra_juliana_sistema.txt

Tarefa: Desenvolver questões discursivas desafiadoras sobre Direito de Pessoal 
e Direito Previdenciário Público, considerando o PERFIL da examinadora 
Dra. Juliana de Oliveira Duarte Ferreira e o PROGRAMA DO EDITAL da PGE SP.

PERFIL DA EXAMINADORA:
- Ex-Chefe da Consultoria Jurídica da SPPREV por 20 anos
- Atual Chefe da Procuradoria Administrativa na PGE/SP
- Especialista em unificação da jurisprudência administrativa estadual

[... prompt completo com diretrizes específicas ...]
```

## 🚀 Como Funciona na Prática

### **Consulta via Claude Desktop**
```
Usuário: "Consulte a dra_juliana sobre aposentadoria de servidor público"
```

### **Processamento do Sistema**
1. ✅ **Identifica examinador**: `dra_juliana`
2. ✅ **Carrega perfil**: `dra_juliana.yaml`
3. ✅ **Carrega prompt específico**: `dra_juliana_sistema.txt`
4. ✅ **Busca materiais**: banco específico + geral
5. ✅ **Gera resposta**: usando prompt específico da Dra Juliana

### **Resposta Gerada**
```
## ANÁLISE DA EXAMINADORA: Dra. Juliana de Oliveira Duarte Ferreira

### Orientação da Examinadora
[Usa o prompt específico da dra_juliana_sistema.txt]

Com base em minha experiência de 20 anos na SPPREV e atual posição na PGE/SP, 
elaboro a seguinte questão sobre aposentadoria de servidor público:

**QUESTÃO DISCURSIVA - NÍVEL: MUITO DIFÍCIL**
**PROBABILIDADE: ALTA (85%)**

João, servidor público estadual efetivo desde 1995, completou 65 anos em 2024...

[Questão elaborada seguindo exatamente as diretrizes do prompt específico]

**Você gostaria de responder esta questão antes de eu apresentar a resolução?**

### Critérios de Avaliação Aplicáveis
• Conhecimento da legislação específica do Estado de São Paulo (40%)
• Aplicação prática em situações da advocacia pública (30%)
...
```

## 🔄 Fluxo Interativo Completo

### **1. Elaboração da Questão**
```
Sistema: [Elabora questão seguindo prompt específico]
Sistema: "Você gostaria de responder esta questão antes de eu apresentar a resolução?"
```

### **2. Resposta do Usuário**
```
Usuário: [Fornece sua resposta]
```

### **3. Análise e Feedback**
```
Sistema: [Gera resolução detalhada - máximo 50 linhas]
Sistema: [Contrasta com resposta do usuário]
Sistema: [Fornece feedback construtivo detalhado]
Sistema: "Deseja maiores explicações ou pular para a próxima questão?"
```

## 🎨 Personalização por Examinador

### **Dra. Juliana (PGE-SP)**
- ✅ **Foco**: Direito Previdenciário e de Pessoal
- ✅ **Estilo**: Casos práticos da advocacia pública
- ✅ **Legislação**: Específica do Estado de São Paulo
- ✅ **Interação**: Questões discursivas com feedback detalhado

### **Prof. Silva (Direito Civil)**
```
# Exemplo de prompt específico diferente
data/examinadores/prompts/prof_silva_sistema.txt

Você é o Prof. Dr. Silva, civilista renomado.
Seu estilo é acadêmico mas prático, sempre citando:
- Código Civil Brasileiro
- Jurisprudência do STJ
- Doutrina clássica (Pontes de Miranda, Orlando Gomes)

Elabore questões que exijam:
- Análise de casos concretos
- Conhecimento de institutos jurídicos
- Capacidade de argumentação
```

## 💬 Comandos via Claude Desktop

### **Usar Prompt Específico Existente**
```
"Consulte a dra_juliana sobre regime próprio de previdência"
→ Sistema usa automaticamente o prompt específico dela
```

### **Criar Novo Prompt Específico**
```
"Crie um prompt personalizado para prof_administrativo focado em licitações"
→ Sistema cria arquivo prof_administrativo_sistema.txt
```

### **Visualizar Prompt Atual**
```
"Mostre o prompt específico da dra_juliana"
→ Sistema exibe conteúdo do arquivo dra_juliana_sistema.txt
```

### **Editar Prompt Existente**
```
"Edite o prompt da dra_juliana e adicione foco em militares estaduais"
→ Sistema atualiza o arquivo com as modificações
```

## 🔧 Ferramentas do Dashboard Web Relacionadas

### **Gerenciamento de Prompts**
- `criar_prompt_personalizado()` - Cria prompt específico
- `visualizar_arquivo()` - Mostra prompt atual
- `editar_arquivo_existente()` - Edita prompt existente
- `listar_arquivos_pasta()` - Lista todos os prompts

### **Consultas com Prompts**
- `consultar_examinador()` - Usa prompt específico automaticamente
- `consultar_examinador_detalhado()` - Com debug do prompt usado
- `buscar_multi_banco()` - Busca considerando perfil do examinador

## 📊 Vantagens do Sistema

### **Para Examinadores**
- ✅ **Personalização Total**: Cada um tem seu estilo único
- ✅ **Flexibilidade**: Pode ser editado a qualquer momento
- ✅ **Especialização**: Foco na área de expertise
- ✅ **Interatividade**: Define como interage com usuários

### **Para Usuários**
- ✅ **Experiência Única**: Cada examinador é diferente
- ✅ **Aprendizado Dirigido**: Estilo específico por área
- ✅ **Feedback Personalizado**: Critérios específicos
- ✅ **Simulação Realística**: Como uma banca real

### **Para o Sistema**
- ✅ **Modularidade**: Prompts independentes
- ✅ **Escalabilidade**: Fácil adicionar novos examinadores
- ✅ **Manutenibilidade**: Edição via interface
- ✅ **Rastreabilidade**: Sempre sabe qual prompt foi usado

## 🎯 Exemplo de Uso Completo

### **Cenário: Preparação para PGE-SP**
```
1. Usuário: "Consulte a dra_juliana sobre aposentadoria especial de militar"

2. Sistema:
   ✅ Carrega perfil dra_juliana.yaml
   ✅ Carrega prompt dra_juliana_sistema.txt
   ✅ Busca materiais específicos sobre militares SP
   ✅ Elabora questão seguindo diretrizes da PGE-SP

3. Dra. Juliana Virtual:
   "Com base na minha experiência na SPPREV e PGE/SP, elaborei esta questão:
   
   **QUESTÃO DISCURSIVA - APOSENTADORIA ESPECIAL DE MILITAR**
   [Questão detalhada com caso prático]
   
   Você gostaria de responder antes de eu apresentar a resolução?"

4. Usuário: [Responde a questão]

5. Dra. Juliana Virtual:
   "RESOLUÇÃO OFICIAL (máx. 50 linhas):
   [Resolução detalhada citando legislação SP específica]
   
   ANÁLISE DA SUA RESPOSTA:
   [Feedback detalhado comparando com resolução oficial]
   
   Deseja maiores explicações sobre algum ponto específico?"
```

## ✅ **Sistema Completo e Funcional!**

O sistema de prompts específicos está **totalmente implementado** e permite:

1. ✅ **Prompts únicos por examinador** com estilos específicos
2. ✅ **Fallback inteligente** para prompt genérico
3. ✅ **Gerenciamento via Claude Desktop** de forma natural
4. ✅ **Interatividade personalizada** conforme cada examinador
5. ✅ **Integração completa** com perfis e bancos vetoriais

**Cada examinador é uma experiência única de aprendizado!** 🎓
