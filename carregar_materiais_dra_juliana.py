#!/usr/bin/env python3
"""
Script para carregar materiais específicos da Dra. Juliana no banco vetorial
Demonstra como associar materiais a um examinador específico
"""

import asyncio
import os
from pathlib import Path
from vector_db import MultiVectorManager
from config_manager import ConfigManager

async def carregar_materiais_dra_juliana():
    """Carrega todos os materiais específicos da Dra. Juliana"""
    
    print("🚀 Iniciando carregamento de materiais específicos da Dra. Juliana...")
    
    # Inicializar gerenciadores
    config_manager = ConfigManager()
    vector_manager = MultiVectorManager()
    
    # Caminho base dos materiais da Dra. Juliana
    base_path = Path("data/examinadores/materiais/dra_juliana")
    examinador_id = "dra_juliana"
    
    # Verificar se a pasta existe
    if not base_path.exists():
        print(f"❌ Pasta não encontrada: {base_path}")
        return
    
    # Criar banco vetorial específico se não existir
    print(f"📊 Criando/verificando banco vetorial específico para {examinador_id}...")
    vector_manager.get_examiner_db(examinador_id, criar_se_nao_existe=True)
    
    # Categorias de materiais
    categorias = ["legislacao", "jurisprudencia", "doutrina", "casos_praticos"]
    
    total_documentos = 0
    
    for categoria in categorias:
        categoria_path = base_path / categoria
        
        if not categoria_path.exists():
            print(f"⚠️  Categoria não encontrada: {categoria}")
            continue
            
        print(f"\n📁 Processando categoria: {categoria}")
        
        # Processar todos os arquivos da categoria
        for arquivo in categoria_path.glob("*.txt"):
            try:
                print(f"   📄 Carregando: {arquivo.name}")
                
                # Ler conteúdo do arquivo
                with open(arquivo, 'r', encoding='utf-8') as f:
                    conteudo = f.read()
                
                # Preparar metadados
                metadados = {
                    "examinador": examinador_id,
                    "categoria": categoria,
                    "fonte": arquivo.stem,
                    "arquivo": str(arquivo),
                    "tipo": "material_especifico"
                }
                
                # Criar documento vetorizado
                from vector_db import DocumentoVetor
                import uuid
                documento = DocumentoVetor(
                    id=str(uuid.uuid4()),
                    titulo=f"{categoria.title()}: {arquivo.stem}",
                    conteudo=conteudo,
                    metadata=metadados
                )
                
                # Adicionar ao banco específico
                vector_manager.adicionar_documento_examiner(
                    examinador_id=examinador_id,
                    documento=documento
                )
                
                total_documentos += 1
                print(f"   ✅ Adicionado com sucesso!")
                
            except Exception as e:
                print(f"   ❌ Erro ao processar {arquivo.name}: {str(e)}")
    
    # Mostrar estatísticas finais
    print(f"\n📊 Carregamento concluído!")
    print(f"   📚 Total de documentos carregados: {total_documentos}")
    
    # Obter estatísticas do banco específico
    examiner_db = vector_manager.get_examiner_db(examinador_id, criar_se_nao_existe=False)
    if examiner_db:
        stats = examiner_db.obter_estatisticas()
        print(f"   🎯 Documentos no banco específico: {stats.get('total_documentos', 0)}")
        print(f"   📁 Coleção: {stats.get('collection_name', 'N/A')}")
    
    # Teste de busca
    print(f"\n🔍 Testando busca no banco específico...")
    resultados = vector_manager.buscar_multi_database(
        query="aposentadoria servidor público",
        examinador_id=examinador_id,
        limite=3,
        usar_geral=False  # Buscar apenas no banco específico
    )
    
    print(f"   📋 Encontrados {len(resultados)} resultados:")
    for i, resultado in enumerate(resultados, 1):
        print(f"   {i}. {resultado.get('metadados', {}).get('fonte', 'Documento')} "
              f"(score: {resultado.get('score', 0):.2f})")

async def testar_consulta_com_materiais():
    """Testa uma consulta usando os materiais específicos carregados"""
    
    print("\n🎯 Testando consulta com materiais específicos...")
    
    # Simular uma consulta (normalmente seria via dashboard web)
    print("Consulta simulada via dashboard web")
    
    try:
        resultado = await consultar_examinador(
            pergunta="Como funciona a aposentadoria de militares estaduais em São Paulo?",
            examinador_id="dra_juliana",
            contexto_adicional="Considere as peculiaridades da PMESP"
        )
        
        print("✅ Consulta realizada com sucesso!")
        print("📄 Resultado (primeiras 500 caracteres):")
        print(resultado[:500] + "..." if len(resultado) > 500 else resultado)
        
    except Exception as e:
        print(f"❌ Erro na consulta: {str(e)}")

if __name__ == "__main__":
    print("=" * 60)
    print("🎓 CARREGADOR DE MATERIAIS ESPECÍFICOS - DRA. JULIANA")
    print("=" * 60)
    
    # Executar carregamento
    asyncio.run(carregar_materiais_dra_juliana())
    
    # Executar teste de consulta
    asyncio.run(testar_consulta_com_materiais())
    
    print("\n" + "=" * 60)
    print("✅ PROCESSO CONCLUÍDO!")
    print("=" * 60)
    print("\n💡 PRÓXIMOS PASSOS:")
    print("1. Execute: python3 carregar_materiais_dra_juliana.py")
    print("2. Teste via Claude Desktop: 'consulte a dra_juliana sobre aposentadoria militar'")
    print("3. Adicione mais materiais na pasta: data/examinadores/materiais/dra_juliana/")
    print("4. Use o dashboard web para carregar materiais")
