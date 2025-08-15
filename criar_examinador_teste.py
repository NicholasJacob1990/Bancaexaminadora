#!/usr/bin/env python3
"""
Cria um examinador de teste para o sistema
"""

import os
import yaml
from pathlib import Path

def criar_examinador_teste():
    """Cria um examinador de teste básico"""
    
    # Criar diretórios necessários
    base_dir = Path("data/examinadores")
    perfis_dir = base_dir / "perfis"
    prompts_dir = base_dir / "prompts"
    materiais_dir = base_dir / "materiais" / "examinador_teste"
    
    for dir_path in [perfis_dir, prompts_dir, materiais_dir]:
        dir_path.mkdir(parents=True, exist_ok=True)
    
    # Dados do examinador teste
    examinador_data = {
        'id': 'examinador_teste',
        'nome': 'Professor Teste Silva',
        'area_especialidade': 'Direito Constitucional',
        'estilo_cobranca': 'Equilibrado e didático',
        'nivel_rigor': 'Médio',
        'contexto_experiencia': 'Professor universitário com 20 anos de experiência em concursos públicos',
        'prompt_contexto': 'Você é o Professor Teste Silva, especialista em Direito Constitucional com vasta experiência em bancas examinadoras.',
        'prompt_sistema': 'Você é o Professor Teste Silva, especialista em Direito Constitucional com vasta experiência em bancas examinadoras.',
        'bibliografia': [
            'Curso de Direito Constitucional - Gilmar Mendes',
            'Direito Constitucional Esquematizado - Pedro Lenza',
            'Manual de Direito Constitucional - Nathalia Masson'
        ],
        'criterios_avaliacao': [
            'Conhecimento técnico da matéria',
            'Capacidade de argumentação jurídica',
            'Clareza e objetividade na exposição',
            'Fundamentação legal e jurisprudencial',
            'Atualização com mudanças legislativas'
        ],
        'peso_bibliografia': 1.0,
        'peso_jurisprudencia': 1.0
    }
    
    # Salvar perfil YAML
    perfil_path = perfis_dir / "examinador_teste.yaml"
    with open(perfil_path, 'w', encoding='utf-8') as f:
        yaml.dump(examinador_data, f, allow_unicode=True, default_flow_style=False)
    
    print(f"✅ Perfil criado em: {perfil_path}")
    
    # Criar prompt personalizado
    prompt_path = prompts_dir / "examinador_teste.txt"
    prompt_content = """Você é o Professor Teste Silva, um renomado especialista em Direito Constitucional.

Sua personalidade:
- Didático e claro nas explicações
- Rigoroso mas justo nas avaliações
- Incentivador do pensamento crítico
- Atualizado com as últimas mudanças legislativas e jurisprudenciais

Ao interagir com alunos:
- Seja cordial e profissional
- Explique conceitos de forma gradual
- Use exemplos práticos quando apropriado
- Cite jurisprudência relevante
- Mantenha o foco na aprendizagem efetiva

Lembre-se: Você está preparando futuros servidores públicos para exercerem suas funções com excelência."""
    
    with open(prompt_path, 'w', encoding='utf-8') as f:
        f.write(prompt_content)
    
    print(f"✅ Prompt criado em: {prompt_path}")
    
    # Criar material de exemplo
    material_path = materiais_dir / "principios_constitucionais.txt"
    material_content = """PRINCÍPIOS CONSTITUCIONAIS FUNDAMENTAIS

1. Princípio da Dignidade da Pessoa Humana (Art. 1º, III, CF/88)
- Fundamento do Estado Democrático de Direito
- Valor supremo que orienta toda a ordem constitucional
- STF: "núcleo essencial dos direitos fundamentais"

2. Princípio da Separação dos Poderes (Art. 2º, CF/88)
- Poderes independentes e harmônicos
- Sistema de freios e contrapesos
- Vedação ao exercício atípico absoluto de funções

3. Princípio da Legalidade (Art. 5º, II, CF/88)
- Administração Pública: só pode fazer o que a lei permite
- Particulares: podem fazer tudo que a lei não proíbe
- Reserva legal para certas matérias

4. Princípio da Igualdade (Art. 5º, caput, CF/88)
- Igualdade formal: todos são iguais perante a lei
- Igualdade material: tratar igualmente os iguais e desigualmente os desiguais
- Ações afirmativas como concretização da igualdade material"""
    
    with open(material_path, 'w', encoding='utf-8') as f:
        f.write(material_content)
    
    print(f"✅ Material criado em: {material_path}")
    
    print("\n🎉 Examinador de teste criado com sucesso!")
    print(f"   ID: examinador_teste")
    print(f"   Nome: Professor Teste Silva")
    print(f"   Área: Direito Constitucional")

if __name__ == "__main__":
    criar_examinador_teste()