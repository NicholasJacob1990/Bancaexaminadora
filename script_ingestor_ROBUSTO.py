#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG JURÍDICO - SCRIPT UNIFICADO E ROBUSTO (VERSÃO APRIMORADA)
Integra as melhores funcionalidades dos scripts existentes:

✅ Pipeline completo de processamento PDF → JSON → ChromaDB
✅ Cálculo real de tokens para determinar tamanho de lotes
✅ Função unificada e robusta de limpeza de metadados  
✅ Retry logic com backoff exponencial
✅ Gestão adequada de memória
✅ Configuração padronizada de embeddings
✅ Tratamento de erros abrangente
✅ Suporte para múltiplos providers de embedding
✅ Logs detalhados para debugging
✅ Classificação avançada por conteúdo (26 áreas jurídicas)
✅ Extração aprimorada de metadados com detecção automática
✅ Chunking com marcadores de página
✅ Validação estrutural de JSON

Autor: Claude Sonnet 4 (baseado na análise e integração dos scripts existentes)
Data: Janeiro 2025
"""

import os
import re
import csv
import sys
import gc
import io
import json
import hashlib
import traceback
import logging
import time
import argparse
import unicodedata
import tempfile
import shutil
import bisect
import subprocess
import datetime
import pickle
import contextlib
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
import signal
from dotenv import load_dotenv

# Vetor DB / Embeddings
import chromadb
from chromadb.utils import embedding_functions

# PDF
import pypdf
import pdfplumber
import fitz  # PyMuPDF

# PCA e compressão de embeddings
try:
    import numpy as np
    from sklearn.decomposition import PCA
    HAVE_SKLEARN = True
except ImportError:
    HAVE_SKLEARN = False
    print("⚠️ scikit-learn não disponível - recursos PCA desabilitados")

# BM25 para busca híbrida
try:
    from rank_bm25 import BM25Okapi
    HAVE_BM25 = True
except ImportError:
    HAVE_BM25 = False
    print("⚠️ rank-bm25 não disponível - busca híbrida desabilitada")

# Cross-Encoder para reranking (opcional no ingestor; usado no sistema web)
try:
    from sentence_transformers import CrossEncoder
    HAVE_CROSSENCODER = True
except ImportError:
    HAVE_CROSSENCODER = False
    print("⚠️ sentence-transformers não disponível - reranking desabilitado")

# Metadados ABNT
try:
    from abnt_metadata import extrair_metadados_abnt_completos, MetadadosABNT, salvar_catalogo_abnt
    HAVE_ABNT = True
except ImportError:
    HAVE_ABNT = False
    print("⚠️ Módulo ABNT não disponível - metadados ABNT desabilitados")

# OCR (opcional)
try:
    import pytesseract
    from PIL import Image
    HAVE_TESSERACT = True
except Exception:
    HAVE_TESSERACT = False

# Token counting (essencial para cálculo de lotes)
try:
    import tiktoken
    HAVE_TIKTOKEN = True
except ImportError:
    HAVE_TIKTOKEN = False
    print("⚠️ tiktoken não disponível - usando estimativa de tokens")

# =========================
# CONFIGURAÇÕES PRINCIPAIS
# =========================
CAMINHO_PASTA_RAIZ = "./data/materiais"  # Será sobrescrito pelo backend
CHROMA_DATA_PATH = "./data/chroma_data"  # Será sobrescrito pelo backend
NOME_COLECAO_BASE = "examinador_default"  # Será sobrescrito pelo backend

# Configurações de chunk mais conservadoras
CHUNK_PEQUENO = 600
CHUNK_MEDIO = 1200
CHUNK_GRANDE = 1800
SOBREPOSICAO_PADRAO = 120

# Configurações de token e lote
MAX_TOKENS_PER_REQUEST = 300000  # Conservador (OpenAI permite 300k)
MAX_TOKENS_PER_CHUNK = 8000     # Para embeddings individuais
BATCH_SIZE_FALLBACK = 10        # Lote de fallback se cálculo de token falhar
MIN_BATCH_SIZE = 3              # Mínimo absoluto
MAX_BATCH_SIZE = 50             # Máximo para evitar timeout

# Configurações de retry
MAX_BATCH_RETRIES = 5
INITIAL_RETRY_DELAY = 1.0
MAX_RETRY_DELAY = 60.0
BACKOFF_MULTIPLIER = 2.0

# Diretório de artefatos (PCA, BM25, ABNT)
ARTIFACTS_DIR = os.getenv("ARTIFACTS_DIR", "./artifacts")

# Caminhos de arquivos
JSON_PATH = "livros_processados_robusto.json"
CSV_PATH = "biblioteca_juridica_completa_robusto.csv"
CACHE_CSV_PATH = os.path.join(CHROMA_DATA_PATH, "processados_cache_robusto.csv")

SCHEMA_VERSION = "2.1-integrado"

# Configurações de Embedding (Prioridade: OpenAI → Voyage → Local)
RAG_EMBED_PROVIDER = os.getenv("RAG_EMBED_PROVIDER", "auto")  # auto = cascata automática
RAG_EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "text-embedding-3-small")  # Padrão OpenAI

# =========================
# LISTAS DE CLASSIFICAÇÃO
# =========================
EDITORAS_JURIDICAS = [
    'Saraiva', 'Atlas', 'Forense', 'Revista dos Tribunais', 'RT', 'Gen', 'Método',
    'Lumen Juris', 'Impetus', 'Juspodivm', 'Magister', 'JusPodivm', 'Campus',
    'Elsevier', 'Renovar', 'Del Rey', 'Brasília Jurídica', 'LTr', 'IOB',
    'Conceito Editorial', 'Mizuno', 'Editora Fórum', 'Malheiros', 'GZ Editora',
    'Boreal', 'Editora Justiça', 'Livraria do Advogado', 'Editora Revista',
    'Millennium', 'Mandamentos', 'Juruá', 'Ltr Editora', 'Editora Nacional',
    'Aide', 'Edipro', 'Editora Forum', 'Tirant', 'Quartier Latin'
]

CIDADES_EDITORAS = [
    'São Paulo', 'Rio de Janeiro', 'Brasília', 'Belo Horizonte', 'Porto Alegre',
    'Curitiba', 'Salvador', 'Recife', 'Fortaleza', 'Florianópolis', 'Goiânia'
]

# Função auxiliar de normalização
def _norm(s: str) -> str:
    """Normaliza texto para busca (remove acentos e converte para minúsculas)"""
    if not s:
        return ''
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return s.lower()

# =========================
# HELPERS DE PCA E ABNT
# =========================
def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

def pca_artifact_paths(collection: str, pca_dim: int):
    folder = os.path.join(ARTIFACTS_DIR, collection)
    _ensure_dir(folder)
    return {
        "folder": folder,
        "pca": os.path.join(folder, f"pca_{pca_dim}.pkl"),
        "bm25": os.path.join(folder, "bm25.pkl"),
    }

def fit_or_load_pca(embeddings_iter, n_components: int, collection_key: str, sample_size: int = 50000):
    paths = pca_artifact_paths(collection_key, n_components)
    if os.path.exists(paths["pca"]):
        with open(paths["pca"], "rb") as f:
            return pickle.load(f)

    sample = []
    for v in embeddings_iter:
        sample.append(v)
        if len(sample) >= sample_size:
            break

    if not sample:
        raise RuntimeError("Amostra vazia para ajuste de PCA")

    X = np.asarray(sample, dtype=np.float32)
    pca = PCA(n_components=n_components, svd_solver="auto", whiten=False, random_state=42)
    pca.fit(X)

    with open(paths["pca"], "wb") as f:
        pickle.dump(pca, f)

    return pca

def apply_pca(pca: PCA, embs: List[List[float]]) -> np.ndarray:
    X = np.asarray(embs, dtype=np.float32)
    Y = pca.transform(X).astype(np.float32)
    return Y

# =========================
# HELPERS ABNT
# =========================
def _sanitize_url(url: str) -> str:
    if not url:
        return url
    val = url.strip().strip('<>').strip()
    # remove espaços internos supérfluos
    val = re.sub(r"\s+", "", val)
    return val

def _sanitize_doi(doi: str) -> str:
    if not doi:
        return doi
    val = doi.strip().strip('<>').strip()
    val = re.sub(r"^doi:\s*", "", val, flags=re.IGNORECASE)
    val = re.sub(r"^https?://doi\.org/", "", val, flags=re.IGNORECASE)
    return val

def abnt_format_author(full_name: str) -> str:
    full_name = re.sub(r"\s+", " ", (full_name or "").strip())
    parts = full_name.split(" ")
    if len(parts) == 1: 
        return parts[0].upper()
    surname = parts[-1].upper()
    given = " ".join(p.capitalize() for p in parts[:-1])
    return f"{surname}, {given}"

def abnt_join_authors(authors: List[str]) -> str:
    fmt = [abnt_format_author(a) for a in authors if a]
    return "; ".join(fmt[:3]) + (" et al." if len(fmt) > 3 else "")

def abnt_format_access(iso_date: str) -> str:
    meses = ["jan.", "fev.", "mar.", "abr.", "maio", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
    try:
        dt = datetime.date.fromisoformat(iso_date)
        return f"{dt.day} {meses[dt.month-1]} {dt.year}"
    except Exception:
        return iso_date

def inferir_tipo_documento(m: dict) -> str:
    # heurística simples
    lf = m.get("legal_fields") or {}
    if lf:
        tipo = (lf.get("type") or lf.get("categoria") or "").lower()
        if any(k in tipo for k in ["lei", "legis", "law"]):
            return "legislation"
        if any(k in tipo for k in ["juris", "acórd", "precedent"]):
            return "jurisprudence"
    if "revista" in _norm(m.get("titulo_arquivo","")):
        return "article"
    return "book"

def montar_referencia_abnt(meta_doc: dict) -> Tuple[str, str]:
    t = (meta_doc.get("type") or "report").lower()
    authors = meta_doc.get("authors") or []
    # Se não há autores válidos, tenta inferir do título_arquivo (padrão: "ANO - Título - Autor(es)")
    if not any(a for a in authors if a and a.strip()):
        tit = meta_doc.get("title") or meta_doc.get("titulo_arquivo") or ""
        # captura última parte após ' - '
        m = re.search(r"\s-\s([^\-]+)$", tit)
        if m:
            inferred = m.group(1).strip()
            # heurística simples: deve conter ao menos um espaço (nome e sobrenome)
            if len(inferred.split()) >= 2 and len(inferred) <= 80:
                authors = [inferred]
    title = meta_doc.get("title") or meta_doc.get("titulo_arquivo") or ""
    subtitle = meta_doc.get("subtitle")
    place = meta_doc.get("place"); publisher = meta_doc.get("publisher"); year = meta_doc.get("year")
    doi = _sanitize_doi(meta_doc.get("doi") or ""); url = _sanitize_url(meta_doc.get("url") or ""); access = meta_doc.get("access_date")
    full_title = f"{title}: {subtitle}" if subtitle else title
    auth_str = abnt_join_authors(authors) or meta_doc.get("entidade", "")

    if t == "legislation":
        base = meta_doc.get("legal_fields", {})
        juris = (base.get("jurisdiction") or "BRASIL").upper()
        law_id = base.get("law_id") or full_title
        tail = base.get("tail") or ""
        ref = f"{juris}. {law_id}. {tail}".strip()
        if url: ref += f" Disponível em: <{url}>."
        if access: ref += f" Acesso em: {abnt_format_access(access)}."
    elif t == "jurisprudence":
        base = meta_doc.get("legal_fields", {})
        juris = (base.get("jurisdiction") or "BRASIL").upper()
        court = base.get("court") or ""
        case = base.get("case") or ""
        relator = base.get("relator") or ""
        date = base.get("date") or year or ""
        ref = f"{juris}. {court}. {case}. Rel.: {relator}, {date}."
        if base.get("diario"):
            ref += f" {base['diario']}."
        if url: ref += f" Disponível em: <{url}>."
        if access: ref += f" Acesso em: {abnt_format_access(access)}."
    elif t == "article":
        container = meta_doc.get("container") or meta_doc.get("revista")
        vol = meta_doc.get("volume"); num = meta_doc.get("number"); pages = meta_doc.get("pages")
        ref = f"{auth_str}. {full_title}. {container}"
        if vol: ref += f", v. {vol}"
        if num: ref += f", n. {num}"
        if pages: ref += f", p. {pages}"
        if year: ref += f", {year}."
        if doi: ref += f" https://doi.org/{doi}."
        if url: ref += f" Disponível em: <{url}>."
        if access: ref += f" Acesso em: {abnt_format_access(access)}."
    else:
        ref = f"{auth_str}. {full_title}."
        if meta_doc.get("edition"): ref += f" {meta_doc['edition']}. ed."
        if place and publisher:
            ref += f" {place}: {publisher}, {year}."
        elif year:
            ref += f" {year}."
        if doi: ref += f" https://doi.org/{doi}."
        if url: ref += f" Disponível em: <{url}>."
        if access: ref += f" Acesso em: {abnt_format_access(access)}."

    first_author = (authors[0] if authors else (meta_doc.get("entidade") or "S.N."))
    key = f"{abnt_format_author(first_author).split(',')[0]} {year or ''}".strip()
    return re.sub(r"\s+", " ", ref).strip(), key

# =========================
# DATACLASSES E CONFIGURAÇÃO
# =========================
@dataclass
class EmbeddingResult:
    """Resultado da configuração de embedding"""
    embedder: Any
    provider: str
    model: str
    max_tokens: int
    token_estimator: callable

@dataclass
class ProcessingStats:
    """Estatísticas de processamento"""
    processados: int = 0
    sucessos: int = 0
    chunks_inseridos: int = 0
    erros: int = 0
    tempo_inicio: float = 0
    
class ProcessingConfig:
    """Configuração robusta de processamento"""
    def __init__(self, args=None):
        self.chunk_pequeno = CHUNK_PEQUENO
        self.chunk_medio = CHUNK_MEDIO
        self.chunk_grande = CHUNK_GRANDE
        self.sobreposicao_padrao = SOBREPOSICAO_PADRAO
        # OCR defaults
        self.enable_ocr: bool = False
        self.ocr_lang: str = "por+eng"
        self.ocr_zoom: float = 2.0
        self.ocr_max_pages = None
        if args:
            self.apply_args(args)

    def apply_args(self, args):
        if hasattr(args, 'chunk_small'):
            self.chunk_pequeno = int(args.chunk_small)
        if hasattr(args, 'chunk_medium'):
            self.chunk_medio = int(args.chunk_medium)
        if hasattr(args, 'chunk_large'):
            self.chunk_grande = int(args.chunk_large)
        if hasattr(args, 'overlap'):
            self.sobreposicao_padrao = int(args.overlap)
        # OCR args
        if hasattr(args, 'enable_ocr'):
            self.enable_ocr = bool(args.enable_ocr)
        if hasattr(args, 'ocr_lang') and args.ocr_lang:
            self.ocr_lang = str(args.ocr_lang)
        if hasattr(args, 'ocr_zoom') and args.ocr_zoom is not None:
            try:
                self.ocr_zoom = float(args.ocr_zoom)
            except Exception:
                pass

# =========================
# CONFIGURAÇÃO DE LOGGING
# =========================
def configurar_logging(debug: bool = False) -> None:
    """Configura logging robusto"""
    level = logging.DEBUG if debug else logging.INFO
    
    # Formato detalhado
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s'
    )
    
    # Handler para arquivo
    os.makedirs(CHROMA_DATA_PATH, exist_ok=True)
    file_handler = logging.FileHandler(
        os.path.join(CHROMA_DATA_PATH, 'ingestao_robusta.log'),
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    
    # Handler para console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    
    # Configurar root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    logging.info("Sistema de logging robusto configurado")

# =========================
# FUNÇÕES AUXILIARES PARA PDFs
# =========================
def hash_arquivo(filepath: str, fast: bool = True) -> str:
    """Gera hash MD5 do arquivo para identificação única"""
    try:
        hasher = hashlib.md5()
        file_size = os.path.getsize(filepath)
        
        with open(filepath, 'rb') as f:
            if fast and file_size > 10485760:  # 10MB
                # Hash rápido: início + meio + fim
                hasher.update(f.read(4096))
                f.seek(file_size // 2)
                hasher.update(f.read(4096))
                f.seek(-4096, 2)
                hasher.update(f.read(4096))
            else:
                # Hash completo para arquivos menores
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
        
        # Incluir tamanho do arquivo no hash
        hasher.update(str(file_size).encode())
        return hasher.hexdigest()
    except Exception as e:
        logging.warning(f"Erro ao gerar hash para {filepath}: {e}")
        return hashlib.md5(filepath.encode()).hexdigest()

def is_meta_generico(meta_str: str) -> bool:
    """Verifica se metadado é genérico/inútil"""
    if not meta_str:
        return True
    meta_norm = _norm(meta_str)
    genericos = ['untitled', 'sem titulo', 'document', 'microsoft word', 'pdf', 'unknown']
    return any(gen in meta_norm for gen in genericos)

def texto_suficiente(texto: str, num_paginas: Any = None) -> bool:
    """Verifica se texto extraído é suficiente"""
    if not texto:
        return False
    
    # Mínimo absoluto de caracteres
    if len(texto) < 100:
        return False
    
    # Se conhece número de páginas, usar critério mais rigoroso
    if num_paginas:
        try:
            paginas_int = int(num_paginas)
            if paginas_int > 0:
                chars_por_pagina = len(texto) / paginas_int
                return chars_por_pagina >= 100  # Mínimo 100 chars por página
        except (ValueError, TypeError):
            pass
    
    # Verificar se não é só ruído
    palavras = texto.split()
    if len(palavras) < 20:
        return False
    
    # Verificar se tem diversidade de caracteres
    chars_unicos = len(set(texto.lower()))
    return chars_unicos >= 15

# =========================
# NORMALIZAÇÃO DE TEXTO
# =========================
def normalizar_texto(txt: str) -> str:
    """Normaliza texto para melhorar chunking e limpeza.
    - Remove hifenização em quebra de linha (ex.: "pro-\ncesso" → "processo")
    - Normaliza quebras de linha e espaços
    """
    if not txt:
        return txt
    # junta palavras quebradas ao fim de linha
    txt = re.sub(r"(\w)-\n(\w)", r"\1\2", txt)
    # normaliza quebras
    txt = re.sub(r"\r\n?", "\n", txt)
    # normaliza espaços
    txt = re.sub(r"[ \t]+", " ", txt)
    # compacta múltiplas linhas vazias
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()

# =========================
# EXTRAÇÃO DE METADADOS
# =========================
def extrair_metadados_pdf(filepath: str) -> dict:
    """Extrai metadados do PDF usando pypdf + PyMuPDF"""
    metadados = {
        'titulo_pdf': '', 'autor_pdf': '', 'data_criacao': '', 
        'paginas_total': '', 'tem_metadados': False
    }
    
    # Tentar pypdf primeiro
    try:
        reader = pypdf.PdfReader(filepath)
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception:
                pass
        
        if reader.metadata:
            metadados['titulo_pdf'] = str(reader.metadata.get('/Title', '') or '')
            metadados['autor_pdf'] = str(reader.metadata.get('/Author', '') or '')
            metadados['data_criacao'] = str(reader.metadata.get('/CreationDate', '') or '')
            metadados['tem_metadados'] = bool(metadados['titulo_pdf'] or metadados['autor_pdf'])
        
        metadados['paginas_total'] = str(len(reader.pages))
    except Exception as e:
        logging.warning(f"pypdf falhou para {filepath}: {e}")
    
    # Tentar PyMuPDF se metadados vazios ou genéricos
    if (not metadados['tem_metadados'] or 
        is_meta_generico(metadados.get('titulo_pdf', '')) or
        is_meta_generico(metadados.get('autor_pdf', '')) or 
        not metadados.get('paginas_total')):
        
        try:
            doc = fitz.open(filepath)
            if getattr(doc, "needs_pass", False) or getattr(doc, "is_encrypted", False):
                try:
                    doc.authenticate("")
                except Exception:
                    pass
            
            fitz_meta = doc.metadata or {}
            if not metadados['tem_metadados']:
                metadados['titulo_pdf'] = fitz_meta.get('title', '') or metadados['titulo_pdf']
                metadados['autor_pdf'] = fitz_meta.get('author', '') or metadados['autor_pdf']
                metadados['data_criacao'] = fitz_meta.get('creationDate', '') or metadados['data_criacao']
                metadados['tem_metadados'] = bool(metadados['titulo_pdf'] or metadados['autor_pdf'])
            
            metadados['paginas_total'] = metadados['paginas_total'] or str(doc.page_count)
            doc.close()
        except Exception as e:
            logging.warning(f"PyMuPDF falhou para {filepath}: {e}")
    
    return metadados

def extrair_metadados_nome_arquivo(filename: str) -> dict:
    """Extrai metadados do nome do arquivo"""
    metadados = {
        'titulo_arquivo': '', 'autor_arquivo': '', 'ano_arquivo': '',
        'editora_arquivo': '', 'volume_arquivo': '', 'edicao_arquivo': ''
    }
    
    # Limpar nome do arquivo
    nome_limpo = os.path.splitext(filename)[0]
    nome_limpo = re.sub(r'[\[\](){}]', ' ', nome_limpo)
    nome_limpo = re.sub(r'\s+', ' ', nome_limpo).strip()
    
    # Extrair ano
    match_ano = re.search(r'\b(19|20)\d{2}\b', nome_limpo)
    if match_ano:
        metadados['ano_arquivo'] = match_ano.group()
    
    # Extrair volume
    match_volume = re.search(r'\bv(?:ol(?:ume)?\.?\s*)?\s*(\d+)\b', nome_limpo, re.IGNORECASE)
    if match_volume:
        metadados['volume_arquivo'] = match_volume.group(1)
    
    # Extrair edição
    match_edicao = re.search(r'\b(\d+)[ªº]?\s*ed(?:i[çc][ãa]o)?\b', nome_limpo, re.IGNORECASE)
    if match_edicao:
        metadados['edicao_arquivo'] = match_edicao.group(1)
    
    # Título é o nome limpo
    metadados['titulo_arquivo'] = nome_limpo
    
    return metadados

def extrair_editora_automaticamente(texto: str) -> str:
    """Extrai editora automaticamente usando padrões inteligentes"""
    if not texto:
        return ''
    
    # Padrões comuns de editora
    padroes_editora = [
        r'(?:editora\s+)([A-ZÀ-Ú][a-zà-ú]+(?:\s+[A-ZÀ-Úa-zà-ú]+){0,3})(?:\s|$)',
        r'([A-ZÀ-Ú][a-zà-ú]+(?:\s+[A-ZÀ-Úa-zà-ú]+){0,3})\s+editora',
        r'([A-ZÀ-Ú][a-zà-ú]+)\s+(?:livros|books|publications?)',
        r'(?:grupo\s+|editora\s+)([A-ZÀ-Ú][a-zà-ú]+(?:\s+[A-ZÀ-Úa-zà-ú]+){0,2})',
        r'©\s*\d{4}\s+([A-ZÀ-Ú][a-zà-ú]+(?:\s+[A-ZÀ-Úa-zà-ú]+){0,3})',
        r'(?:published\s+by|publicado\s+por)\s+([A-ZÀ-Ú][a-zà-ú]+(?:\s+[A-ZÀ-Úa-zà-ú]+){0,3})'
    ]
    
    texto_busca = texto.lower()
    linhas = [linha.strip() for linha in texto.split('\n') if linha.strip()]
    
    # Buscar em cada linha
    for linha in linhas[:10]:
        linha_lower = linha.lower()
        
        for padrao in padroes_editora:
            match = re.search(padrao, linha_lower, re.IGNORECASE)
            if match:
                editora_candidata = match.group(1).strip()
                
                # Filtros de qualidade
                if (len(editora_candidata) >= 3 and 
                    len(editora_candidata) <= 50 and
                    not re.search(r'\d{3,}', editora_candidata) and
                    editora_candidata.lower() not in ['ltda', 'limitada', 'brasil', 'são paulo', 'rio de janeiro']):
                    
                    return ' '.join(word.capitalize() for word in editora_candidata.split())
    
    return ''

def extrair_info_primeira_pagina_via_texto(texto: str) -> dict:
    """Extrai informações da primeira página via análise de texto"""
    info = {
        'titulo_pagina': '', 'autor_pagina': '', 'editora_pagina': '', 
        'ano_pagina': '', 'isbn_pagina': '', 'local_pagina': ''
    }
    
    if not texto:
        return info
    
    linhas = [linha.strip() for linha in texto.split('\n') if linha.strip()]
    if linhas:
        info['titulo_pagina'] = linhas[0]
    
    texto_completo = ' '.join(linhas)
    
    # Extrair ano
    match_ano = re.search(r'\b(20\d{2}|19\d{2})\b', texto_completo)
    if match_ano:
        info['ano_pagina'] = match_ano.group()
    
    # Extrair ISBN
    match_isbn = re.search(r'ISBN(?:-1[03])?:?\s*((?:\d[- ]*){9,17}[\dX])', texto_completo, re.IGNORECASE)
    if match_isbn:
        info['isbn_pagina'] = match_isbn.group(1).replace('-', '').replace(' ', '')
    
    # Buscar editoras conhecidas primeiro
    texto_limpo = texto_completo.lower()
    editora_encontrada = ''
    
    for editora in EDITORAS_JURIDICAS:
        editora_lower = editora.lower()
        if editora_lower in texto_limpo:
            editora_encontrada = editora
            break
        if 'editora' not in editora_lower:
            if f"editora {editora_lower}" in texto_limpo or f"{editora_lower} editora" in texto_limpo:
                editora_encontrada = editora
                break
    
    # Se não encontrou, busca automaticamente
    if not editora_encontrada:
        editora_encontrada = extrair_editora_automaticamente(texto_completo)
    
    info['editora_pagina'] = editora_encontrada
    
    # Buscar local/cidade
    for cidade in CIDADES_EDITORAS:
        if cidade in texto_completo:
            info['local_pagina'] = cidade
            break
    
    # Buscar autor (linha simples com nome próprio)
    for linha in linhas[1:5]:
        if (len(linha) < 70 and 
            re.search(r'^[A-ZÀ-Ú][a-zà-ú]+(\s+[A-ZÀ-Úa-zà-ú\.]+){1,5}$', linha)):
            info['autor_pagina'] = linha
            break
    
    return info

# =========================
# GESTÃO DE TOKENS ROBUSTA
# =========================
def estimar_tokens_texto(texto: str, encoding_name: str = "cl100k_base") -> int:
    """Estima tokens de forma robusta"""
    if not texto:
        return 0
        
    if HAVE_TIKTOKEN:
        try:
            encoding = tiktoken.get_encoding(encoding_name)
            return len(encoding.encode(texto))
        except Exception as e:
            logging.warning(f"Erro ao calcular tokens com tiktoken: {e}")
    
    # Fallback: estimativa baseada em caracteres (aproximação razoável)
    # Aproximadamente 4 caracteres por token para português
    return max(1, len(texto) // 4)

def calcular_tokens_lote(textos: List[str], encoding_name: str = "cl100k_base") -> int:
    """Calcula total de tokens em um lote"""
    return sum(estimar_tokens_texto(texto, encoding_name) for texto in textos)

def otimizar_tamanho_lote(textos: List[str], max_tokens: int = MAX_TOKENS_PER_REQUEST, max_batch_size: int = MAX_BATCH_SIZE) -> int:
    """Determina tamanho ótimo de lote baseado em tokens"""
    if not textos:
        return MIN_BATCH_SIZE
    
    # Testa diferentes tamanhos de lote
    for tamanho in range(MIN_BATCH_SIZE, min(max_batch_size, len(textos)) + 1):
        amostra = textos[:tamanho]
        tokens_total = calcular_tokens_lote(amostra)
        
        if tokens_total > max_tokens:
            # Retorna o tamanho anterior (que ainda cabia)
            return max(MIN_BATCH_SIZE, tamanho - 1)
    
    # Se chegou aqui, pode usar o máximo
    return min(max_batch_size, len(textos))

# =========================
# LIMPEZA DE METADADOS UNIFICADA
# =========================
def limpar_metadados_para_chroma(metadados: Dict[str, Any]) -> Dict[str, Any]:
    """
    Função UNIFICADA e ROBUSTA para limpeza de metadados
    Corrige todas as inconsistências encontradas nos scripts anteriores
    """
    if not isinstance(metadados, dict):
        logging.warning(f"Metadados não é dict: {type(metadados)}")
        return {}
    
    limpos = {}
    
    for chave, valor in metadados.items():
        try:
            # Normalizar chave
            chave_limpa = str(chave).strip().lower()
            if not chave_limpa:
                continue
                
            # Tratar valores None ou vazios
            if valor is None or valor == "" or valor == "None":
                limpos[chave_limpa] = ""
                continue
            
            # Tratar diferentes tipos de dados
            if isinstance(valor, bool):
                limpos[chave_limpa] = valor
            elif isinstance(valor, (int, float)):
                limpos[chave_limpa] = str(valor)
            elif isinstance(valor, str):
                valor_limpo = valor.strip()
                # Filtrar valores genéricos inúteis
                if not _is_metadado_util(valor_limpo):
                    limpos[chave_limpa] = ""
                else:
                    limpos[chave_limpa] = valor_limpo
            elif isinstance(valor, list):
                # Converter lista para string, mas limitar tamanho
                lista_limpa = [str(item).strip() for item in valor if item is not None]
                lista_filtrada = [item for item in lista_limpa if _is_metadado_util(item)]
                if lista_filtrada:
                    # Limitar a 3 itens para evitar metadados muito longos
                    limpos[chave_limpa] = ', '.join(lista_filtrada[:3])
                else:
                    limpos[chave_limpa] = ""
            elif isinstance(valor, dict):
                # Converter dict para string representativa
                dict_str = str(valor)
                if len(dict_str) > 100:  # Evitar metadados muito longos
                    dict_str = dict_str[:97] + "..."
                limpos[chave_limpa] = dict_str
            else:
                # Fallback: converter para string
                valor_str = str(valor).strip()
                if len(valor_str) > 100:
                    valor_str = valor_str[:97] + "..."
                limpos[chave_limpa] = valor_str
                
        except Exception as e:
            logging.warning(f"Erro ao processar metadado '{chave}': {e}")
            continue
    # Limitar número total de chaves para evitar registros enormes
    if len(limpos) > 64:
        chaves = sorted(limpos.keys())[:64]
        limpos = {k: limpos[k] for k in chaves}

    return limpos

def _is_metadado_util(valor: str) -> bool:
    """Verifica se um metadado é útil (não genérico)"""
    if not valor or len(valor.strip()) < 2:
        return False
    
    valor_lower = valor.strip().lower()
    
    # Lista de valores genéricos/inúteis
    valores_inuteis = {
        "untitled", "sem título", "sem titulo", "document", "microsoft word", 
        "pdf", "unknown", "desconhecido", "n/a", "na", "none", "null",
        "undefined", "indefinido", "não definido", "não informado",
        "page", "página", "pág", "p.", "pp.", "pages", "páginas"
    }
    
    return not any(iutil in valor_lower for iutil in valores_inuteis)

# =========================
# CLASSIFICAÇÃO DE ÁREA JURÍDICA
# =========================
def classificar_area_direito_por_path(path: str) -> str:
    """Classifica área do direito baseada no caminho do arquivo"""
    if not path:
        return "Geral"
    
    texto = _norm(" ".join(re.split(r"[\\/]", path)))
    
    if "processo civil" in texto or "processual civil" in texto:
        return "Processual Civil"
    if "processo penal" in texto or "processual penal" in texto:
        return "Processual Penal"
    if "constitucional" in texto:
        return "Constitucional"
    if "administrativo" in texto or "administracao" in texto:
        return "Administrativo"
    if "tribut" in texto or "fiscal" in texto:
        return "Tributário"
    if "empres" in texto or "societ" in texto or "falenc" in texto or "recupera" in texto:
        return "Empresarial"
    if "trabalh" in texto or "clt" in texto:
        return "Trabalho"
    if "previd" in texto:
        return "Previdenciário"
    if "ambient" in texto:
        return "Ambiental"
    if "consumidor" in texto or "cdc" in texto:
        return "Consumidor"
    if "civil" in texto or "civel" in texto:
        return "Civil"
    if "penal" in texto:
        return "Penal"
    
    return "Geral"

def classificar_area_direito_por_conteudo(texto: str) -> str:
    """Classifica área do direito baseada no conteúdo (versão expandida e melhorada)"""
    if not texto:
        return 'Geral'
    
    # Analisar tanto o início quanto uma amostra maior para melhor classificação
    amostra = _norm(texto[:30000])  # Analisa primeiros 30k caracteres (aumentado de 20k)
    
    # Análise especial para títulos e autores
    primeiras_linhas = texto.split('\n')[:20]
    titulo_autor = _norm(' '.join(primeiras_linhas))
    
    # Mapa de áreas com termos-chave e pesos - VERSÃO EXPANDIDA
    mapa_areas = {
        'Constitucional': [
            ('constituição', 10), ('supremo tribunal federal', 8), ('direitos fundamentais', 8),
            ('controle de constitucionalidade', 7), ('poder constituinte', 5), ('adi', 5), ('adpf', 5),
            ('mandado de segurança coletivo', 6), ('art 5', 4), ('emenda constitucional', 6),
            ('barroso', 8), ('mendes', 8), ('alexandre de moraes', 8), ('pedro lenza', 7),
            ('direito constitucional', 10), ('habeas corpus', 6), ('mandado de injunção', 6)
        ],
        'Administrativo': [
            ('ato administrativo', 10), ('licitação', 9), ('servidor público', 8), ('improbidade administrativa', 8),
            ('concessão de serviço público', 6), ('poder de polícia', 5), ('agente público', 5),
            ('processo administrativo', 7), ('princípio da legalidade', 6), ('discricionariedade', 5),
            ('celso antonio bandeira de mello', 15), ('hely lopes meirelles', 15), ('maria sylvia zanella di pietro', 12),
            ('jose dos santos carvalho filho', 12), ('curso de direito administrativo', 12), ('direito administrativo brasileiro', 12),
            ('direito administrativo moderno', 10), ('administração pública', 8), ('contrato administrativo', 7),
            ('desapropriação', 6), ('tombamento', 5), ('controle da administração', 6), ('responsabilidade do estado', 7),
            ('autarquia', 5), ('empresa pública', 5), ('fundação pública', 5), ('agência reguladora', 6),
            ('serviço público', 8), ('domínio público', 6), ('bens públicos', 6), ('supremacia do interesse público', 7),
            ('di pietro', 8), ('bandeira de mello', 12), ('carvalho filho', 8), ('meirelles', 10),
            ('direito administrativo', 15), ('administrativo', 8), ('administração', 6)
        ],
        'Tributário': [
            ('tributo', 10), ('crédito tributário', 9), ('imposto de renda', 8), ('lançamento tributário', 7),
            ('icms', 6), ('obrigação tributária', 5), ('iss', 6), ('ctn', 7), ('execução fiscal', 6),
            ('cofins', 5), ('pis', 5), ('contribuição social', 6), ('paulo de barros carvalho', 10),
            ('sacha calmon', 8), ('hugo de brito machado', 8), ('luciano amaro', 7), ('direito tributário', 10),
            ('código tributário nacional', 8), ('substituição tributária', 6), ('imunidade tributária', 7)
        ],
        'Financeiro': [
            ('orçamento público', 10), ('lei de responsabilidade fiscal', 9), ('despesa pública', 8),
            ('receita pública', 7), ('dívida pública', 6), ('precatório', 6), ('lrf', 8),
            ('direito financeiro', 10), ('contas públicas', 6), ('tribunal de contas', 7)
        ],
        'Penal': [
            ('crime', 10), ('pena', 9), ('dosimetria da pena', 7), ('culpabilidade', 6),
            ('tipicidade', 6), ('homicídio', 5), ('roubo', 5), ('furto', 5), ('estelionato', 5),
            ('código penal', 8), ('legítima defesa', 6), ('estado de necessidade', 5),
            ('rogério greco', 8), ('cleber masson', 7), ('fernando capez', 7), ('direito penal', 10),
            ('parte geral', 6), ('parte especial', 6), ('damásio', 7), ('mirabete', 6)
        ],
        'Processual Penal': [
            ('processo penal', 10), ('inquérito policial', 8), ('audiência de custódia', 7),
            ('habeas corpus', 6), ('recurso em sentido estrito', 5), ('prisão preventiva', 7),
            ('liberdade provisória', 6), ('júri', 6), ('cpp', 7), ('eugênio pacelli', 8),
            ('aury lopes jr', 8), ('gustavo badaró', 7), ('renato brasileiro', 7)
        ],
        'Civil': [
            ('contrato', 10), ('responsabilidade civil', 9), ('obrigações', 8), ('direito de família', 7),
            ('sucessões', 6), ('posse e propriedade', 5), ('casamento', 6), ('divórcio', 6),
            ('código civil', 8), ('boa-fé objetiva', 5), ('função social do contrato', 6),
            ('pablo stolze', 8), ('rodolfo pamplona', 7), ('caio mário', 8), ('maria helena diniz', 7),
            ('silvio rodrigues', 6), ('orlando gomes', 6), ('carlos roberto gonçalves', 7)
        ],
        'Processual Civil': [
            ('processo civil', 10), ('petição inicial', 8), ('contestação', 7), ('recurso de apelação', 7),
            ('coisa julgada', 6), ('execução', 5), ('cpc', 8), ('tutela de urgência', 6),
            ('agravo de instrumento', 5), ('embargos de declaração', 5), ('fredie didier', 8),
            ('cassio scarpinella', 7), ('daniel assumpção', 6), ('alexandre câmara', 7),
            ('humberto theodoro', 6), ('novo cpc', 8), ('código de processo civil', 8)
        ],
        'Empresarial': [
            ('sociedade empresária', 10), ('falência', 9), ('recuperação judicial', 9),
            ('título de crédito', 7), ('propriedade industrial', 6), ('junta comercial', 5),
            ('sociedade limitada', 7), ('cade', 6), ('direito empresarial', 10), ('direito comercial', 8),
            ('fábio ulhoa coelho', 8), ('rubens requião', 7), ('gladston mamede', 7),
            ('ricardo negrão', 6), ('marlon tomazette', 7)
        ],
        'Trabalho': [
            ('contrato de trabalho', 10), ('rescisão', 8), ('fgts', 7), ('clt', 9),
            ('adicional noturno', 6), ('horas extras', 7), ('férias', 5), ('tst', 6),
            ('jornada de trabalho', 6), ('salário mínimo', 5), ('direito do trabalho', 10),
            ('mauricio godinho delgado', 8), ('sergio pinto martins', 7), ('alice monteiro de barros', 7),
            ('vólia bomfim', 6), ('consolidação das leis do trabalho', 8)
        ],
        'Previdenciário': [
            ('aposentadoria', 10), ('benefício previdenciário', 9), ('inss', 8),
            ('auxílio-doença', 7), ('pensão por morte', 6), ('tempo de contribuição', 6),
            ('revisão de benefício', 5), ('segurado especial', 5), ('direito previdenciário', 10),
            ('ibrahim', 8), ('daniel machado', 6), ('frederico amado', 7)
        ],
        'Consumidor': [
            ('código de defesa do consumidor', 10), ('cdc', 9), ('relação de consumo', 8),
            ('vício do produto', 7), ('publicidade enganosa', 6), ('procon', 6),
            ('fornecedor', 5), ('consumidor', 8), ('direito do consumidor', 10),
            ('claudia lima marques', 8), ('leonardo roscoe bessa', 7)
        ],
        'Ambiental': [
            ('meio ambiente', 10), ('licenciamento ambiental', 8), ('impacto ambiental', 7),
            ('área de preservação', 6), ('código florestal', 6), ('sisnama', 5),
            ('crime ambiental', 7), ('desenvolvimento sustentável', 5), ('direito ambiental', 10),
            ('paulo affonso leme machado', 8), ('edis milaré', 7)
        ],
        'Internacional': [
            ('direito internacional', 10), ('tratado internacional', 8), ('nacionalidade', 6),
            ('extradição', 7), ('arbitragem internacional', 6), ('organização internacional', 5),
            ('francisco rezek', 8), ('guido soares', 6), ('valério mazzuoli', 7)
        ],
        'Eleitoral': [
            ('eleições', 10), ('código eleitoral', 9), ('candidato', 7), ('campanha eleitoral', 6),
            ('tse', 8), ('propaganda eleitoral', 5), ('alistamento eleitoral', 5),
            ('direito eleitoral', 10), ('joel cândido', 7)
        ],
        'Militar': [
            ('código penal militar', 10), ('justiça militar', 8), ('crime militar', 7),
            ('superior tribunal militar', 6), ('stm', 6), ('direito militar', 8)
        ],
        'Notarial e Registral': [
            ('direito notarial', 10), ('direito registral', 10), ('tabelião', 8), ('registrador', 8),
            ('cartório', 7), ('registro público', 7), ('registro de imóveis', 8), ('registro civil', 7),
            ('notas', 6), ('escritura pública', 6), ('ricardo dip', 9), ('luiz guilherme loureiro', 8),
            ('serviços notariais', 7), ('atividade notarial', 6), ('fé pública', 6)
        ],
        'Bancário': [
            ('direito bancário', 10), ('sistema financeiro nacional', 8), ('banco central', 7),
            ('operações bancárias', 7), ('cédula de crédito bancário', 6), ('conta corrente', 5),
            ('nelson abrão', 7), ('arnoldo wald', 6)
        ],
        'Econômico': [
            ('direito econômico', 10), ('ordem econômica', 8), ('concorrência', 7), ('defesa da concorrência', 7),
            ('mercado', 6), ('washington albino', 7), ('eros grau', 8)
        ],
        'Urbanístico': [
            ('direito urbanístico', 10), ('plano diretor', 8), ('zoneamento', 7), ('solo urbano', 6),
            ('estatuto da cidade', 8), ('usucapião urbana', 6), ('josé afonso da silva', 8)
        ],
        'Agrário': [
            ('direito agrário', 10), ('reforma agrária', 8), ('incra', 7), ('módulo rural', 6),
            ('função social da propriedade rural', 7), ('benedito ferreira marques', 7)
        ],
        'Marítimo': [
            ('direito marítimo', 10), ('navegação', 8), ('porto', 6), ('transporte marítimo', 7),
            ('eliane octaviano martins', 7)
        ],
        'Aeronáutico': [
            ('direito aeronáutico', 10), ('aviação civil', 8), ('anac', 7), ('código brasileiro de aeronáutica', 8),
            ('transporte aéreo', 6)
        ],
        'Desportivo': [
            ('direito desportivo', 10), ('lei pelé', 8), ('cbf', 6), ('comitê olímpico', 5),
            ('atleta profissional', 6), ('álvaro melo filho', 7)
        ],
        'Digital': [
            ('direito digital', 10), ('marco civil da internet', 8), ('lgpd', 9), ('proteção de dados', 8),
            ('crimes cibernéticos', 7), ('comércio eletrônico', 6), ('patrícia peck', 8),
            ('ronaldo lemos', 7), ('lei geral de proteção de dados', 9)
        ]
    }
    
    # Calcular pontuação para cada área
    pontuacoes = {}
    for area, termos in mapa_areas.items():
        pontuacao_total = 0
        
        for termo, peso in termos:
            termo_norm = _norm(termo)
            
            # Buscar no texto completo
            if termo_norm in amostra:
                pontuacao_total += peso
            
            # Bonificação extra se aparecer no título/autor (primeiras linhas)
            if termo_norm in titulo_autor:
                pontuacao_total += peso * 1.5  # 50% de bônus para título/autor
        
        if pontuacao_total > 0:
            pontuacoes[area] = pontuacao_total
    
    # Retornar área com maior pontuação
    if pontuacoes:
        melhor_area = max(pontuacoes, key=pontuacoes.get)
        melhor_score = pontuacoes[melhor_area]
        
        # Log de debug para acompanhar classificação
        logging.debug(f"🎯 Classificação: {melhor_area} (score: {melhor_score})")
        
        return melhor_area
    
    return 'Geral'

# =========================
# CONFIGURAÇÃO DE EMBEDDINGS ROBUSTA
# =========================
class VoyageEmbeddingFunction:
    """Adapter simples para Voyage AI embeddings via HTTP.
    Requer 'requests' instalado quando provider='voyage' for utilizado.
    """
    def __init__(self, api_key: str, model: str, timeout: float = 30.0):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def __call__(self, inputs: List[str]) -> List[List[float]]:
        try:
            import requests  # type: ignore
        except Exception:
            raise RuntimeError("Pacote 'requests' não instalado. Instale para usar provider 'voyage'.")

        response = requests.post(
            "https://api.voyageai.com/v1/embeddings",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={"model": self.model, "input": inputs},
            timeout=self.timeout,
        )
        if response.status_code >= 400:
            raise RuntimeError(f"Voyage AI erro {response.status_code}: {response.text}")
        data = response.json()
        vectors = [item.get("embedding") for item in data.get("data", [])]
        if len(vectors) != len(inputs):
            raise RuntimeError("Voyage AI retornou quantidade de embeddings diferente do solicitado")
        return vectors

def normalizar_variaveis_ambiente() -> None:
    """Normaliza e valida variáveis de ambiente"""
    # Criar mapeamento de precedência para OpenAI
    chaves_openai = ["RAG_OPENAI_API_KEY", "CHROMA_OPENAI_API_KEY", "OPENAI_API_KEY"]
    for chave in chaves_openai:
        valor = os.getenv(chave)
        if valor:
            os.environ["RAG_OPENAI_API_KEY"] = valor
            os.environ["CHROMA_OPENAI_API_KEY"] = valor
            break
    
    # Criar mapeamento de precedência para Voyage AI
    chaves_voyage = ["RAG_VOYAGEAI_API_KEY", "CHROMA_VOYAGEAI_API_KEY", "VOYAGE_API_KEY"]
    for chave in chaves_voyage:
        valor = os.getenv(chave)
        if valor:
            os.environ["RAG_VOYAGEAI_API_KEY"] = valor
            os.environ["CHROMA_VOYAGEAI_API_KEY"] = valor
            break

def resolver_embedder(provider: str = "auto", model: str = "text-embedding-3-small") -> EmbeddingResult:
    """Resolve configuração de embedding.

    Regra auto (pedido do usuário):
    - Se existir API da OpenAI, usa OpenAI (text-embedding-3-small por padrão)
    - Se NÃO houver API da OpenAI, usa local (sentence-transformers)
    - Voyage AI só é usado quando explicitamente solicitado com provider="voyage"
    """
    
    if provider.lower() == "auto":
        openai_key = (os.getenv("RAG_OPENAI_API_KEY") or 
                      os.getenv("CHROMA_OPENAI_API_KEY") or 
                      os.getenv("OPENAI_API_KEY"))
        if openai_key:
            try:
                return _configurar_openai_embedding("text-embedding-3-small")
            except Exception as e:
                logging.warning(f"OpenAI indisponível: {e}. Usando embedding local.")
        # Sem chave ou erro: usa local diretamente
        return _configurar_local_embedding("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    
    elif provider.lower() == "openai":
        return _configurar_openai_embedding(model)
    elif provider.lower() == "voyage":
        return _configurar_voyage_embedding(model)
    else:
        return _configurar_local_embedding(model)

def _configurar_openai_embedding(model: str) -> EmbeddingResult:
    """Configura embedding OpenAI"""
    api_key = os.getenv("RAG_OPENAI_API_KEY") or os.getenv("CHROMA_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        raise ValueError("Chave API OpenAI não encontrada. Configure RAG_OPENAI_API_KEY")
    
    try:
        embedder = embedding_functions.OpenAIEmbeddingFunction(
            api_key=api_key,
            model_name=model
        )
        
        # Determinar limites baseados no modelo
        if "ada-002" in model:
            max_tokens = 8191
        elif "3-small" in model:
            max_tokens = 8191
        elif "3-large" in model:
            max_tokens = 8191
        else:
            max_tokens = 8000  # Conservador
        
        return EmbeddingResult(
            embedder=embedder,
            provider="openai",
            model=model,
            max_tokens=max_tokens,
            token_estimator=lambda x: estimar_tokens_texto(x, "cl100k_base")
        )
        
    except Exception as e:
        logging.error(f"Erro ao configurar OpenAI embedding: {e}")
        raise

def _configurar_voyage_embedding(model: str) -> EmbeddingResult:
    """Configura embedding Voyage AI"""
    api_key = os.getenv("RAG_VOYAGEAI_API_KEY") or os.getenv("CHROMA_VOYAGEAI_API_KEY") or os.getenv("VOYAGE_API_KEY")
    
    if not api_key:
        raise ValueError("Chave API Voyage AI não encontrada. Configure RAG_VOYAGEAI_API_KEY")
    
    try:
        # Adapter nativo para Voyage AI via HTTP
        embedder = VoyageEmbeddingFunction(api_key=api_key, model=model)
        
        return EmbeddingResult(
            embedder=embedder,
            provider="voyage",
            model=model,
            max_tokens=4000,  # Voyage AI é mais restritivo
            token_estimator=lambda x: estimar_tokens_texto(x, "cl100k_base")
        )
        
    except Exception as e:
        logging.error(f"Erro ao configurar Voyage AI embedding: {e}")
        raise

def _configurar_local_embedding(model: str) -> EmbeddingResult:
    """Configura embedding local (sentence-transformers)"""
    try:
        embedder = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=model
        )
        
        return EmbeddingResult(
            embedder=embedder,
            provider="local",
            model=model,
            max_tokens=512,  # Sentence transformers tipicamente têm limite menor
            token_estimator=lambda x: len(x.split())  # Estimativa simples para modelos locais
        )
        
    except Exception as e:
        logging.error(f"Erro ao configurar embedding local: {e}")
        raise

# =========================
# INSERÇÃO ROBUSTA COM RETRY
# =========================
def processar_lote_chunks_robusto(lote: List[Dict], collection, embedding_result: EmbeddingResult) -> Tuple[int, int]:
    """
    Processa lote de chunks com retry robusto e backoff exponencial
    Retorna: (sucessos, erros)
    """
    if not lote:
        return 0, 0
    
    ids = [item['id'] for item in lote]
    docs = [item['documento'] for item in lote]
    metas = [item['metadados'] for item in lote]
    
    # Verificar limites de token
    tokens_total = calcular_tokens_lote(docs)
    if tokens_total > MAX_TOKENS_PER_REQUEST:
        logging.warning(f"Lote muito grande ({tokens_total} tokens), dividindo...")
        return _processar_lote_dividido(lote, collection, embedding_result)
    
    # Tentar inserção com retry
    delay = INITIAL_RETRY_DELAY
    last_exception = None
    
    for attempt in range(1, MAX_BATCH_RETRIES + 1):
        try:
            logging.debug(f"Tentativa {attempt}/{MAX_BATCH_RETRIES} para lote de {len(lote)} chunks")
            
            collection.upsert(
                ids=ids,
                documents=docs,
                metadatas=metas
            )
            
            logging.info(f"✅ Lote inserido com sucesso na tentativa {attempt}")
            return len(lote), 0
            
        except Exception as e:
            last_exception = e
            erro_msg = str(e).lower()
            
            # Verificar se é erro de limite de tokens
            if "max_tokens" in erro_msg or "token" in erro_msg:
                logging.warning(f"Limite de tokens atingido, dividindo lote...")
                return _processar_lote_dividido(lote, collection, embedding_result)
            
            # Para outros erros, fazer retry com backoff
            if attempt < MAX_BATCH_RETRIES:
                logging.warning(f"⚠️ Tentativa {attempt} falhou: {e}. Retry em {delay:.2f}s...")
                time.sleep(delay)
                delay = min(delay * BACKOFF_MULTIPLIER, MAX_RETRY_DELAY)
            else:
                logging.error(f"❌ Lote falhou após {MAX_BATCH_RETRIES} tentativas: {e}")
    
    # Se chegou aqui, todas as tentativas de lote falharam
    # Última tentativa: inserção individual
    logging.warning("🔄 Fallback: inserção individual de chunks")
    return _inserir_chunks_individuais(lote, collection)

def _processar_lote_dividido(lote: List[Dict], collection, embedding_result: EmbeddingResult) -> Tuple[int, int]:
    """Divide lote que é muito grande"""
    meio = len(lote) // 2
    if meio == 0:
        # Lote de 1 item que ainda é muito grande - erro crítico
        logging.error(f"❌ Chunk individual muito grande para processar: {lote[0]['id']}")
        return 0, 1
    
    parte1 = lote[:meio]
    parte2 = lote[meio:]
    
    sucessos1, erros1 = processar_lote_chunks_robusto(parte1, collection, embedding_result)
    sucessos2, erros2 = processar_lote_chunks_robusto(parte2, collection, embedding_result)
    
    return sucessos1 + sucessos2, erros1 + erros2

def _inserir_chunks_individuais(lote: List[Dict], collection) -> Tuple[int, int]:
    """Insere chunks individualmente como último recurso"""
    sucessos = 0
    erros = 0
    
    for item in lote:
        try:
            collection.upsert(
                ids=[item['id']],
                documents=[item['documento']],
                metadatas=[item['metadados']]
            )
            sucessos += 1
        except Exception as e:
            logging.error(f"❌ Falha ao inserir chunk individual {item['id']}: {e}")
            erros += 1
    
    logging.info(f"📊 Inserção individual: {sucessos}/{len(lote)} sucessos")
    return sucessos, erros

# =========================
# PROCESSAMENTO DE PDFs
# =========================
def extrair_conteudo_completo(filepath: str, config, force_ocr: bool = False) -> Tuple[str, str, List[int]]:
    """Extrai conteúdo completo do PDF com múltiplas estratégias"""
    metodos = ['pymupdf', 'pypdf', 'pdfplumber']
    if config.enable_ocr or force_ocr:
        metodos.append('ocr')
    
    melhor_texto = ""
    melhor_metodo = "nenhum"
    page_starts = []
    
    for metodo in metodos:
        try:
            if metodo == 'pymupdf':
                texto, starts = _extrair_pymupdf(filepath)
            elif metodo == 'pypdf':
                texto, starts = _extrair_pypdf(filepath)
            elif metodo == 'pdfplumber':
                texto, starts = _extrair_pdfplumber(filepath)
            elif metodo == 'ocr':
                texto, starts = _extrair_ocr(filepath, config)
            else:
                continue
            
            # Normaliza texto extraído antes de avaliar suficiência e chunking
            texto = normalizar_texto(texto)

            if texto_suficiente(texto):
                if len(texto) > len(melhor_texto):
                    melhor_texto = texto
                    melhor_metodo = metodo
                    page_starts = starts
                    
                    # Se PyMuPDF deu bom resultado, usar ele
                    if metodo == 'pymupdf' and len(texto) > 1000:
                        break
        
        except Exception as e:
            logging.warning(f"Método {metodo} falhou para {filepath}: {e}")
            continue
    
    return melhor_texto, melhor_metodo, page_starts

def _extrair_pymupdf(filepath: str) -> Tuple[str, List[int]]:
    """Extração via PyMuPDF com marcadores de página"""
    texto_partes = []
    page_starts = [0]
    
    with fitz.open(filepath) as doc:
        if getattr(doc, "needs_pass", False) or getattr(doc, "is_encrypted", False):
            try:
                doc.authenticate("")
            except Exception:
                pass
        
        for i, page in enumerate(doc):
            texto_pagina = page.get_text()
            if texto_pagina.strip():
                if i > 0:
                    texto_partes.append(f"\n===PAG_{i+1}===\n")
                texto_partes.append(texto_pagina)
                page_starts.append(len(''.join(texto_partes)))
    
    return ''.join(texto_partes), page_starts[:-1]

def _extrair_pypdf(filepath: str) -> Tuple[str, List[int]]:
    """Extração via pypdf com marcadores de página"""
    texto_partes = []
    page_starts = [0]
    
    reader = pypdf.PdfReader(filepath)
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception:
            pass
    
    for i, page in enumerate(reader.pages):
        texto_pagina = page.extract_text()
        if texto_pagina and texto_pagina.strip():
            if i > 0:
                texto_partes.append(f"\n===PAG_{i+1}===\n")
            texto_partes.append(texto_pagina)
            page_starts.append(len(''.join(texto_partes)))
    
    return ''.join(texto_partes), page_starts[:-1]

def _extrair_pdfplumber(filepath: str) -> Tuple[str, List[int]]:
    """Extração via pdfplumber com marcadores de página"""
    texto_partes = []
    page_starts = [0]
    
    with pdfplumber.open(filepath) as pdf:
        for i, page in enumerate(pdf.pages):
            texto_pagina = page.extract_text()
            if texto_pagina and texto_pagina.strip():
                if i > 0:
                    texto_partes.append(f"\n===PAG_{i+1}===\n")
                texto_partes.append(texto_pagina)
                page_starts.append(len(''.join(texto_partes)))
    
    return ''.join(texto_partes), page_starts[:-1]

def _extrair_ocr(filepath: str, config) -> Tuple[str, List[int]]:
    """Extração via OCR (se disponível)"""
    if not HAVE_TESSERACT:
        raise Exception("Tesseract não disponível")
    
    texto_partes = []
    page_starts = [0]
    
    with fitz.open(filepath) as doc:
        max_pages = getattr(config, 'ocr_max_pages', None) or doc.page_count
        zoom = getattr(config, 'ocr_zoom', 2.0)
        lang = getattr(config, 'ocr_lang', 'por+eng')
        
        for i in range(min(max_pages, doc.page_count)):
            try:
                page = doc[i]
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                
                img_data = pix.tobytes("ppm")
                img = Image.open(io.BytesIO(img_data))
                
                texto_pagina = pytesseract.image_to_string(img, lang=lang)
                
                if texto_pagina.strip():
                    if i > 0:
                        texto_partes.append(f"\n===PAG_{i+1}===\n")
                    texto_partes.append(texto_pagina)
                    page_starts.append(len(''.join(texto_partes)))
                
            except Exception as e:
                logging.warning(f"OCR falhou na página {i+1}: {e}")
                continue
    
    return ''.join(texto_partes), page_starts[:-1]

def pagina_por_indice(indice: int, page_starts: List[int]) -> Optional[int]:
    """Retorna número da página baseado no índice no texto"""
    if not page_starts:
        return None
    
    # Busca binária para encontrar a página
    pagina = bisect.bisect_right(page_starts, indice)
    return max(1, pagina)

# =========================
# CHUNKING ADAPTATIVO AVANÇADO
# =========================
def detectar_estrutura_e_escolher_chunk(texto: str, titulo: str = "", modelo: str = "gpt-4") -> dict:
    """Detecta estrutura do documento e escolhe tamanho de chunk ideal"""
    
    info = {
        'tamanho_chunk': CHUNK_MEDIO,
        'categoria': 'medio',
        'razao': 'padrão',
        'estrutura_detectada': []
    }
    
    if not texto:
        return info
    
    # Análise de estrutura
    estruturas = []
    
    # Detectar capítulos
    capitulos = len(re.findall(r'\bcapítulo\s+\d+', texto, re.IGNORECASE))
    if capitulos > 0:
        estruturas.append(f'{capitulos} capítulos')
    
    # Detectar seções
    secoes = len(re.findall(r'\bse[çc][ãa]o\s+\d+', texto, re.IGNORECASE))
    if secoes > 0:
        estruturas.append(f'{secoes} seções')
    
    # Detectar artigos (legal)
    artigos = len(re.findall(r'\bart\.?\s+\d+', texto, re.IGNORECASE))
    if artigos > 10:
        estruturas.append(f'{artigos} artigos')
    
    # Detectar parágrafos numerados
    paragrafos = len(re.findall(r'^\s*\d+\.|^\s*[a-z]\)', texto, re.MULTILINE))
    if paragrafos > 20:
        estruturas.append(f'{paragrafos} parágrafos numerados')
    
    info['estrutura_detectada'] = estruturas
    
    # Determinar tamanho baseado no tipo de documento
    titulo_norm = _norm(titulo)
    texto_norm = _norm(texto[:5000])  # Analisa início
    
    # Documentos legais (muitos artigos) -> chunks pequenos
    if artigos > 50 or 'código' in titulo_norm or 'lei' in titulo_norm:
        info.update({
            'tamanho_chunk': CHUNK_PEQUENO,
            'categoria': 'pequeno',
            'razao': 'documento legal com muitos artigos'
        })
    
    # Manuais/cursos extensos -> chunks grandes
    elif ('manual' in titulo_norm or 'curso' in titulo_norm or 
          'tratado' in titulo_norm or len(texto) > 500000):
        info.update({
            'tamanho_chunk': CHUNK_GRANDE,
            'categoria': 'grande',
            'razao': 'manual/curso extenso'
        })
    
    # Textos com muita estruturação -> chunks médios
    elif len(estruturas) >= 2:
        info.update({
            'categoria': 'medio',
            'razao': f'estruturado: {", ".join(estruturas)}'
        })
    
    return info

def fragmentar_texto_inteligente(texto: str, tamanho_chunk: int, sobreposicao: int = 150, retornar_indices: bool = False) -> List:
    """Fragmenta texto de forma inteligente respeitando estrutura"""
    if not texto:
        return []
    
    chunks = []
    inicio = 0
    texto_len = len(texto)
    
    while inicio < texto_len:
        fim = min(inicio + tamanho_chunk, texto_len)
        
        # Se não é o último chunk, tentar quebrar em ponto natural
        if fim < texto_len:
            # Procurar quebras naturais na última parte do chunk
            busca_inicio = max(inicio + tamanho_chunk - 200, inicio)
            busca_fim = min(fim + 100, texto_len)
            trecho_busca = texto[busca_inicio:busca_fim]
            
            # Padrões de quebra (em ordem de preferência)
            padroes_quebra = [
                r'\n\s*(?:capítulo|se[çc][ãa]o)\s+\d+',  # Início de capítulo/seção
                r'\n\s*art\.?\s+\d+',  # Artigo legal
                r'\n\s*\d+\.',  # Parágrafo numerado
                r'\n\s*[a-z]\)',  # Item de lista
                r'\n\s*[-•]',  # Item de lista com marcador
                r'\n\n',  # Parágrafo vazio
                r'\.',  # Final de sentença
            ]
            
            melhor_pos = None
            for padrao in padroes_quebra:
                matches = list(re.finditer(padrao, trecho_busca, re.IGNORECASE))
                if matches:
                    # Pegar a última ocorrência
                    match = matches[-1]
                    pos_relativa = match.end()
                    pos_absoluta = busca_inicio + pos_relativa
                    
                    # Verificar se a posição é válida
                    if inicio + 200 <= pos_absoluta <= fim:
                        melhor_pos = pos_absoluta
                        break
            
            if melhor_pos:
                fim = melhor_pos
        
        chunk_texto = texto[inicio:fim].strip()
        
        if chunk_texto:
            if retornar_indices:
                chunks.append((inicio, fim, chunk_texto))
            else:
                chunks.append(chunk_texto)
        
        # Calcular próximo início com sobreposição
        if fim >= texto_len:
            break
        
        inicio = max(fim - sobreposicao, inicio + 1)
    
    return chunks

# =========================
# VALIDAÇÃO DE JSON
# =========================
def validar_json_estrutura(json_path: str) -> Tuple[bool, str, dict]:
    """Valida estrutura do JSON antes da transferência"""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            dados = json.load(f)
        
        # Estatísticas de validação
        stats = {
            'total_livros': 0,
            'total_chunks': 0,
            'livros_validos': 0,
            'chunks_validos': 0,
            'problemas': []
        }
        
        if not isinstance(dados, dict):
            return False, "JSON deve ser um dicionário", stats
        
        stats['total_livros'] = len(dados)
        
        for filename, dados_livro in dados.items():
            if not isinstance(dados_livro, dict):
                stats['problemas'].append(f"Livro {filename}: dados inválidos")
                continue
            
            if 'chunks' not in dados_livro:
                stats['problemas'].append(f"Livro {filename}: sem chunks")
                continue
            
            chunks = dados_livro['chunks']
            if not isinstance(chunks, list):
                stats['problemas'].append(f"Livro {filename}: chunks não é lista")
                continue
            
            stats['total_chunks'] += len(chunks)
            stats['livros_validos'] += 1
            
            # Validar chunks
            for i, chunk in enumerate(chunks):
                if not isinstance(chunk, dict):
                    stats['problemas'].append(f"Livro {filename}, chunk {i}: formato inválido")
                    continue
                
                if 'texto' not in chunk or not chunk['texto']:
                    stats['problemas'].append(f"Livro {filename}, chunk {i}: sem texto")
                    continue
                
                if 'metadados' not in chunk:
                    stats['problemas'].append(f"Livro {filename}, chunk {i}: sem metadados")
                    continue
                
                stats['chunks_validos'] += 1
        
        # Verificar se há dados suficientes
        if stats['chunks_validos'] == 0:
            return False, "Nenhum chunk válido encontrado", stats
        
        if len(stats['problemas']) > stats['total_chunks'] * 0.1:  # Mais de 10% de problemas
            return False, f"{len(stats['problemas'])} problemas encontrados", stats
        
        return True, "JSON válido", stats
        
    except json.JSONDecodeError as e:
        return False, f"JSON mal formado: {e}", {}
    except Exception as e:
        return False, f"Erro ao validar: {e}", {}

# =========================
# GESTÃO DE MEMÓRIA
# =========================
def limpar_memoria(forcar: bool = False) -> None:
    """Limpa memória de forma eficiente"""
    # Sempre coletar garbage; se forçar, apenas loga explicitamente
    gc.collect()
    if forcar:
        logging.debug("🧹 Limpeza de memória forçada")

# =========================
# ARGUMENTOS
# =========================
def parse_args():
    """Parser de argumentos robusto"""
    parser = argparse.ArgumentParser(
        description="RAG Jurídico - Sistema Unificado e Robusto",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  # Processamento básico com embeddings locais
  python3 script_ingestor_ROBUSTO.py
  
  # Com OpenAI embeddings
  python3 script_ingestor_ROBUSTO.py --embed-provider openai --embed-model text-embedding-3-small
  
  # Com Voyage AI
  python3 script_ingestor_ROBUSTO.py --embed-provider voyage --embed-model voyage-large-2
  
  # Modo debug
  python3 script_ingestor_ROBUSTO.py --debug
  
  # Apenas transferir JSON existente
  python3 script_ingestor_ROBUSTO.py --json-only
        """
    )
    
    # Caminhos
    parser.add_argument("--root", type=str, default=CAMINHO_PASTA_RAIZ, 
                       help="Diretório raiz dos PDFs")
    parser.add_argument("--chroma-path", type=str, default=CHROMA_DATA_PATH,
                       help="Caminho do ChromaDB")
    parser.add_argument("--collection", type=str, default=NOME_COLECAO_BASE,
                       help="Nome da coleção ChromaDB")
    parser.add_argument("--json-path", type=str, default=JSON_PATH,
                       help="Caminho do arquivo JSON")
    parser.add_argument("--env-file", type=str, default=None,
                       help="Arquivo .env a carregar (default: ENV_FILE ou config_producao.env)")
    
    # Embeddings
    parser.add_argument("--embed-provider", type=str, default="auto",
                       choices=["auto", "local", "openai", "voyage"],
                       help="Provider de embeddings (auto → tenta OpenAI, depois Voyage e por fim local)")
    parser.add_argument("--embed-model", type=str, 
                       default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                       help="Modelo de embedding")
    
    # Chunks
    parser.add_argument("--chunk-small", type=int, default=CHUNK_PEQUENO,
                       help="Tamanho de chunk pequeno")
    parser.add_argument("--chunk-medium", type=int, default=CHUNK_MEDIO,
                       help="Tamanho de chunk médio")
    parser.add_argument("--chunk-large", type=int, default=CHUNK_GRANDE,
                       help="Tamanho de chunk grande")
    parser.add_argument("--overlap", type=int, default=SOBREPOSICAO_PADRAO,
                       help="Sobreposição entre chunks")
    
    # Lotes e performance
    parser.add_argument("--max-tokens", type=int, default=MAX_TOKENS_PER_REQUEST,
                       help="Máximo de tokens por lote")
    parser.add_argument("--max-batch-size", type=int, default=MAX_BATCH_SIZE,
                       help="Tamanho máximo de lote")
    
    # PCA e HNSW
    parser.add_argument("--use-pca", action="store_true",
                        help="Reduzir dimensão via PCA antes de inserir no Chroma")
    parser.add_argument("--pca-dim", type=int, default=384,
                        help="Dimensão alvo do PCA (ex.: 256–512)")
    parser.add_argument("--pca-sample", type=int, default=50000,
                        help="Amostra de chunks para ajustar PCA")
    parser.add_argument("--new-collection-suffix", type=str, default="pca",
                        help="Sufixo para nova coleção PCA")
    
    # HNSW tuning (apenas coleção nova)
    parser.add_argument("--hnsw-m", type=int, default=32,
                        help="HNSW M (nº conexões por nó)")
    parser.add_argument("--hnsw-efc", type=int, default=300,
                        help="HNSW efConstruction (construção)")
    parser.add_argument("--hnsw-efs", type=int, default=96,
                        help="HNSW efSearch (busca)")
    
    # Modos
    parser.add_argument("--json-only", action="store_true",
                       help="Apenas transferir JSON existente para ChromaDB")
    parser.add_argument("--enable-ocr", action="store_true",
                       help="Ativar OCR para PDFs escaneados")
    parser.add_argument("--ocr-lang", type=str, default="por+eng",
                       help="Idiomas para OCR (padrão: por+eng)")
    parser.add_argument("--ocr-zoom", type=float, default=2.0,
                       help="Zoom para OCR (padrão: 2.0)")
    parser.add_argument("--debug", action="store_true",
                       help="Modo debug com logs detalhados")
    parser.add_argument("--dry-run", action="store_true",
                       help="Execução de teste (não processa)")

    # Enriquecimento ABNT
    parser.add_argument("--enrich-abnt", action="store_true",
                       help="Gerar/atualizar referência ABNT quando ausente durante a transferência do JSON")
    parser.add_argument("--post-enrich-collection", action="store_true",
                       help="Após a transferência, varrer a coleção e atualizar metadados ABNT ausentes")
    parser.add_argument("--only-post-enrich", action="store_true",
                       help="Não transfere JSON; apenas conecta na coleção alvo e executa varredura ABNT pós-processamento")
    parser.add_argument("--abnt-access-date", type=str, default=None,
                       help="Data de acesso (YYYY-MM-DD) a usar nas referências ABNT; default: hoje")
    
    return parser.parse_args()

