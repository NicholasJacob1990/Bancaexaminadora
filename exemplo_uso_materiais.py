#!/usr/bin/env python3
"""
Script de exemplo mostrando como usar o carregador genérico de materiais
para diferentes examinadores
"""

import asyncio
import os
from pathlib import Path
from carregar_materiais_examinador import carregar_materiais_examinador

async def criar_exemplos_materiais():
    """Cria exemplos de materiais para diferentes examinadores"""
    
    print("🎯 Criando exemplos de materiais para diferentes examinadores...")
    
    # Exemplo 1: Prof. Silva - Direito Civil
    prof_silva_path = Path("data/examinadores/materiais/prof_silva")
    prof_silva_path.mkdir(parents=True, exist_ok=True)
    
    # Criar subpastas
    (prof_silva_path / "legislacao").mkdir(exist_ok=True)
    (prof_silva_path / "jurisprudencia").mkdir(exist_ok=True)
    (prof_silva_path / "doutrina").mkdir(exist_ok=True)
    
    # Material de legislação civil
    with open(prof_silva_path / "legislacao" / "codigo_civil_contratos.txt", "w", encoding="utf-8") as f:
        f.write("""CÓDIGO CIVIL BRASILEIRO - CONTRATOS
Lei nº 10.406, de 10 de janeiro de 2002

TÍTULO VI - DAS MODALIDADES DAS OBRIGAÇÕES

Art. 421. A liberdade contratual será exercida nos limites da função social do contrato.

Art. 422. Os contratantes são obrigados a guardar, assim na conclusão do contrato, como em sua execução, os princípios de probidade e boa-fé.

Art. 423. Quando houver no contrato de adesão cláusulas ambíguas ou contraditórias, dever-se-á adotar a interpretação mais favorável ao aderente.

TÍTULO VII - DOS CONTRATOS EM GERAL

Art. 481. Pelo contrato de compra e venda, um dos contratantes se obriga a transferir o domínio de certa coisa, e o outro, a pagar-lhe certo preço em dinheiro.

Art. 482. A compra e venda, quando pura, considerar-se-á obrigatória e perfeita, desde que as partes acordarem no objeto e no preço.

Art. 483. A tradição do bem vendido na venda de bem móvel e a transcrição do título na venda de bem imóvel são requisitos indispensáveis para a transferência da propriedade.
""")
    
    # Material de jurisprudência civil
    with open(prof_silva_path / "jurisprudencia" / "stj_contratos.txt", "w", encoding="utf-8") as f:
        f.write("""SUPERIOR TRIBUNAL DE JUSTIÇA - CONTRATOS

REsp 1.234.567/SP - Rel. Min. Nancy Andrighi
EMENTA: CIVIL. CONTRATO. BOA-FÉ OBJETIVA. FUNÇÃO SOCIAL.

1. A boa-fé objetiva impõe deveres de conduta aos contratantes, mesmo na fase pré-contratual.
2. A função social do contrato limita a autonomia da vontade das partes.
3. Precedentes: REsp 803.481, REsp 1.051.065.

REsp 987.654/RJ - Rel. Min. Luis Felipe Salomão  
EMENTA: CONSUMIDOR. CONTRATO DE ADESÃO. CLÁUSULA ABUSIVA.

1. Cláusulas contratuais ambíguas devem ser interpretadas favoravelmente ao consumidor.
2. É abusiva a cláusula que estabelece vantagem excessiva para o fornecedor.
3. Aplicação do CDC aos contratos de adesão.
""")
    
    # Exemplo 2: Prof. Tributário - Direito Tributário
    prof_tributario_path = Path("data/examinadores/materiais/prof_tributario")
    prof_tributario_path.mkdir(parents=True, exist_ok=True)
    
    # Criar subpastas
    (prof_tributario_path / "legislacao").mkdir(exist_ok=True)
    (prof_tributario_path / "jurisprudencia").mkdir(exist_ok=True)
    
    # Material de legislação tributária
    with open(prof_tributario_path / "legislacao" / "ctn_principios.txt", "w", encoding="utf-8") as f:
        f.write("""CÓDIGO TRIBUTÁRIO NACIONAL
Lei nº 5.172, de 25 de outubro de 1966

TÍTULO I - SISTEMA TRIBUTÁRIO NACIONAL

Art. 1º Esta Lei regula, com fundamento na Emenda Constitucional nº 18, de 1º de dezembro de 1965, o sistema tributário nacional e estabelece as normas gerais de direito tributário aplicáveis à União, Estados e Municípios.

Art. 2º O sistema tributário nacional é regido pelo disposto na Emenda Constitucional nº 18, de 1º de dezembro de 1965, em leis complementares, em resoluções do Senado Federal e, nos limites das respectivas competências, em leis federais, nas Constituições e em leis estaduais, e em leis municipais.

Art. 3º Tributo é toda prestação pecuniária compulsória, em moeda ou cujo valor nela se possa exprimir, que não constitua sanção de ato ilícito, instituída em lei e cobrada mediante atividade administrativa plenamente vinculada.

TÍTULO II - COMPETÊNCIA TRIBUTÁRIA

Art. 6º A atribuição constitucional de competência tributária compreende a competência legislativa plena, ressalvadas as limitações contidas na Constituição Federal, nas Constituições dos Estados e nas Leis Orgânicas dos Municípios, e observado o disposto nesta Lei.
""")
    
    print("✅ Exemplos de materiais criados!")
    return ["prof_silva", "prof_tributario"]

async def demonstrar_uso_generico():
    """Demonstra o uso do script genérico com diferentes examinadores"""
    
    print("\n" + "="*70)
    print("🎓 DEMONSTRAÇÃO DO SCRIPT GENÉRICO DE MATERIAIS")
    print("="*70)
    
    # Criar exemplos de materiais
    examinadores = await criar_exemplos_materiais()
    
    # Carregar materiais para cada examinador
    for examinador_id in examinadores:
        print(f"\n{'='*50}")
        print(f"📚 CARREGANDO MATERIAIS PARA: {examinador_id.upper()}")
        print(f"{'='*50}")
        
        total = await carregar_materiais_examinador(examinador_id)
        
        if total > 0:
            print(f"✅ {total} documentos carregados para {examinador_id}")
        else:
            print(f"⚠️  Nenhum documento carregado para {examinador_id}")
    
    print(f"\n{'='*70}")
    print("🎯 DEMONSTRAÇÃO CONCLUÍDA!")
    print("="*70)
    
    print("\n💡 AGORA VOCÊ PODE TESTAR VIA CLAUDE DESKTOP:")
    print("   • 'consulte o prof_silva sobre contratos'")
    print("   • 'consulte o prof_tributario sobre competência tributária'")
    print("   • 'consulte a dra_juliana sobre aposentadoria'")
    
    print("\n🔧 COMANDOS DO SCRIPT GENÉRICO:")
    print("   • python3 carregar_materiais_examinador.py --list")
    print("   • python3 carregar_materiais_examinador.py [examinador_id]")
    print("   • python3 carregar_materiais_examinador.py [examinador_id] [pasta]")

if __name__ == "__main__":
    asyncio.run(demonstrar_uso_generico())
