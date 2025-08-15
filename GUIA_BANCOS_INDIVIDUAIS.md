# 🗄️ Guia de Bancos Vetoriais Individuais por Examinador

## 🎯 Visão Geral

O sistema agora suporta **bancos vetoriais específicos** para cada examinador, permitindo que cada um tenha sua própria base de conhecimento especializada, além do banco geral compartilhado.

## 🏗️ Estrutura dos Bancos

### Banco Geral (Compartilhado)
```
data/vectordb/
├── chroma.sqlite3          # Base de dados principal
└── base_conhecimento_geral # Coleção compartilhada
```

### Bancos Específicos por Examinador
```
data/examinadores/vectordb/
├── prof_silva/
│   ├── chroma.sqlite3
│   └── conhecimento_prof_silva/
├── dra_santos/
│   ├── chroma.sqlite3
│   └── conhecimento_dra_santos/
└── [examinador_id]/
    ├── chroma.sqlite3
    └── conhecimento_[examinador_id]/
```

### Materiais Específicos por Examinador
```
data/examinadores/materiais/
├── prof_silva/
│   ├── contratos_especializados.md
│   ├── jurisprudencia_civil.txt
│   └── doutrina_responsabilidade.pdf
├── dra_santos/
│   ├── direito_penal_especial.md
│   └── crimes_contra_vida.txt
└── [examinador_id]/
    └── [materiais específicos]
```

## 🚀 Como Usar via Claude Desktop

### 1. **Criar Banco Específico para Examinador**
```
Crie um banco vetorial específico para o prof_silva
```
**Sistema responde:** Banco criado em `data/examinadores/vectordb/prof_silva/`

### 2. **Adicionar Material Específico**
```
Quero adicionar um material específico para o prof_silva sobre contratos administrativos:

Título: Contratos Administrativos Especializados
Tipo: doutrina
Tags: contratos, administrativo, licitacao

Conteúdo:
[Cole aqui o texto completo do material especializado]
```

### 3. **Carregar Pasta de Materiais**
```
Carregue todos os materiais da pasta data/examinadores/materiais/prof_silva para o banco específico dele
```

### 4. **Buscar em Múltiplos Bancos**
```
Busque por "responsabilidade civil" considerando o banco específico do prof_silva e o banco geral
```

### 5. **Consulta com Priorização**
```
Consulte o prof_silva sobre "contratos públicos" - ele deve usar principalmente seu banco específico
```

## 🔧 Ferramentas do Dashboard Web Disponíveis

### **Gerenciamento de Bancos**
- `criar_banco_examinador(examinador_id)` - Cria banco específico
- `listar_bancos_vetoriais()` - Lista todos os bancos disponíveis
- `obter_estatisticas_sistema()` - Estatísticas completas do sistema

### **Gestão de Materiais**
- `adicionar_material_examinador(examinador_id, titulo, conteudo, tipo, tags)` - Adiciona material específico
- `carregar_materiais_pasta_examinador(examinador_id, pasta_path)` - Carrega pasta completa

### **Busca Avançada**
- `buscar_multi_banco(query, examinador_id, limite, usar_geral)` - Busca em múltiplos bancos
- `consultar_examinador(pergunta, examinador_id)` - Consulta com priorização automática

## 🎯 Lógica de Priorização

### Quando um examinador é consultado:

1. **Busca no Banco Específico** (se existir)
   - Score multiplicado por **1.2** (boost de 20%)
   - Prioridade máxima para materiais especializados

2. **Busca no Banco Geral**
   - Score normal
   - Complementa com conhecimento compartilhado

3. **Combinação Inteligente**
   - Resultados ordenados por relevância final
   - Máximo de documentos configurável
   - Indicação da fonte (específico/geral)

## 📊 Exemplo Prático

### Cenário: Prof. Silva (Direito Civil)

**1. Configuração Inicial:**
```bash
# Estrutura criada automaticamente
data/examinadores/
├── perfis/prof_silva.yaml
├── materiais/prof_silva/
│   ├── responsabilidade_civil_avancada.md
│   ├── contratos_especiais.txt
│   └── jurisprudencia_stj_civil.md
└── vectordb/prof_silva/
    └── [banco vetorial específico]
```

**2. Consulta do Usuário:**
> "Prof Silva, explique sobre responsabilidade civil por danos morais"

**3. Processo de Busca:**
- ✅ Busca no banco específico do Prof Silva (3 docs encontrados, score boost 1.2)
- ✅ Busca no banco geral (2 docs encontrados, score normal)
- ✅ Combinação e ordenação por relevância
- ✅ Resposta personalizada com estilo do Prof Silva

**4. Resultado:**
```json
{
  "resposta": "[Resposta detalhada do Prof Silva]",
  "documentos_consultados": 5,
  "fontes_utilizadas": ["examiner_prof_silva", "geral"],
  "examinador": {
    "nome": "Prof. Dr. Silva",
    "area": "Direito Civil",
    "nivel_rigor": "alto"
  }
}
```

## 🎨 Vantagens do Sistema

### **Para Examinadores**
- ✅ **Especialização**: Cada um tem sua base de conhecimento única
- ✅ **Personalização**: Materiais específicos da área de atuação
- ✅ **Autonomia**: Banco independente para desenvolvimento próprio

### **Para o Sistema**
- ✅ **Escalabilidade**: Bancos separados = melhor performance
- ✅ **Flexibilidade**: Combina conhecimento específico + geral
- ✅ **Organização**: Estrutura clara e modular

### **Para Usuários**
- ✅ **Precisão**: Respostas mais especializadas e relevantes
- ✅ **Transparência**: Sabe de onde vem cada informação
- ✅ **Qualidade**: Melhor curadoria por área de conhecimento

## 🔄 Fluxo de Trabalho Recomendado

### **1. Planejamento**
```
1. Identifique as áreas de especialização
2. Crie perfis de examinadores específicos
3. Organize materiais por especialidade
4. Defina estratégia de curadoria
```

### **2. Implementação**
```
1. Crie bancos específicos para cada examinador
2. Alimente com materiais especializados
3. Teste consultas para validar relevância
4. Ajuste pesos e critérios conforme necessário
```

### **3. Manutenção**
```
1. Monitore estatísticas de uso
2. Atualize materiais regularmente
3. Refine perfis baseado no feedback
4. Expanda bancos conforme necessário
```

## 📈 Comandos de Monitoramento

### **Estatísticas Completas**
```
Mostre as estatísticas completas do sistema incluindo todos os bancos vetoriais
```

### **Status por Examinador**
```
Liste todos os examinadores e indique quais têm banco próprio
```

### **Performance de Busca**
```
Faça uma busca sobre "contratos" e mostre de quais bancos vieram os resultados
```

---

**💡 Dica:** O sistema sempre consulta primeiro o banco específico do examinador (se existir) e depois complementa com o banco geral, garantindo máxima especialização nas respostas!