# =========================
# FUNÇÃO PRINCIPAL SIMPLIFICADA
# =========================
def main():
    """Função principal unificada e robusta"""
    # Carregar variáveis de ambiente do arquivo .env (parametrizável via ENV_FILE)
    env_file = os.getenv("ENV_FILE", "config_producao.env")
    load_dotenv(env_file)

    # Parse argumentos
    args = parse_args()
    # Se foi fornecido --env-file, sobrepõe a escolha anterior
    if getattr(args, "env_file", None):
        load_dotenv(args.env_file)
    
    # Configurar logging
    configurar_logging(args.debug)
    logging.info("🚀 Iniciando RAG Jurídico - Sistema Unificado e Robusto")
    
    # Normalizar ambiente
    normalizar_variaveis_ambiente()
    
    # Dry run
    if args.dry_run:
        logging.info("🔍 Modo dry-run - validando configuração...")
        if _validar_configuracao(args):
            logging.info("✅ Configuração válida")
            return True
        else:
            logging.error("❌ Configuração inválida")
            return False
    
    try:
        # Configurar embedding
        embedding_result = resolver_embedder(args.embed_provider, args.embed_model)
        logging.info(f"📦 Embedding configurado: {embedding_result.provider}/{embedding_result.model}")
        
        # Conectar ao ChromaDB
        os.makedirs(args.chroma_path, exist_ok=True)
        client = chromadb.PersistentClient(path=args.chroma_path)
        
        if args.use_pca:
            new_name = f"{args.collection}_{args.new_collection_suffix}{args.pca_dim}"
            collection = client.get_or_create_collection(
                name=new_name,
                # sem embedding_function: vamos inserir vetores já reduzidos (PCA)
                metadata={
                    "hnsw:space": "cosine",
                    "hnsw:M": args.hnsw_m,
                    "hnsw:construction_ef": args.hnsw_efc,
                    "hnsw:search_ef": args.hnsw_efs
                }
            )
            logging.info(f"📚 Coleção PCA/HNSW criada: {new_name}")
        else:
            collection = client.get_or_create_collection(
                name=args.collection,
                embedding_function=embedding_result.embedder,
                metadata={"hnsw:space": "cosine"}
            )
            logging.info(f"📚 Coleção padrão: {args.collection}")
        
        # Verificar se é apenas transferência JSON
        if args.only_post_enrich:
            # Apenas varrer a coleção já existente e enriquecer ABNT
            target_name = f"{args.collection}_{args.new_collection_suffix}{args.pca_dim}" if args.use_pca else args.collection
            collection = client.get_collection(target_name)
            _enriquecer_abnt_na_colecao(collection, args)
            return True
        
        if args.json_only:
            if not os.path.exists(args.json_path):
                logging.error(f"❌ Arquivo JSON não encontrado: {args.json_path}")
                return False
            
            sucesso = transferir_json_para_chromadb_robusto(
                args.json_path, collection, embedding_result, args
            )
            return sucesso
        
        # Processamento completo: PDF → JSON → ChromaDB
        logging.info("🔄 Iniciando processamento completo...")
        
        # Etapa 1: PDFs → JSON
        if not os.path.exists(args.json_path):
            logging.info(f"📁 Processando PDFs de {args.root} para {args.json_path}")
            sucesso_pdf = processar_pdfs_para_json(args.root, args, embedding_result)
            if not sucesso_pdf:
                logging.error("❌ Falha no processamento de PDFs")
                return False
        else:
            logging.info(f"📝 JSON já existe: {args.json_path}")
        
        # Etapa 2: JSON → ChromaDB
        print("PROGRESS: Iniciando Fase 2/2: Vetorização e armazenamento no banco de dados.")
        sucesso = transferir_json_para_chromadb_robusto(
            args.json_path, collection, embedding_result, args
        )
        if sucesso:
            print("PROGRESS: Processo RAG concluído com sucesso!")
        return sucesso
        
        return True
        
    except Exception as e:
        logging.error(f"❌ Erro crítico: {e}")
        logging.debug(traceback.format_exc())
        return False

