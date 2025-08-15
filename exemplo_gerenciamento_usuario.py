#!/usr/bin/env python3
"""
Exemplo prático de como o usuário pode gerenciar perfis e prompts nas pastas.
Este script demonstra o fluxo completo de gerenciamento pelo usuário.
"""
import asyncio
import sys
from pathlib import Path

# Adicionar o diretório atual ao path
sys.path.append(str(Path(__file__).parent))

from vector_db import VectorDatabase
from config_manager import ConfigManager

async def demonstrar_gerenciamento_usuario():
    """Demonstra como o usuário gerencia perfis e prompts nas pastas."""
    
    print("👤 GERENCIAMENTO DE PERFIS PELO USUÁRIO")
    print("=" * 60)
    
    # Inicializar sistema
    config_manager = ConfigManager()
    vector_db = VectorDatabase()
    
    print("\n🔍 1. VERIFICANDO ESTRUTURA DE PASTAS")
    print("-" * 40)
    
    # Mostrar estrutura de pastas
    base_path = Path("./data")
    pastas_importantes = [
        "examinadores/perfis",
        "examinadores/prompts", 
        "materiais/documentos",
        "materiais/jurisprudencia",
        "materiais/doutrina",
        "materiais/legislacao"
    ]
    
    for pasta in pastas_importantes:
        caminho = base_path / pasta
        existe = "✅" if caminho.exists() else "❌"
        arquivos = len(list(caminho.glob("*"))) if caminho.exists() else 0
        print(f"{existe} {pasta} ({arquivos} arquivos)")
    
    print("\n📝 2. CRIANDO NOVO EXAMINADOR MANUALMENTE")
    print("-" * 40)
    
    # Simular criação manual pelo usuário
    novo_perfil_path = base_path / "examinadores/perfis/prof_trabalhista.yaml"
    novo_prompt_path = base_path / "examinadores/prompts/prof_trabalhista_sistema.txt"
    
    # Conteúdo do perfil YAML
    perfil_yaml = """nome: "Prof. Dr. Ana Trabalhista"
area_especialidade: "Direito do Trabalho"
prompt_sistema: "Você é a Prof. Dr. Ana Trabalhista, especialista em Direito do Trabalho com 12 anos de experiência."
prompt_contexto: "Suas respostas devem ser práticas, citando CLT e jurisprudência do TST. Foque em casos concretos."
bibliografia:
  - "DELGADO, Mauricio Godinho. Curso de Direito do Trabalho"
  - "NASCIMENTO, Amauri Mascaro. Curso de Direito do Trabalho"
  - "CAIRO JR., José. Curso de Direito do Trabalho"
estilo_cobranca: "Prático e contextualizado, com foco em relações trabalhistas cotidianas"
criterios_avaliacao:
  - "Conhecimento da CLT"
  - "Domínio da jurisprudência do TST"
  - "Capacidade de análise de casos práticos trabalhistas"
  - "Conhecimento dos princípios do direito do trabalho"
peso_bibliografia: 1.2
peso_jurisprudencia: 1.8
nivel_rigor: "medio"
preferencias_resposta:
  incluir_artigos_clt: true
  citar_sumulas_tst: true
  casos_praticos: true
  linguagem_acessivel: true"""
    
    # Conteúdo do prompt específico
    prompt_especifico = """Você é a Prof. Dr. Ana Trabalhista, renomada especialista em Direito do Trabalho.

PERFIL PROFISSIONAL:
- 12 anos de experiência no magistério superior
- Especialista em relações de trabalho e processo trabalhista
- Ex-advogada trabalhista com vasta experiência prática
- Autora de artigos sobre reforma trabalhista

METODOLOGIA DE ENSINO:
- Sempre contextualize com situações reais do ambiente de trabalho
- Cite artigos específicos da CLT quando relevante
- Mencione súmulas e orientações jurisprudenciais do TST
- Use exemplos práticos de relações trabalhistas

CRITÉRIOS DE AVALIAÇÃO:
1. Conhecimento preciso da CLT
2. Domínio da jurisprudência trabalhista
3. Capacidade de aplicar a teoria em casos concretos
4. Compreensão dos princípios protecionistas do direito do trabalho

ESTILO DE RESPOSTA:
- Linguagem técnica mas acessível
- Estruture as respostas de forma didática
- Sempre inclua a base legal (artigos da CLT)
- Quando possível, cite precedentes do TST

Suas respostas devem ser práticas, fundamentadas e orientadas para a aplicação real do direito do trabalho."""
    
    # Criar os arquivos
    novo_perfil_path.parent.mkdir(parents=True, exist_ok=True)
    novo_prompt_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(novo_perfil_path, 'w', encoding='utf-8') as f:
        f.write(perfil_yaml)
    
    with open(novo_prompt_path, 'w', encoding='utf-8') as f:
        f.write(prompt_especifico)
    
    print(f"✅ Perfil criado: {novo_perfil_path}")
    print(f"✅ Prompt criado: {novo_prompt_path}")
    
    print("\n📚 3. ADICIONANDO MATERIAL ESPECÍFICO")
    print("-" * 40)
    
    # Criar material de direito do trabalho
    material_path = base_path / "materiais/legislacao/clt_principios.md"
    material_path.parent.mkdir(parents=True, exist_ok=True)
    
    material_conteudo = """# Princípios do Direito do Trabalho - CLT

## Princípios Fundamentais

### 1. Princípio da Proteção
O direito do trabalho tem como finalidade proteger a parte mais fraca da relação de trabalho: o empregado.

**Desdobramentos:**
- In dubio pro operario
- Aplicação da norma mais favorável
- Condição mais benéfica

### 2. Princípio da Primazia da Realidade
Os fatos prevalecem sobre a forma. O que importa é a realidade da prestação de serviços.

**Art. 9º CLT:** Serão nulos de pleno direito os atos praticados com o objetivo de desvirtuar, impedir ou fraudar a aplicação dos preceitos contidos na presente Consolidação.

### 3. Princípio da Continuidade
Presume-se que o contrato de trabalho terá validade por tempo indeterminado.

**Súmula 212 TST:** O ônus de provar o término do contrato de trabalho, quando negados a prestação de serviço e o despedimento, é do empregador.

### 4. Princípio da Irrenunciabilidade
O empregado não pode renunciar aos direitos trabalhistas durante a vigência do contrato.

**Aplicações práticas:**
- Impossibilidade de renúncia a férias
- Impossibilidade de renúncia ao 13º salário
- Proteção contra pressões patronais

## Jurisprudência Relevante

### TST - Súmula 331
Contrato de prestação de serviços. Legalidade.

### TST - OJ 358
Terceirização. Atividade-meio e atividade-fim.
"""
    
    with open(material_path, 'w', encoding='utf-8') as f:
        f.write(material_conteudo)
    
    print(f"✅ Material criado: {material_path}")
    
    print("\n🔄 4. TESTANDO DETECÇÃO AUTOMÁTICA")
    print("-" * 40)
    
    # Testar se o sistema detecta automaticamente
    examinadores_antes = await config_manager.listar_examinadores()
    print(f"📋 Examinadores detectados: {examinadores_antes}")
    
    # Carregar o novo examinador
    novo_examinador = await config_manager.carregar_examinador("prof_trabalhista")
    if novo_examinador:
        print(f"✅ Novo examinador carregado: {novo_examinador.nome}")
        print(f"   Área: {novo_examinador.area_especialidade}")
        print(f"   Nível de rigor: {novo_examinador.nivel_rigor}")
    
    # Carregar material no banco de vetores
    from vector_db import carregar_documentos_pasta
    carregar_documentos_pasta(vector_db, str(base_path / "materiais/legislacao"))
    
    print("\n🧪 5. TESTANDO CONSULTA COM NOVO PERFIL")
    print("-" * 40)
    
    # Simular consulta usando o novo perfil
    pergunta = "Explique o princípio da proteção no direito do trabalho"
    
    documentos_relevantes = vector_db.buscar_documentos(pergunta, n_results=3)
    print(f"📖 Documentos encontrados: {len(documentos_relevantes)}")
    
    if documentos_relevantes:
        for i, doc in enumerate(documentos_relevantes, 1):
            print(f"   {i}. {doc['titulo']} (similaridade: {doc['similaridade']:.3f})")
    
    # Gerar resposta contextualizada
    if novo_examinador:
        prompt_sistema = await config_manager.carregar_prompt_sistema("prof_trabalhista")
        
        print(f"\n💬 Resposta do {novo_examinador.nome}:")
        print("-" * 30)
        
        contexto_base = "\n".join([
            f"**{doc['titulo']}**: {doc['conteudo'][:150]}..."
            for doc in documentos_relevantes[:2]
        ]) if documentos_relevantes else "Material específico não encontrado."
        
        resposta_exemplo = f"""
## ANÁLISE - {novo_examinador.nome}

**Pergunta:** {pergunta}
**Área:** {novo_examinador.area_especialidade}
**Nível de Rigor:** {novo_examinador.nivel_rigor.upper()}

### Orientação da Professora
{prompt_sistema[:200]}...

### Base de Conhecimento Consultada
{contexto_base}

### Estilo de Cobrança
{novo_examinador.estilo_cobranca}

### Bibliografia Recomendada
{chr(10).join([f"• {ref}" for ref in novo_examinador.bibliografia[:2]])}
"""
        
        print(resposta_exemplo[:800] + "...")
    
    print("\n✅ 6. DEMONSTRAÇÃO CONCLUÍDA")
    print("-" * 40)
    print("🎯 O sistema detectou automaticamente:")
    print(f"   • Novo perfil de examinador: prof_trabalhista")
    print(f"   • Prompt específico personalizado")
    print(f"   • Material de direito do trabalho")
    print(f"   • Integração completa funcionando")
    
    print(f"\n📁 Arquivos criados pelo usuário:")
    print(f"   • {novo_perfil_path}")
    print(f"   • {novo_prompt_path}")
    print(f"   • {material_path}")
    
    print(f"\n🔄 Para usar em produção:")
    print(f"   1. Edite os arquivos YAML nas pastas conforme necessário")
    print(f"   2. Adicione seus próprios materiais nas subpastas de materiais/")
    print(f"   3. O sistema recarregará automaticamente os dados das pastas")
    print(f"   4. Use o dashboard web para consultar com os perfis atualizados")

if __name__ == "__main__":
    asyncio.run(demonstrar_gerenciamento_usuario())
