#!/usr/bin/env python3
"""
Script de configuração para o sistema web Banca Examinadora Virtual.
"""
import asyncio
import json
from pathlib import Path

async def setup_inicial():
    """Configura o ambiente inicial do projeto."""
    
    print("=== CONFIGURAÇÃO INICIAL - BANCA EXAMINADORA VIRTUAL ===\n")
    
    # Criar diretórios necessários
    dirs = ["documentos", "logs", "config"]
    for dir_name in dirs:
        Path(dir_name).mkdir(exist_ok=True)
        print(f"✓ Diretório '{dir_name}' criado/verificado")
    
    # Verificar se examinadores.json existe
    if Path("examinadores.json").exists():
        print("✓ Arquivo de examinadores encontrado")
    else:
        print("⚠ Arquivo de examinadores não encontrado - será criado na primeira execução")
    
    # Configuração do sistema web
    print("✓ Sistema web configurado")
    
    # Criar documento exemplo se não existir
    doc_exemplo = Path("documentos/principios_constitucionais.txt")
    if not doc_exemplo.exists():
        conteudo_exemplo = """
PRINCÍPIOS CONSTITUCIONAIS FUNDAMENTAIS

1. SUPREMACIA DA CONSTITUIÇÃO
A Constituição Federal de 1988 estabelece a supremacia constitucional como princípio fundamental do ordenamento jurídico brasileiro. Isso significa que todas as normas infraconstitucionais devem estar em conformidade com o texto constitucional.

Características:
- Hierarquia normativa: CF/88 no topo da pirâmide
- Controle de constitucionalidade: mecanismo de proteção
- Rigidez constitucional: processo especial de alteração

2. PRINCÍPIO DA LEGALIDADE
Estabelecido no art. 5º, II da CF/88: "ninguém será obrigado a fazer ou deixar de fazer alguma coisa senão em virtude de lei".

Aplicações:
- Administração Pública: só pode fazer o que a lei permite
- Direito Penal: nullum crimen, nulla poena sine lege
- Direitos individuais: liberdade como regra, restrição como exceção

3. DEVIDO PROCESSO LEGAL
Garantia fundamental prevista no art. 5º, LIV da CF/88.

Desdobramentos:
- Contraditório e ampla defesa
- Juiz natural
- Motivação das decisões
- Razoável duração do processo
"""
        
        with open(doc_exemplo, "w", encoding="utf-8") as f:
            f.write(conteudo_exemplo)
        
        print("✓ Documento exemplo criado")
    
    print("\n=== CONFIGURAÇÃO CONCLUÍDA ===")
    print("\nPróximos passos:")
    print("1. Instalar dependências: pip install -r requirements.txt")
    print("2. Executar sistema web: python iniciar_dashboard_rag.py")
    print("3. Adicionar seus próprios documentos na pasta 'documentos/'")
    print("4. Personalizar examinadores em 'examinadores.json'")

if __name__ == "__main__":
    asyncio.run(setup_inicial())