def processar_pdfs_para_json(root_dir: str, args, embedding_result: EmbeddingResult) -> bool:
    """Processa PDFs para JSON usando configurações robustas"""
    
    if not os.path.isdir(root_dir):
        logging.error(f"❌ Diretório não encontrado: {root_dir}")
        return False
    
    # Criar configuração de processamento
    config = ProcessingConfig(args)
    
    # Buscar PDFs
    pdf_files = []
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            if file.lower().endswith('.pdf'):
                pdf_files.append(os.path.join(root, file))
    
    logging.info(f"📊 Total de PDFs encontrados: {len(pdf_files)}")
    
    if not pdf_files:
        logging.error("❌ Nenhum PDF encontrado")
        return False
    
    dados_livros = {}
    stats = {'processados': 0, 'sucessos': 0, 'erros': 0, 'total_chunks': 0}
    cache_rows = []
    
    for i, file_path in enumerate(pdf_files):
            stats['processados'] += 1
            
            try:
                filename = os.path.basename(file_path)
                rel_path = os.path.relpath(file_path, root_dir)
                print(f"PROGRESS: Processando arquivo {i + 1}/{len(pdf_files)}: {filename[:40]}...")
                
                # Extrair metadados
                meta_nome = extrair_metadados_nome_arquivo(filename)
                meta_pdf = extrair_metadados_pdf(file_path)
                
                # Extrair conteúdo
                texto_completo, metodo_usado, page_starts = extrair_conteudo_completo(
                    file_path, config, force_ocr=False
                )
                # Fallback automático para OCR se disponível
                if not texto_suficiente(texto_completo) and HAVE_TESSERACT:
                    texto_completo, metodo_usado, page_starts = extrair_conteudo_completo(
                        file_path, config, force_ocr=True
                    )
                
                if not texto_suficiente(texto_completo):
                    logging.warning(f"⚠️ Texto insuficiente: {filename}")
                    stats['erros'] += 1
                    continue
                
                # Classificar área - lógica melhorada
                area_path = classificar_area_direito_por_path(rel_path)
                area_conteudo = classificar_area_direito_por_conteudo(texto_completo)
                
                # Lógica inteligente de escolha:
                # 1. Se o conteúdo detectou área específica diferente de "Geral", usar ela
                # 2. Senão, usar área do path se não for "Geral"
                # 3. Por último, usar "Geral"
                if area_conteudo != 'Geral':
                    area_final = area_conteudo
                elif area_path != 'Geral':
                    area_final = area_path
                else:
                    area_final = 'Geral'
                
                logging.debug(f"📂 Classificação: Path='{area_path}', Conteúdo='{area_conteudo}', Final='{area_final}'")
                
                # Metadados consolidados
                primeira_pagina_txt = (
                    texto_completo.split("===PAG_2===")[0]
                    if "===PAG_2===" in texto_completo
                    else texto_completo[:5000]
                )
                info_pp = extrair_info_primeira_pagina_via_texto(primeira_pagina_txt)
                metadados_final = {
                    **meta_nome,
                    **meta_pdf,
                    **info_pp,
                    'area_direito': area_final,
                    'metodo_extracao': metodo_usado,
                    'arquivo_path': rel_path
                }
                
                # Gerar metadados ABNT
                try:
                    doc_meta_abnt = {
                        "type": inferir_tipo_documento(metadados_final),
                        "authors": [metadados_final.get('autor_pdf') or ""],
                        "title": metadados_final.get('titulo_pdf') or metadados_final.get('titulo_arquivo'),
                        "place": metadados_final.get('local_pagina') or "",
                        "publisher": metadados_final.get('editora_pagina') or "",
                        "year": metadados_final.get('ano_arquivo') or metadados_final.get('ano_pagina') or "",
                        "doi": metadados_final.get('doi') or "",
                        "url": metadados_final.get('url') or "",
                        "access_date": datetime.date.today().isoformat(),
                        "legal_fields": metadados_final.get('legal_fields') or {}
                    }
                    abnt_ref, abnt_key = montar_referencia_abnt(doc_meta_abnt)
                    metadados_final['abnt_reference'] = abnt_ref
                    metadados_final['abnt_citation_key'] = abnt_key
                    logging.debug(f"📖 ABNT ref: {abnt_ref[:100]}...")
                except Exception as e:
                    logging.warning(f"⚠️ Erro ao gerar metadados ABNT: {e}")
                    metadados_final['abnt_reference'] = ""
                    metadados_final['abnt_citation_key'] = ""
                
                # Chunking adaptativo
                info_doc = detectar_estrutura_e_escolher_chunk(
                    texto_completo, metadados_final.get('titulo_arquivo', '')
                )
                
                overlap = max(args.overlap if hasattr(args, 'overlap') else SOBREPOSICAO_PADRAO, 
                             int(0.15 * info_doc['tamanho_chunk']))
                
                chunks_com_indices = fragmentar_texto_inteligente(
                    texto_completo, info_doc['tamanho_chunk'], 
                    sobreposicao=overlap, retornar_indices=True
                )
                
                # Preparar chunks
                chunks_preparados = []
                for i, (ini, fim, chunk_txt) in enumerate(chunks_com_indices):
                    pag_ini = pagina_por_indice(ini, page_starts)
                    pag_fim = pagina_por_indice(max(fim-1, ini), page_starts)
                    
                    meta_chunk = metadados_final.copy()
                    meta_chunk.update({
                        'chunk_index': i + 1,
                        'chunk_inicio': ini,
                        'chunk_fim': fim,
                        'pagina_inicial': pag_ini,
                        'pagina_final': pag_fim,
                        'tamanho_chunk_usado': info_doc['tamanho_chunk'],
                        'sobreposicao_usada': overlap,
                        'categoria_chunk': info_doc['categoria'],
                        'abnt_reference': metadados_final['abnt_reference'],
                        'abnt_citation_key': metadados_final['abnt_citation_key'],
                        'doc_sha': hash_arquivo(file_path),
                        'rel_path': rel_path,
                    })
                    
                    chunks_preparados.append({
                        'texto': chunk_txt,
                        'metadados': meta_chunk
                    })
                
                dados_livros[filename] = {
                    'metadados_documento': metadados_final,
                    'chunks': chunks_preparados,
                    'stats': {
                        'total_chunks': len(chunks_preparados),
                        'caracteres_total': len(texto_completo),
                        'metodo_extracao': metodo_usado
                    }
                }

                # Registro em cache para reprocessamento incremental
                try:
                    mtime = os.path.getmtime(file_path)
                except Exception:
                    mtime = None
                cache_rows.append({
                    'file_name': filename,
                    'rel_path': rel_path,
                    'doc_sha': hash_arquivo(file_path),
                    'mtime': mtime,
                    'total_chunks': len(chunks_preparados)
                })
                
                stats['sucessos'] += 1
                stats['total_chunks'] += len(chunks_preparados)
                
            except Exception as e:
                logging.error(f"❌ Erro ao processar {file_path}: {e}")
                stats['erros'] += 1
                continue
    
    # Salvar JSON
    try:
        with open(args.json_path, 'w', encoding='utf-8') as f:
            json.dump(dados_livros, f, ensure_ascii=False, indent=2)
        # Grava cache CSV simples
        try:
            os.makedirs(os.path.dirname(CACHE_CSV_PATH) or '.', exist_ok=True)
            import csv as _csv
            with open(CACHE_CSV_PATH, 'w', newline='', encoding='utf-8') as cf:
                writer = _csv.DictWriter(cf, fieldnames=['file_name','rel_path','doc_sha','mtime','total_chunks'])
                writer.writeheader()
                for row in cache_rows:
                    writer.writerow(row)
            logging.info(f"🗂️ Cache CSV salvo em {CACHE_CSV_PATH}")
        except Exception as e:
            logging.warning(f"Falha ao salvar cache CSV: {e}")
        
        logging.info(f"""
🎉 === PROCESSAMENTO PDF CONCLUÍDO ===
📊 Processados: {stats['processados']}
✅ Sucessos: {stats['sucessos']}
❌ Erros: {stats['erros']}
📝 Total de chunks: {stats['total_chunks']}
💾 JSON salvo: {args.json_path}
        """)
        
        return stats['sucessos'] > 0
        
    except Exception as e:
        logging.error(f"❌ Erro ao salvar JSON: {e}")
        return False

