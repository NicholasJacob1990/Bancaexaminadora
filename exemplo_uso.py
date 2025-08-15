#!/usr/bin/env python3
"""
Exemplo prático de uso do sistema web Banca Examinadora Virtual.
Este script demonstra como utilizar as ferramentas disponíveis.
"""
import asyncio
import sys
from pathlib import Path

# Adicionar o diretório atual ao path
sys.path.append(str(Path(__file__).parent))

from vector_db import VectorDatabase, carregar_documentos_pasta
from config_manager import ConfigManager

async def exemplo_completo():
    """Demonstração completa do uso do sistema."""
    
    print("🎓 EXEMPLO DE USO - BANCA EXAMINADORA VIRTUAL\n")
    
    # Inicializar o sistema
    print("🚀 Inicializando sistema...")
    config_manager = ConfigManager()
    await config_manager.inicializar()
    
    vector_db = VectorDatabase()
    
    # Carregar documentos exemplo
    docs_path = Path("./data/materiais/documentos")
    if docs_path.exists():
        carregar_documentos_pasta(vector_db, str(docs_path))
    
    # 1. Listar examinadores disponíveis
    print("\n1️⃣ EXAMINADORES DISPONÍVEIS")
    print("=" * 50)
    examinadores_ids = await config_manager.listar_examinadores()
    
    for exam_id in examinadores_ids:
        config = await config_manager.carregar_examinador(exam_id)
        if config:
            print(f"📋 {exam_id}: {config.nome}")
            print(f"   Área: {config.area_especialidade}")
            print(f"   Estilo: {config.estilo_cobranca}")
            print(f"   Rigor: {config.nivel_rigor}")
            print()
    
    # 2. Estatísticas da base de conhecimento
    print("2️⃣ BASE DE CONHECIMENTO")
    print("=" * 50)
    stats = vector_db.obter_estatisticas()
    print(f"📊 Total de documentos: {stats['total_documentos']}")
    print(f"📚 Tipos de documento: {stats['tipos_documento']}")
    if stats['tags_mais_comuns']:
        print("🏷️  Tags mais comuns:")
        for tag, count in list(stats['tags_mais_comuns'].items())[:3]:
            print(f"   • {tag}: {count}")
    
    # 3. Consultas práticas com diferentes examinadores
    consultas_exemplo = [
        {
            "pergunta": "Explique o princípio da supremacia da Constituição e sua aplicação prática",
            "examinador": "prof_silva",
            "contexto": "Concurso para Procurador do Estado - questão de Direito Constitucional"
        },
        {
            "pergunta": "Como funciona a responsabilidade civil objetiva no Código Civil?",
            "examinador": "dra_santos", 
            "contexto": "Caso prático - acidente envolvendo atividade de risco"
        }
    ]
    
    print("\n3️⃣ CONSULTAS PRÁTICAS")
    print("=" * 50)
    
    for i, consulta in enumerate(consultas_exemplo, 1):
        print(f"\n🔍 CONSULTA {i}")
        print(f"Pergunta: {consulta['pergunta']}")
        print(f"Examinador: {consulta['examinador']}")
        print(f"Contexto: {consulta['contexto']}")
        print("-" * 50)
        
        # Simular consulta ao examinador
        config = await config_manager.carregar_examinador(consulta['examinador'])
        if not config:
            print(f"❌ Examinador {consulta['examinador']} não encontrado")
            continue
        
        # Buscar documentos relevantes
        documentos_relevantes = vector_db.buscar_documentos(consulta['pergunta'], n_results=3)
        
        print(f"👨‍🏫 Examinador: {config.nome}")
        print(f"📚 Documentos consultados: {len(documentos_relevantes)}")
        
        if documentos_relevantes:
            print("\n📖 Fontes consultadas:")
            for doc in documentos_relevantes[:2]:
                print(f"   • {doc['titulo']} (similaridade: {doc['similaridade']:.3f})")
        
        # Gerar resposta contextualizada
        contexto_base = "\n".join([
            f"**{doc['titulo']}**: {doc['conteudo'][:200]}..."
            for doc in documentos_relevantes[:2]
        ]) if documentos_relevantes else "Nenhum documento específico encontrado."
        
        resposta_contextualizada = f"""
## ANÁLISE DO EXAMINADOR: {config.nome}

**Pergunta:** {consulta['pergunta']}
**Contexto:** {consulta['contexto']}
**Área:** {config.area_especialidade}
**Nível de Rigor:** {config.nivel_rigor.upper()}

### Orientação do Examinador
{config.prompt_sistema}

### Base de Conhecimento Consultada
{contexto_base}

### Estilo de Cobrança
{config.estilo_cobranca}

### Bibliografia Recomendada
{chr(10).join([f"• {ref}" for ref in config.bibliografia[:3]])}
"""
        
        print(f"\n💬 Resposta contextualizada:")
        print(resposta_contextualizada[:600] + "...")
        print("\n" + "="*80)
    
    # 4. Busca direta na base de conhecimento
    print("\n4️⃣ BUSCA DIRETA NA BASE")
    print("=" * 50)
    
    termos_busca = ["legalidade", "responsabilidade civil", "devido processo"]
    
    for termo in termos_busca:
        print(f"\n🔎 Buscando: '{termo}'")
        resultados = vector_db.buscar_documentos(termo, n_results=2)
        
        if resultados:
            for doc in resultados:
                print(f"   📄 {doc['titulo']} (similaridade: {doc['similaridade']:.3f})")
                import json
                tags = json.loads(doc['metadata'].get('tags', '[]'))
                print(f"      Tags: {tags}")
        else:
            print("   ❌ Nenhum resultado encontrado")
    
    # 5. Estatísticas finais do sistema
    print("\n5️⃣ ESTATÍSTICAS FINAIS")
    print("=" * 50)
    stats_final = vector_db.obter_estatisticas()
    examinadores_final = await config_manager.listar_examinadores()
    
    print(f"📊 Total de documentos: {stats_final['total_documentos']}")
    print(f"👨‍🏫 Examinadores disponíveis: {len(examinadores_final)}")
    print(f"📚 Tipos de documento: {stats_final['tipos_documento']}")
    
    if stats_final['tags_mais_comuns']:
        print("🏷️  Tags mais comuns:")
        for tag, count in list(stats_final['tags_mais_comuns'].items())[:5]:
            print(f"   • {tag}: {count}")
    
    print("\n✅ DEMONSTRAÇÃO CONCLUÍDA!")
    print("\n🎯 O sistema está pronto para uso via dashboard web!")

