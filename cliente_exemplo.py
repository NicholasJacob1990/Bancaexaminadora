#!/usr/bin/env python3
"""
Cliente de exemplo para testar o sistema web da Banca Examinadora Virtual.
"""
import asyncio
import json
from pathlib import Path

async def exemplo_uso():
    """Demonstra como usar o sistema web."""
    
    print("=== BANCA EXAMINADORA VIRTUAL - EXEMPLO DE USO ===\n")
    
    # Simular consultas (normalmente seria feito via dashboard web)
    exemplos_consultas = [
        {
            "pergunta": "Qual é o princípio da supremacia da Constituição?",
            "examinador_id": "prof_silva",
            "contexto": "Concurso para Procurador do Estado"
        },
        {
            "pergunta": "Como funciona a responsabilidade civil objetiva?",
            "examinador_id": "dra_santos", 
            "contexto": "Caso prático de acidente de trânsito"
        },
        {
            "pergunta": "Explique o princípio da legalidade no Direito Penal",
            "examinador_id": "prof_oliveira",
            "contexto": "Análise de tipificação penal"
        }
    ]
    
    for i, consulta in enumerate(exemplos_consultas, 1):
        print(f"--- CONSULTA {i} ---")
        print(f"Pergunta: {consulta['pergunta']}")
        print(f"Examinador: {consulta['examinador_id']}")
        print(f"Contexto: {consulta['contexto']}")
        print("\n[Resposta seria processada pelo sistema web]\n")

def criar_documento_exemplo():
    """Cria um documento de exemplo para a base de conhecimento."""
    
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
    
    # Criar diretório para documentos se não existir
    docs_dir = Path("documentos")
    docs_dir.mkdir(exist_ok=True)
    
    # Salvar documento exemplo
    doc_path = docs_dir / "principios_constitucionais.txt"
    with open(doc_path, 'w', encoding='utf-8') as f:
        f.write(conteudo_exemplo)
    
    print(f"Documento exemplo criado: {doc_path}")

if __name__ == "__main__":
    print("Criando estrutura de exemplo...")
    criar_documento_exemplo()
    
    print("\nExecutando exemplo de uso...")
    asyncio.run(exemplo_uso())
