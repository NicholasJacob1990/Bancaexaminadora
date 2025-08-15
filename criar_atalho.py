#!/usr/bin/env python3
"""
Cria um atalho na área de trabalho para o Sistema de Examinadores
"""

import os
from pathlib import Path

def criar_atalho_macos():
    """Cria um atalho no macOS"""
    projeto_dir = Path(__file__).parent.absolute()
    desktop = Path.home() / "Desktop"
    
    # Conteúdo do script de atalho
    script_content = f'''#!/bin/bash
cd "{projeto_dir}"

# Ativar ambiente virtual se existir
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✅ Ambiente virtual ativado"
fi

python3 iniciar_sistema.py
'''
    
    # Criar arquivo de atalho
    atalho_path = desktop / "Sistema_Examinadores.command"
    
    with open(atalho_path, 'w') as f:
        f.write(script_content)
    
    # Tornar executável
    os.chmod(atalho_path, 0o755)
    
    print(f"✅ Atalho criado: {atalho_path}")
    print("💡 Clique duas vezes no ícone 'Sistema_Examinadores.command' na área de trabalho")
    
    return atalho_path

def criar_atalho_alias():
    """Cria um alias no terminal"""
    projeto_dir = Path(__file__).parent.absolute()
    
    # Conteúdo do alias
    alias_content = f'''
# Sistema de Examinadores Virtuais
alias examinadores="cd '{projeto_dir}' && python3 iniciar_sistema.py"
alias examinadores-status="cd '{projeto_dir}' && python3 iniciar_sistema.py --status"
'''
    
    # Adicionar ao .zshrc (macOS padrão)
    zshrc_path = Path.home() / ".zshrc"
    
    try:
        # Verificar se já existe
        if zshrc_path.exists():
            with open(zshrc_path, 'r') as f:
                content = f.read()
                if "Sistema de Examinadores Virtuais" in content:
                    print("✅ Alias já existe no .zshrc")
                    return
        
        # Adicionar alias
        with open(zshrc_path, 'a') as f:
            f.write(alias_content)
        
        print("✅ Alias adicionado ao .zshrc")
        print("💡 Execute 'source ~/.zshrc' ou abra um novo terminal")
        print("🚀 Use: 'examinadores' para iniciar o sistema")
        print("📊 Use: 'examinadores-status' para ver o status")
        
    except Exception as e:
        print(f"⚠️ Erro ao criar alias: {e}")

if __name__ == "__main__":
    print("🔗 Criando Atalhos para o Sistema de Examinadores")
    print("=" * 50)
    
    # Criar atalho na área de trabalho
    criar_atalho_macos()
    print()
    
    # Criar alias no terminal
    criar_atalho_alias()
    print()
    
    print("=" * 50)
    print("✨ FORMAS DE ACESSAR O SISTEMA:")
    print("1. 🖱️  Clique no ícone na área de trabalho")
    print("2. 💻 Digite 'examinadores' no terminal")
    print("3. 🌐 Acesse http://localhost:5000 (se já estiver rodando)")
    print("=" * 50)