async def exemplo_adicionar_examinador():
    """Exemplo de como adicionar um novo examinador."""
    
    print("\n➕ EXEMPLO: ADICIONANDO NOVO EXAMINADOR")
    print("=" * 50)
    
    from config_manager import ExaminadorConfig
    
    config_manager = ConfigManager()
    
    novo_examinador = ExaminadorConfig(
        nome="Prof. Dr. Carlos Pereira",
        area_especialidade="Direito Administrativo",
        prompt_sistema="Você é o Prof. Dr. Carlos Pereira, especialista em Direito Administrativo com foco em licitações e contratos administrativos.",
        prompt_contexto="Suas respostas devem ser práticas e detalhistas, com foco em procedimentos administrativos e jurisprudência dos tribunais superiores.",
        bibliografia=[
            "DI PIETRO, Maria Sylvia Zanella. Direito Administrativo",
            "MEIRELLES, Hely Lopes. Direito Administrativo Brasileiro",
            "CARVALHO FILHO, José dos Santos. Manual de Direito Administrativo"
        ],
        estilo_cobranca="Prático e detalhista, com foco em procedimentos administrativos",
        criterios_avaliacao=[
            "Conhecimento da Lei 8.666/93",
            "Domínio dos princípios administrativos",
            "Capacidade de análise de casos práticos",
            "Conhecimento de jurisprudência dos tribunais superiores"
        ],
        nivel_rigor="alto"
    )
    
    await config_manager.salvar_examinador("prof_pereira", novo_examinador)
    
    print("✅ Status: sucesso")
    print("📝 Mensagem: Prof. Dr. Carlos Pereira adicionado com sucesso")
    
    # Verificar se foi salvo
    examinadores = await config_manager.listar_examinadores()
    print(f"👨‍🏫 Total de examinadores agora: {len(examinadores)}")
    print(f"📋 Lista: {examinadores}")

if __name__ == "__main__":
    async def main():
        await exemplo_completo()
        await exemplo_adicionar_examinador()
        
        print("\n" + "="*80)
        print("🚀 Para usar o sistema em produção:")
            print("   1. Execute: source venv/bin/activate && python iniciar_dashboard_rag.py")
    print("   2. Acesse o dashboard web em http://localhost:5001")
    print("   3. Use o chat integrado com os examinadores")
        print("="*80)
    
    asyncio.run(main())