def transferir_json_para_chromadb_robusto(json_path: str, collection, embedding_result: EmbeddingResult, args) -> bool:
    """Transfere JSON para ChromaDB de forma robusta"""
    
    logging.info(f"🚀 Iniciando transferência robusta: {json_path} → ChromaDB")
    
    # Validar JSON primeiro
    valido, msg_validacao, stats_validacao = validar_json_estrutura(json_path)
    if not valido:
        logging.error(f"❌ JSON inválido: {msg_validacao}")
        return False
    
    logging.info(f"✅ JSON válido: {stats_validacao['chunks_validos']} chunks disponíveis")
    if stats_validacao.get('problemas'):
        logging.warning(f"⚠️ {len(stats_validacao['problemas'])} problemas menores detectados")
    
    # Carregar JSON
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            dados_livros = json.load(f)
        logging.info(f"📦 JSON carregado: {len(dados_livros)} livros")
    except Exception as e:
        logging.error(f"❌ Erro ao carregar JSON: {e}")
        return False
    
    # Preparar chunks
    todos_chunks = []
    stats = ProcessingStats()
    stats.tempo_inicio = time.time()
    
    seen_ids = set()
    for filename, dados_livro in dados_livros.items():
        if 'chunks' not in dados_livro:
            continue
        
        # Gerar ID único do livro com hash do arquivo (evita colisão por nomes iguais)
        try:
            rel_path_for_id = dados_livro.get('metadados_documento', {}).get('arquivo_path', filename)
            abs_path = os.path.join(args.root, rel_path_for_id)
            id_livro = hash_arquivo(abs_path)
        except Exception:
            id_livro = hashlib.md5(filename.encode()).hexdigest()
        
        for i, chunk_data in enumerate(dados_livro['chunks']):
            try:
                meta = chunk_data.get('metadados', {})

                # Enriquecimento ABNT no pré-inserção (quando solicitado ou ausente)
                try:
                    if getattr(args, 'enrich_abnt', False):
                        need_ref = not (meta.get('abnt_reference') or '').strip()
                    else:
                        need_ref = False
                    if need_ref:
                        # Montar doc_meta a partir do próprio meta
                        doc_meta_abnt = {
                            "type": inferir_tipo_documento(meta),
                            "authors": [meta.get('autor_pdf') or meta.get('autor_pagina') or meta.get('autor_arquivo') or ""],
                            "title": meta.get('titulo_pdf') or meta.get('titulo_arquivo') or "",
                            "place": meta.get('local_pagina') or "",
                            "publisher": meta.get('editora_pagina') or meta.get('editora_arquivo') or "",
                            "year": meta.get('ano_arquivo') or meta.get('ano_pagina') or "",
                            "doi": meta.get('doi') or "",
                            "url": meta.get('url') or "",
                            "access_date": (args.abnt_access_date or datetime.date.today().isoformat()),
                            "legal_fields": meta.get('legal_fields') or {}
                        }
                        abnt_ref, abnt_key = montar_referencia_abnt(doc_meta_abnt)
                        if abnt_ref:
                            meta['abnt_reference'] = abnt_ref
                            meta['abnt_citation_key'] = abnt_key
                except Exception as e:
                    logging.warning(f"ABNT enrich (pré-inserção) falhou para chunk {i} do livro {filename}: {e}")
                
                # ID único do chunk
                versao_chunk = f"c{meta.get('tamanho_chunk_usado','NA')}_o{meta.get('sobreposicao_usada','NA')}"
                id_chunk = f"{id_livro}_{versao_chunk}_{i+1:04d}"
                if id_chunk in seen_ids:
                    logging.warning(f"ID duplicado detectado e pulado: {id_chunk}")
                    continue
                seen_ids.add(id_chunk)
                
                # Limpar metadados
                meta_limpo = limpar_metadados_para_chroma(meta)
                
                chunk_final = {
                    'id': id_chunk,
                    'documento': chunk_data['texto'],
                    'metadados': meta_limpo
                }
                
                todos_chunks.append(chunk_final)
                
            except Exception as e:
                logging.warning(f"⚠️ Erro ao processar chunk {i} do livro {filename}: {e}")
                stats.erros += 1
    
    if not todos_chunks:
        logging.error("❌ Nenhum chunk válido encontrado")
        return False
    
    logging.info(f"📊 Total de chunks preparados: {len(todos_chunks)}")
    
    # Processar em lotes otimizados
    return _processar_chunks_em_lotes_otimizados(todos_chunks, collection, embedding_result, stats, args)

