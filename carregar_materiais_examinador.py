#!/usr/bin/env python3
"""
Script genérico para carregar materiais específicos de qualquer examinador
Uso: python3 carregar_materiais_examinador.py [examinador_id] [pasta_opcional]
"""

import asyncio
import sys
import os
from pathlib import Path
from vector_db import MultiVectorManager
from config_manager import ConfigManager
import uuid

async def carregar_materiais_examinador(examinador_id: str, pasta_especifica: str = None):
    """Carrega todos os materiais específicos de um examinador"""
    
    print(f"🚀 Iniciando carregamento de materiais para: {examinador_id}")
    
    # Inicializar gerenciadores
    config_manager = ConfigManager()
    vector_manager = MultiVectorManager()
    
    # Determinar caminho dos materiais
    if pasta_especifica:
        base_path = Path(pasta_especifica)
        print(f"📁 Usando pasta específica: {base_path}")
    else:
        base_path = Path(f"data/examinadores/materiais/{examinador_id}")
        print(f"📁 Usando pasta padrão: {base_path}")
    
    # Verificar se a pasta existe
    if not base_path.exists():
        print(f"❌ Pasta não encontrada: {base_path}")
        print(f"💡 Dica: Crie a pasta ou forneça um caminho válido")
        return 0
    
    # Verificar se o perfil do examinador existe
    try:
        perfil = await config_manager.carregar_examinador(examinador_id)
        print(f"✅ Perfil encontrado: {perfil.nome}")
    except:
        print(f"⚠️  Perfil não encontrado para {examinador_id}")
        print(f"💡 O sistema criará o banco mesmo sem perfil")
    
    # Criar banco vetorial específico se não existir
    print(f"📊 Criando/verificando banco vetorial específico...")
    vector_manager.get_examiner_db(examinador_id, criar_se_nao_existe=True)
    
    # Categorias de materiais (busca automática)
    categorias_encontradas = []
    for item in base_path.iterdir():
        if item.is_dir():
            categorias_encontradas.append(item.name)
    
    if not categorias_encontradas:
        # Se não há subpastas, trata a pasta como categoria única
        categorias_encontradas = [base_path.name]
        base_path = base_path.parent
    
    print(f"📂 Categorias encontradas: {', '.join(categorias_encontradas)}")
    
    total_documentos = 0
    
    for categoria in categorias_encontradas:
        categoria_path = base_path / categoria
        
        if not categoria_path.exists():
            continue
            
        print(f"\n📁 Processando categoria: {categoria}")
        
        # Processar todos os arquivos da categoria
        arquivos_processados = 0
        for arquivo in categoria_path.glob("*"):
            if arquivo.is_file() and arquivo.suffix in ['.txt', '.md', '.pdf', '.docx']:
                try:
                    print(f"   📄 Carregando: {arquivo.name}")
                    
                    # Ler conteúdo do arquivo
                    if arquivo.suffix == '.txt' or arquivo.suffix == '.md':
                        with open(arquivo, 'r', encoding='utf-8') as f:
                            conteudo = f.read()
                    else:
                        # Para PDFs e DOCXs, usar placeholder (pode ser expandido)
                        conteudo = f"[Arquivo {arquivo.suffix}: {arquivo.name}]\n\nConteúdo a ser extraído automaticamente."
                        print(f"   ⚠️  Tipo {arquivo.suffix} - implementar extração de texto")
                    
                    # Preparar metadados
                    metadados = {
                        "examinador": examinador_id,
                        "categoria": categoria,
                        "fonte": arquivo.stem,
                        "arquivo": str(arquivo),
                        "tipo": "material_especifico",
                        "extensao": arquivo.suffix
                    }
                    
                    # Criar documento vetorizado
                    from vector_db import DocumentoVetor
                    documento = DocumentoVetor(
                        id=str(uuid.uuid4()),
                        titulo=f"{categoria.title()}: {arquivo.stem}",
                        conteudo=conteudo,
                        metadata=metadados
                    )
                    
                    # Adicionar ao banco específico
                    sucesso = vector_manager.adicionar_documento_examiner(
                        examinador_id=examinador_id,
                        documento=documento
                    )
                    
                    if sucesso:
                        total_documentos += 1
                        arquivos_processados += 1
                        print(f"   ✅ Adicionado com sucesso!")
                    else:
                        print(f"   ❌ Falha ao adicionar")
                    
                except Exception as e:
                    print(f"   ❌ Erro ao processar {arquivo.name}: {str(e)}")
        
        print(f"   📊 {arquivos_processados} arquivos processados em {categoria}")
    
    # Mostrar estatísticas finais
    print(f"\n📊 Carregamento concluído!")
    print(f"   📚 Total de documentos carregados: {total_documentos}")
    print(f"   🎯 Examinador: {examinador_id}")
    
    # Obter estatísticas do banco específico
    examiner_db = vector_manager.get_examiner_db(examinador_id, criar_se_nao_existe=False)
    if examiner_db:
        stats = examiner_db.obter_estatisticas()
        print(f"   🎯 Documentos no banco específico: {stats.get('total_documentos', 0)}")
        print(f"   📁 Coleção: {stats.get('collection_name', 'N/A')}")
    
    # Teste de busca se há documentos
    if total_documentos > 0:
        print(f"\n🔍 Testando busca no banco específico...")
        resultados = vector_manager.buscar_multi_database(
            query="teste busca materiais",
            examinador_id=examinador_id,
            limite=3,
            usar_geral=False
        )
        
        print(f"   📋 Encontrados {len(resultados)} resultados:")
        for i, resultado in enumerate(resultados, 1):
            fonte = resultado.get('metadata', {}).get('fonte', 'Documento')
            score = resultado.get('score', 0)
            print(f"   {i}. {fonte} (score: {score:.2f})")
    
    return total_documentos

