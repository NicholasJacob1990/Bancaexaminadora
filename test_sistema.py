#!/usr/bin/env python3
"""
Script de teste para verificar o funcionamento do sistema web.
"""
import asyncio
import sys
from pathlib import Path

# Adicionar o diretório atual ao path para importar os módulos
sys.path.append(str(Path(__file__).parent))

from vector_db import VectorDatabase
from config_manager import ConfigManager

async def testar_sistema():
    """Testa os componentes principais do sistema."""
    
    print("🧪 TESTANDO SISTEMA WEB BANCA EXAMINADORA VIRTUAL\n")
    
    try:
        # Teste 1: Inicializar ConfigManager
        print("1️⃣ Testando ConfigManager...")
        config_manager = ConfigManager()
        await config_manager.inicializar()
        
        examinadores = await config_manager.listar_examinadores()
        print(f"   ✓ Examinadores encontrados: {examinadores}")
        
        if examinadores:
            primeiro_exam = await config_manager.carregar_examinador(examinadores[0])
            print(f"   ✓ Perfil carregado: {primeiro_exam.nome}")
        
        # Teste 2: Inicializar VectorDatabase
        print("\n2️⃣ Testando VectorDatabase...")
        vector_db = VectorDatabase()
        
        # Adicionar documento de teste
        doc_id = vector_db.adicionar_documento(
            titulo="Teste Princípios Constitucionais",
            conteudo="""
            A Constituição Federal de 1988 estabelece princípios fundamentais para o Estado brasileiro.
            
            O princípio da supremacia constitucional determina que todas as normas devem estar em conformidade com a Constituição.
            
            O princípio da legalidade, previsto no art. 5º, II, estabelece que ninguém será obrigado a fazer ou deixar de fazer alguma coisa senão em virtude de lei.
            
            O devido processo legal garante o contraditório e a ampla defesa em todos os processos.
            """,
            metadata={
                "tipo": "constitucional",
                "tags": ["direito", "constituição", "princípios"],
                "fonte": "teste"
            }
        )
        print(f"   ✓ Documento adicionado: {doc_id}")
        
        # Teste 3: Buscar documentos
        print("\n3️⃣ Testando busca vetorial...")
        resultados = vector_db.buscar_documentos("princípio da legalidade", n_results=3)
        print(f"   ✓ Documentos encontrados: {len(resultados)}")
        
        for i, doc in enumerate(resultados, 1):
            print(f"   📄 {i}. {doc['titulo']} (similaridade: {doc['similaridade']:.3f})")
        
        # Teste 4: Estatísticas
        print("\n4️⃣ Testando estatísticas...")
        stats = vector_db.obter_estatisticas()
        print(f"   ✓ Total de documentos: {stats['total_documentos']}")
        print(f"   ✓ Tipos de documento: {stats['tipos_documento']}")
        
        print("\n✅ TODOS OS TESTES PASSARAM!")
        print("\n🎯 O sistema está pronto para uso!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERRO NO TESTE: {e}")
        import traceback
        traceback.print_exc()
        return False