def _processar_chunks_em_lotes_otimizados(chunks: List[Dict], collection, embedding_result: EmbeddingResult, stats: ProcessingStats, args=None) -> bool:
    """Processa chunks em lotes otimizados baseados em tokens com suporte a PCA"""
    
    logging.info("🔄 Iniciando processamento em lotes otimizados (PCA opcional)...")

    # 1) Ajustar/Carregar PCA (se ativo)
    pca = None
    if getattr(args, "use_pca", False) and HAVE_SKLEARN:
        def emb_stream():
            sample_docs = [c['documento'] for c in chunks[:min(len(chunks), getattr(args, "pca_sample", 50000))]]
            for i in range(0, len(sample_docs), 64):
                batch = sample_docs[i:i+64]
                try:
                    E = embedding_result.embedder(batch)  # lista de vetores
                    for v in E: yield v
                except Exception as e:
                    logging.warning(f"PCA: falha ao gerar amostra de embeddings: {e}")
                    break
        try:
            pca = fit_or_load_pca(emb_stream(), n_components=args.pca_dim,
                                  collection_key=collection.name, sample_size=getattr(args,"pca_sample",50000))
            logging.info(f"📊 PCA carregado/ajustado - dimensão: {args.pca_dim}")
        except Exception as e:
            logging.error(f"❌ Erro no PCA: {e}")
            return False

    # 2) Loop em lotes
    i, total = 0, len(chunks)
    print(f"PROGRESS: Iniciando Fase 2/2: Enviando {total} chunks para o banco de dados.")
    while i < total:
            # Determinar tamanho ótimo do lote
            chunks_restantes = chunks[i:]
            docs_amostra = [chunk['documento'] for chunk in chunks_restantes[:MAX_BATCH_SIZE]]
            
            # Dimensionar lote pelo limite agregado por requisição
            tamanho_lote = otimizar_tamanho_lote(
                docs_amostra,
                max_tokens=min(MAX_TOKENS_PER_REQUEST, getattr(args, "max_tokens", MAX_TOKENS_PER_REQUEST)),
                max_batch_size=getattr(args, "max_batch_size", MAX_BATCH_SIZE),
            )
            lote = chunks[i:i+tamanho_lote]
            ids = [x['id'] for x in lote]
            # Barreira por item: evita estourar limites de embedding por chunk
            docs = []
            for x in lote:
                txt = x['documento']
                try:
                    if embedding_result.token_estimator(txt) > MAX_TOKENS_PER_CHUNK:
                        # refragmenta conservadoramente
                        subchunks = fragmentar_texto_inteligente(
                            txt,
                            tamanho_chunk=max(int(len(txt) * 0.5), 500),
                            sobreposicao=100
                        )
                        txt = subchunks[0] if subchunks else txt[: int(MAX_TOKENS_PER_CHUNK * 4)]
                except Exception:
                    # fallback defensivo
                    txt = txt[: int(MAX_TOKENS_PER_CHUNK * 4)]
                docs.append(txt)
            metas = [x['metadados'] for x in lote]

            # 2.1) compute embeddings
            try:
                # Só compute embeddings manualmente se for necessário (PCA ativo). Caso contrário,
                # deixe a collection com embedding_function embutir no upsert.
                raw_embs = embedding_result.embedder(docs) if pca is not None else None
            except Exception as e:
                logging.error(f"Embeddings falharam para lote @ {i}: {e}")
                # fallback: inserir individualmente sem embeddings (deixa a coleção embutir)
                # MAS apenas se não for coleção PCA (que não tem embedding_function)
                if pca is None:
                    try:
                        collection.upsert(ids=ids, documents=docs, metadatas=metas)
                        stats.chunks_inseridos += len(lote)
                        logging.info(f"✅ Lote inserido via fallback (sem PCA)")
                    except Exception as e2:
                        logging.error(f"Upsert (fallback sem embeddings) falhou: {e2}")
                        stats.erros += len(lote)
                else:
                    stats.erros += len(lote)
                i += len(lote)
                continue

            # 2.2) aplica PCA (se ativo)
            embs = raw_embs
            if pca is not None:
                try:
                    embs = apply_pca(pca, raw_embs).tolist()
                    logging.debug(f"📊 PCA aplicado: {len(raw_embs[0])} -> {len(embs[0])} dims")
                except Exception as e:
                    logging.error(f"Falha ao aplicar PCA: {e}")
                    stats.erros += len(lote)
                    i += len(lote)
                    continue

            # 2.3) upsert com embeddings explícitos
            delay, ok = INITIAL_RETRY_DELAY, False
            for attempt in range(1, MAX_BATCH_RETRIES + 1):
                try:
                    if embs is not None:
                        collection.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embs)
                    else:
                        collection.upsert(ids=ids, documents=docs, metadatas=metas)
                    ok = True; break
                except Exception as e:
                    logging.warning(f"Upsert falhou (tent {attempt}): {e}")
                    time.sleep(delay); delay = min(delay*BACKOFF_MULTIPLIER, MAX_RETRY_DELAY)
            if ok:
                stats.chunks_inseridos += len(lote)
            else:
                stats.erros += len(lote)

            i += len(lote)
            # Reportar progresso a cada 5 lotes ou no final
            if i % (tamanho_lote * 5) == 0 or i >= total:
                print(f"PROGRESS: Enviando para o banco de dados: {min(i, total)}/{total} chunks")
            
            # Limpeza de memória periódica
            if i % (tamanho_lote * 10) == 0:
                limpar_memoria()

    # 3) Construir BM25 sidecar para busca híbrida
    if HAVE_BM25:
        try:
            corpus = [c['documento'] for c in chunks]
            ids_all = [c['id'] for c in chunks]
            tokenized = [doc.lower().split() for doc in corpus]
            bm25 = BM25Okapi(tokenized)
            paths = pca_artifact_paths(collection.name, getattr(args, "pca_dim", 0) or 0)
            with open(paths["bm25"], "wb") as f:
                pickle.dump({"bm25": bm25, "ids": ids_all}, f)
            logging.info(f"🔎 BM25 sidecar salvo em {paths['bm25']}")
        except Exception as e:
            logging.warning(f"BM25 sidecar falhou: {e}")

    # Relatório final
    tempo_total = time.time() - stats.tempo_inicio
    taxa_sucesso = (stats.chunks_inseridos / total * 100) if total > 0 else 0
    
    logging.info(f"""
🎉 === TRANSFERÊNCIA CONCLUÍDA ===
⏱️  Tempo total: {tempo_total/60:.2f} minutos
📊 Chunks processados: {total}
✅ Chunks inseridos: {stats.chunks_inseridos}
❌ Erros: {stats.erros}
📈 Taxa de sucesso: {taxa_sucesso:.1f}%
    """)
    
    try:
        total_final = collection.count()
        logging.info(f"📚 Total final na coleção: {total_final:,} documentos")
    except Exception as e:
        logging.warning(f"⚠️ Erro ao contar documentos finais: {e}")

    # Varredura pós-transferência para completar ABNT na coleção (opcional)
    if getattr(args, 'post_enrich_collection', False):
        try:
            _enriquecer_abnt_na_colecao(collection, args)
        except Exception as e:
            logging.warning(f"⚠️ Enriquecimento ABNT (pós) falhou: {e}")

    return stats.chunks_inseridos > 0