def listar_examinadores_disponiveis():
    """Lista todos os examinadores que têm pastas de materiais"""
    materiais_path = Path("data/examinadores/materiais")
    
    if not materiais_path.exists():
        print("❌ Pasta de materiais não encontrada")
        return []
    
    examinadores = []
    for pasta in materiais_path.iterdir():
        if pasta.is_dir():
            examinadores.append(pasta.name)
    
    return examinadores

def mostrar_ajuda():
    """Mostra instruções de uso do script"""
    print("""
🎓 CARREGADOR GENÉRICO DE MATERIAIS - SISTEMA WEB BANCA EXAMINADORA

📋 USO:
    python3 carregar_materiais_examinador.py [examinador_id] [pasta_opcional]

📝 EXEMPLOS:
    # Carregar materiais da pasta padrão
    python3 carregar_materiais_examinador.py dra_juliana
    
    # Carregar de pasta específica
    python3 carregar_materiais_examinador.py prof_silva /caminho/para/materiais
    
    # Listar examinadores disponíveis
    python3 carregar_materiais_examinador.py --list

📁 ESTRUTURA ESPERADA:
    data/examinadores/materiais/[examinador_id]/
    ├── legislacao/
    ├── jurisprudencia/
    ├── doutrina/
    └── casos_praticos/

🎯 TIPOS DE ARQUIVO SUPORTADOS:
    ✅ .txt - Texto simples
    ✅ .md  - Markdown
    ⚠️  .pdf - Placeholder (implementar extração)
    ⚠️  .docx - Placeholder (implementar extração)

💡 DICAS:
    • Organize materiais em subpastas por categoria
    • Use nomes descritivos para os arquivos
    • O sistema detecta categorias automaticamente
    • Materiais são associados ao examinador pela pasta
    """)

async def main():
    """Função principal do script"""
    
    print("=" * 70)
    print("🎓 CARREGADOR GENÉRICO DE MATERIAIS - BANCA EXAMINADORA")
    print("=" * 70)
    
    # Verificar argumentos
    if len(sys.argv) < 2:
        mostrar_ajuda()
        return
    
    comando = sys.argv[1]
    
    # Comando para listar examinadores
    if comando in ['--list', '-l', 'list']:
        print("\n📋 EXAMINADORES COM MATERIAIS DISPONÍVEIS:")
        examinadores = listar_examinadores_disponiveis()
        if examinadores:
            for i, examinador in enumerate(examinadores, 1):
                print(f"   {i}. {examinador}")
        else:
            print("   (Nenhum examinador encontrado)")
        return
    
    # Comando de ajuda
    if comando in ['--help', '-h', 'help']:
        mostrar_ajuda()
        return
    
    # Carregar materiais
    examinador_id = comando
    pasta_especifica = sys.argv[2] if len(sys.argv) > 2 else None
    
    print(f"\n🎯 EXAMINADOR: {examinador_id}")
    if pasta_especifica:
        print(f"📁 PASTA: {pasta_especifica}")
    
    # Executar carregamento
    total = await carregar_materiais_examinador(examinador_id, pasta_especifica)
    
    print("\n" + "=" * 70)
    if total > 0:
        print("✅ CARREGAMENTO CONCLUÍDO COM SUCESSO!")
        print(f"📚 {total} documentos carregados para {examinador_id}")
        print("\n💡 PRÓXIMOS PASSOS:")
        print(f"   1. Teste via Claude Desktop: 'consulte o {examinador_id} sobre [tema]'")
        print(f"   2. Adicione mais materiais na pasta do examinador")
        print(f"   3. Use o dashboard web para gerenciar materiais")
    else:
        print("⚠️  NENHUM DOCUMENTO FOI CARREGADO")
        print("\n💡 VERIFIQUE:")
        print("   1. Se a pasta existe e contém arquivos")
        print("   2. Se os arquivos são .txt ou .md")
        print("   3. Se há permissões de leitura")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