async def criar_documentos_exemplo():
    """Cria documentos de exemplo para testar o sistema."""
    
    print("\n📚 Criando documentos de exemplo...")
    
    # Criar diretório de materiais
    materiais_dir = Path("./data/materiais/documentos")
    materiais_dir.mkdir(parents=True, exist_ok=True)
    
    # Documento 1: Direito Constitucional
    doc1_content = """
# PRINCÍPIOS FUNDAMENTAIS DO DIREITO CONSTITUCIONAL

## 1. Supremacia da Constituição

A supremacia da Constituição é um princípio fundamental que estabelece a Constituição Federal como norma hierarquicamente superior a todas as demais normas do ordenamento jurídico.

### Características:
- Rigidez constitucional
- Controle de constitucionalidade
- Força normativa da Constituição

### Jurisprudência do STF:
O Supremo Tribunal Federal tem reafirmado constantemente o princípio da supremacia constitucional, especialmente em casos de conflito entre normas constitucionais e infraconstitucionais.

## 2. Princípio da Legalidade

Previsto no art. 5º, II da CF/88: "ninguém será obrigado a fazer ou deixar de fazer alguma coisa senão em virtude de lei".

### Aplicações:
- **Direito Administrativo**: A administração só pode fazer o que a lei permite
- **Direito Penal**: Nullum crimen, nulla poena sine lege
- **Direitos Fundamentais**: Liberdade como regra, restrição como exceção

## 3. Devido Processo Legal

Garantia fundamental prevista no art. 5º, LIV da CF/88.

### Desdobramentos:
- Contraditório e ampla defesa
- Juiz natural
- Motivação das decisões
- Razoável duração do processo
- Duplo grau de jurisdição
"""
    
    doc1_path = materiais_dir / "principios_constitucionais.md"
    with open(doc1_path, 'w', encoding='utf-8') as f:
        f.write(doc1_content)
    
    # Documento 2: Direito Civil
    doc2_content = """
# RESPONSABILIDADE CIVIL NO CÓDIGO CIVIL DE 2002

## 1. Conceito e Elementos

A responsabilidade civil é a obrigação de reparar o dano causado a outrem por ato próprio ou de terceiro, ou por fato de coisa ou animal sob sua guarda.

### Elementos da Responsabilidade Civil:
1. **Conduta** (ação ou omissão)
2. **Dano** (material ou moral)
3. **Nexo causal**
4. **Culpa** (na responsabilidade subjetiva)

## 2. Responsabilidade Objetiva vs Subjetiva

### Responsabilidade Subjetiva (Art. 186 CC)
- Regra geral
- Necessária comprovação de culpa
- Ônus da prova da vítima

### Responsabilidade Objetiva (Art. 927, parágrafo único)
- Exceção legal
- Independe de culpa
- Baseada no risco da atividade

## 3. Casos Práticos

### Acidente de Trânsito
- Aplicação da responsabilidade subjetiva
- Necessidade de prova da culpa
- Possibilidade de culpa concorrente

### Relações de Consumo
- Responsabilidade objetiva do fornecedor
- Inversão do ônus da prova
- Solidariedade na cadeia de consumo
"""
    
    doc2_path = materiais_dir / "responsabilidade_civil.md"
    with open(doc2_path, 'w', encoding='utf-8') as f:
        f.write(doc2_content)
    
    # Documento 3: Direito Penal
    doc3_content = """
# TEORIA GERAL DO CRIME

## 1. Conceito de Crime

Crime é todo fato típico, antijurídico e culpável.

### Elementos do Crime:
1. **Tipicidade** - adequação do fato à norma penal
2. **Antijuridicidade** - contrariedade ao direito
3. **Culpabilidade** - reprovabilidade da conduta

## 2. Princípios do Direito Penal

### Princípio da Legalidade (Art. 1º CP)
- Nullum crimen, nulla poena sine lege
- Reserva legal
- Taxatividade

### Princípio da Anterioridade
- Lei penal não retroage (salvo para beneficiar o réu)
- Tempus regit actum

### Princípio da Culpabilidade
- Não há crime sem culpa
- Responsabilidade penal subjetiva
- Presunção de inocência

## 3. Aplicação Prática

### Tipificação Penal
- Análise do tipo objetivo
- Análise do tipo subjetivo
- Excludentes de tipicidade

### Causas de Exclusão da Antijuridicidade
- Legítima defesa
- Estado de necessidade
- Estrito cumprimento do dever legal
- Exercício regular de direito
"""
    
    doc3_path = materiais_dir / "teoria_crime.md"
    with open(doc3_path, 'w', encoding='utf-8') as f:
        f.write(doc3_content)
    
    print(f"   ✓ Criados 3 documentos em {materiais_dir}")
    return True

if __name__ == "__main__":
    async def main():
        # Criar documentos de exemplo
        await criar_documentos_exemplo()
        
        # Executar testes
        sucesso = await testar_sistema()
        
        if sucesso:
            print("\n🚀 Sistema pronto para uso!")
                print("\nPara iniciar o sistema web:")
    print("   source venv/bin/activate && python iniciar_dashboard_rag.py")
        else:
            print("\n❌ Problemas encontrados. Verifique os logs acima.")
    
    asyncio.run(main())