def _enriquecer_abnt_na_colecao(collection, args) -> None:
    """Percorre a coleção e adiciona referência ABNT quando ausente.
    Usa atualizações em lote com fallback para upsert, sem solicitar include inválido.
    """
    PAGE = 2000
    SUBBATCH = 250
    seen = 0
    updated = 0
    offset = 0
    start = time.time()
    log_dir = pca_artifact_paths(collection.name, getattr(args, 'pca_dim', 0) or 0)["folder"]
    log_path = os.path.join(log_dir, 'abnt_enrich.log')
    os.makedirs(log_dir, exist_ok=True)
    with open(log_path, 'w', encoding='utf-8') as lf:
        lf.write(f"ABNT enrich start {time.strftime('%H:%M:%S')}\n")
        lf.flush()
        while True:
            # Não inclua 'ids' em include: o Chroma sempre retorna 'ids' por padrão
            res = collection.get(include=['metadatas'], limit=PAGE, offset=offset)
            ids = res.get('ids') or []
            metas = res.get('metadatas') or []
            if not ids:
                break
            cand_ids = []
            cand_meta = []
            for i, mid in enumerate(ids):
                seen += 1
                m = metas[i] or {}
                if (m.get('abnt_reference') or '').strip():
                    continue
                try:
                    doc_meta_abnt = {
                        "type": inferir_tipo_documento(m),
                        "authors": [m.get('autor_pdf') or m.get('autor_pagina') or m.get('autor_arquivo') or ""],
                        "title": m.get('titulo_pdf') or m.get('titulo_arquivo') or "",
                        "place": m.get('local_pagina') or "",
                        "publisher": m.get('editora_pagina') or m.get('editora_arquivo') or "",
                        "year": m.get('ano_arquivo') or m.get('ano_pagina') or "",
                        "doi": m.get('doi') or "",
                        "url": m.get('url') or "",
                        "access_date": (getattr(args, 'abnt_access_date', None) or datetime.date.today().isoformat()),
                        "legal_fields": m.get('legal_fields') or {}
                    }
                    abnt_ref, abnt_key = montar_referencia_abnt(doc_meta_abnt)
                except Exception as e:
                    abnt_ref, abnt_key = "", ""
                if not abnt_ref:
                    continue
                m2 = dict(m)
                m2['abnt_reference'] = abnt_ref
                m2['abnt_citation_key'] = abnt_key
                cand_ids.append(mid)
                cand_meta.append(m2)
            # batch update
            for j in range(0, len(cand_ids), SUBBATCH):
                bid = cand_ids[j:j+SUBBATCH]
                bmeta = cand_meta[j:j+SUBBATCH]
                if not bid:
                    continue
                try:
                    collection.update(ids=bid, metadatas=bmeta)
                    updated += len(bid)
                except Exception:
                    try:
                        got = collection.get(ids=bid, include=['documents'])
                        bdocs = got.get('documents') or ['']*len(bid)
                        collection.upsert(ids=bid, documents=bdocs, metadatas=bmeta)
                        updated += len(bid)
                    except Exception as e2:
                        logging.warning(f"ABNT post-enrich upsert falhou para {len(bid)} itens: {e2}")
            offset += PAGE
            if seen % 10000 < PAGE:
                elapsed = time.time() - start
                lf.write(f"seen={seen} updated={updated} elapsed={elapsed/60:.1f}m\n")
                lf.flush()
        lf.write(f"DONE seen={seen} updated={updated} total={(time.time()-start)/60:.1f}m\n")
        lf.flush()
    logging.info(f"🧾 ABNT pós-processamento: updated={updated} (log: {log_path})")

