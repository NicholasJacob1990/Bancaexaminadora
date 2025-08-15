#!/usr/bin/env python3
"""
Script de instalação das dependências do RAG
Instala todas as bibliotecas necessárias para o funcionamento completo do sistema
"""

import subprocess
import sys
import os

def install_requirements():
    """Instala as dependências do requirements.txt"""
    try:
        print("🔧 Instalando dependências do requirements.txt...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependências instaladas com sucesso!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao instalar dependências: {e}")
        return False

def check_optional_dependencies():
    """Verifica dependências opcionais e informa sobre instalação manual"""
    optional_deps = {
        "tesseract": "Para OCR de PDFs (opcional): brew install tesseract (macOS) ou apt-get install tesseract-ocr (Linux)",
        "poppler": "Para pdfplumber (opcional): brew install poppler (macOS) ou apt-get install poppler-utils (Linux)"
    }
    
    print("\n📋 Dependências opcionais do sistema:")
    for dep, instruction in optional_deps.items():
        print(f"  • {instruction}")

def verify_installation():
    """Verifica se as principais dependências foram instaladas corretamente"""
    critical_imports = [
        ("pypdf", "pypdf"),
        ("fitz", "PyMuPDF"),
        ("pdfplumber", "pdfplumber"),
        ("sentence_transformers", "sentence-transformers"),
        ("chromadb", "chromadb"),
        ("sklearn", "scikit-learn"),
        ("rank_bm25", "rank-bm25")
    ]
    
    print("\n🔍 Verificando instalação das dependências críticas...")
    failed_imports = []
    
    for module_name, package_name in critical_imports:
        try:
            __import__(module_name)
            print(f"  ✅ {package_name}")
        except ImportError:
            print(f"  ❌ {package_name}")
            failed_imports.append(package_name)
    
    if failed_imports:
        print(f"\n⚠️ Algumas dependências falharam: {', '.join(failed_imports)}")
        print("Execute: pip install " + " ".join(failed_imports))
        return False
    else:
        print("\n🎉 Todas as dependências críticas foram instaladas com sucesso!")
        return True

if __name__ == "__main__":
    print("🚀 Instalador de Dependências RAG - Sistema de Examinadores")
    print("=" * 60)
    
    # Verificar se estamos no diretório correto
    if not os.path.exists("requirements.txt"):
        print("❌ Arquivo requirements.txt não encontrado!")
        print("Execute este script no diretório raiz do projeto.")
        sys.exit(1)
    
    # Instalar dependências
    if install_requirements():
        check_optional_dependencies()
        verify_installation()
        print("\n✨ Instalação concluída! O sistema RAG está pronto para uso.")
    else:
        print("\n❌ Falha na instalação. Verifique os erros acima.")
        sys.exit(1)