def _validar_configuracao(args) -> bool:
    """Valida configuração no modo dry-run"""
    
    # Verificar diretório raiz (se não for json-only)
    if not args.json_only:
        if not os.path.exists(args.root):
            logging.error(f"❌ Diretório não encontrado: {args.root}")
            return False
    
    # Verificar arquivo JSON (se for json-only)
    if args.json_only:
        if not os.path.exists(args.json_path):
            logging.error(f"❌ Arquivo JSON não encontrado: {args.json_path}")
            return False
    
    # Testar embedding
    try:
        embedding_result = resolver_embedder(args.embed_provider, args.embed_model)
        logging.info(f"✅ Embedding configurado: {embedding_result.provider}/{embedding_result.model}")
        
        # Teste básico
        test_texts = ["Teste de embedding para validação"]
        embeddings = embedding_result.embedder(test_texts)
        
        if embeddings and len(embeddings) > 0:
            dim = len(embeddings[0]) if hasattr(embeddings[0], '__len__') else 'N/A'
            logging.info(f"✅ Teste de embedding bem-sucedido - dimensão: {dim}")
        else:
            logging.warning("⚠️ Teste de embedding retornou resultado vazio")
            
    except Exception as e:
        logging.error(f"❌ Erro no embedding: {e}")
        return False
    
    return True

# =========================
# TRATAMENTO DE SINAIS
# =========================
def _signal_handler(signum, frame):
    """Tratamento gracioso de sinais"""
    logging.info(f"📡 Sinal {signum} recebido - finalizando graciosamente...")
    sys.exit(0)

if __name__ == "__main__":
    # Configurar tratamento de sinais
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)
    
    try:
        sucesso = main()
        sys.exit(0 if sucesso else 1)
    except KeyboardInterrupt:
        logging.info("🛑 Interrompido pelo usuário")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ Erro não tratado: {e}")
        logging.debug(traceback.format_exc())
        sys.exit(1)