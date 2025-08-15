#!/usr/bin/env python3
"""
Frontend Web Local para Gerenciamento de Examinadores
"""
import os
from pathlib import Path
try:
    from dotenv import load_dotenv  # type: ignore
    # Carrega variáveis de ambiente de um arquivo .env na raiz do projeto, se existir
    load_dotenv(dotenv_path=Path(__file__).parent / ".env")
except Exception:
    pass
import sys
import json
import yaml
import asyncio
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import traceback
import tempfile
import shutil
from werkzeug.utils import secure_filename

# (dotenv já carregado no topo se disponível)

import subprocess

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, Response, stream_with_context
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
from pathlib import Path
import yaml
import asyncio
import threading
import queue
import uuid
import time
import json
from typing import Dict, List, Any, Optional

# Sistema de chat unificado - não requer dependências externas
print("✅ Sistema de chat unificado ativado")

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config_manager import ConfigManager, ExaminadorConfig
from vector_db import MultiVectorManager
from carregar_materiais_examinador import carregar_materiais_examinador

# Funções de extração de texto para documentos grandes
def extract_text_from_pdf(file):
    """Extrai texto de arquivo PDF usando PyMuPDF (mais eficiente para arquivos grandes)"""
    try:
        import fitz  # PyMuPDF
        import io
        
        # Ler arquivo em memória
        file_bytes = file.read()
        file.seek(0)  # Reset para fallback
        
        # Usar PyMuPDF (mais eficiente)
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = ""
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text += page.get_text() + "\n"
            
            # Limitar processamento para arquivos muito grandes
            if len(text) > 1000000:  # 1MB de texto
                text += "\n[ARQUIVO MUITO GRANDE - PROCESSAMENTO TRUNCADO]"
                break
                
        doc.close()
        return text.strip()
        
    except ImportError:
        # Fallback para PyPDF2
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
                if len(text) > 500000:  # Limite menor para PyPDF2
                    text += "\n[ARQUIVO GRANDE - PROCESSAMENTO TRUNCADO]"
                    break
            return text.strip()
        except ImportError:
            return "Erro: PyMuPDF ou PyPDF2 não instalado. Use: pip install PyMuPDF"
    except Exception as e:
        return f"Erro ao extrair texto do PDF: {str(e)}"

def extract_text_from_docx(file):
    """Extrai texto de arquivo DOCX com suporte a arquivos grandes"""
    try:
        import docx
        doc = docx.Document(file)
        text = ""
        paragraph_count = 0
        
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
            paragraph_count += 1
            
            # Limitar para arquivos muito grandes
            if len(text) > 1000000 or paragraph_count > 10000:
                text += "\n[ARQUIVO MUITO GRANDE - PROCESSAMENTO TRUNCADO]"
                break
                
        # Extrair texto de tabelas também
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
                
            if len(text) > 1000000:
                text += "\n[ARQUIVO MUITO GRANDE - PROCESSAMENTO TRUNCADO]"
                break
                
        return text.strip()
    except ImportError:
        return "Erro: python-docx não instalado. Use: pip install python-docx"
    except Exception as e:
        return f"Erro ao extrair texto do DOCX: {str(e)}"

def extract_text_from_image(file):
    """Extrai texto de imagem usando OCR com otimizações para imagens grandes"""
    try:
        import pytesseract
        from PIL import Image
        import io
        
        # Abrir imagem
        image = Image.open(file)
        
        # Redimensionar se muito grande (otimização)
        max_size = (2000, 2000)
        if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
            image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Converter para RGB se necessário
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Extrair texto com configurações otimizadas
        custom_config = r'--oem 3 --psm 6 -l por'
        text = pytesseract.image_to_string(image, config=custom_config)
        
        return text.strip()
    except ImportError:
        return "Erro: pytesseract ou Pillow não instalado. Use: pip install pytesseract Pillow"
    except Exception as e:
        return f"Erro ao extrair texto da imagem: {str(e)}"

def extract_text_from_txt(file):
    """Extrai texto de arquivo TXT com detecção de encoding"""
    try:
        import chardet
        
        # Ler bytes do arquivo
        raw_data = file.read()
        file.seek(0)  # Reset
        
        # Detectar encoding
        encoding_result = chardet.detect(raw_data)
        encoding = encoding_result.get('encoding', 'utf-8')
        
        # Decodificar com encoding detectado
        try:
            text = raw_data.decode(encoding)
        except:
            # Fallback para utf-8 com ignore
            text = raw_data.decode('utf-8', errors='ignore')
        
        # Limitar tamanho
        if len(text) > 1000000:
            text = text[:1000000] + "\n[ARQUIVO MUITO GRANDE - PROCESSAMENTO TRUNCADO]"
            
        return text.strip()
    except ImportError:
        # Fallback sem chardet
        try:
            text = file.read().decode('utf-8', errors='ignore')
            if len(text) > 1000000:
                text = text[:1000000] + "\n[ARQUIVO MUITO GRANDE - PROCESSAMENTO TRUNCADO]"
            return text.strip()
        except Exception as e:
            return f"Erro ao ler arquivo TXT: {str(e)}"
    except Exception as e:
        return f"Erro ao extrair texto do TXT: {str(e)}"

app = Flask(__name__)
app.secret_key = 'banca_examinadora_secret_key_2024'
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max file size
app.config['UPLOAD_FOLDER'] = 'temp_uploads'

# Inicializar SocketIO para chat em tempo real
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Configurações
UPLOAD_FOLDER = 'uploads'
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'doc', 'docx', 'md'}

# Sistema de progresso para tarefas em background
progress_tasks = {}
progress_lock = threading.Lock()

# Inicializar gerenciadores
config_manager = ConfigManager()
vector_manager = MultiVectorManager()

def allowed_file(filename):
    """Verifica se o arquivo tem extensão permitida"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def ensure_upload_folder():
    """Garante que a pasta de upload existe"""
    Path(UPLOAD_FOLDER).mkdir(parents=True, exist_ok=True)

def get_examiner_stats(examinador_id: str) -> Dict[str, Any]:
    """Obtém estatísticas de um examinador"""
    try:
        # Verificar se existe perfil
        perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
        tem_perfil = perfil_path.exists()
        
        # Verificar se existe prompt
        prompt_path = Path(f"data/examinadores/prompts/{examinador_id}_sistema.txt")
        tem_prompt = prompt_path.exists()
        
        # Verificar materiais
        materiais_path = Path(f"data/examinadores/materiais/{examinador_id}")
        total_materiais = 0
        categorias = []
        
        if materiais_path.exists():
            for categoria_path in materiais_path.iterdir():
                if categoria_path.is_dir():
                    categorias.append(categoria_path.name)
                    total_materiais += len(list(categoria_path.glob("*.*")))
        
        # Verificar banco vetorial
        examiner_db = vector_manager.get_examiner_db(examinador_id, criar_se_nao_existe=False)
        docs_banco = 0
        if examiner_db:
            stats = examiner_db.obter_estatisticas()
            docs_banco = stats.get('total_documentos', 0)
        
        return {
            'tem_perfil': tem_perfil,
            'tem_prompt': tem_prompt,
            'total_materiais': total_materiais,
            'categorias': categorias,
            'docs_banco': docs_banco,
            'status': 'completo' if (tem_perfil and tem_prompt and total_materiais > 0) else 'incompleto'
        }
    except Exception as e:
        return {
            'tem_perfil': False,
            'tem_prompt': False,
            'total_materiais': 0,
            'categorias': [],
            'docs_banco': 0,
            'status': 'erro',
            'erro': str(e)
        }

@app.route('/')
def index():
    """Página principal - Dashboard"""
    try:
        # Listar todos os examinadores
        perfis_path = Path("data/examinadores/perfis")
        examinadores = []
        
        if perfis_path.exists():
            for arquivo in perfis_path.glob("*.yaml"):
                examinador_id = arquivo.stem
                try:
                    # Carregar perfil
                    with open(arquivo, 'r', encoding='utf-8') as f:
                        perfil_data = yaml.safe_load(f)
                    
                    # Obter estatísticas
                    stats = get_examiner_stats(examinador_id)
                    
                    examinadores.append({
                        'id': examinador_id,
                        'nome': perfil_data.get('nome', examinador_id),
                        'area': perfil_data.get('area_especialidade', 'Não informado'),
                        'stats': stats
                    })
                except Exception as e:
                    print(f"Erro ao carregar {examinador_id}: {e}")
        
        return render_template('dashboard.html', examinadores=examinadores)
    except Exception as e:
        flash(f'Erro ao carregar dashboard: {str(e)}', 'error')
        return render_template('dashboard.html', examinadores=[])

@app.route('/examinador/<examinador_id>')
def examinador_detalhes(examinador_id):
    """Página de detalhes de um examinador"""
    try:
        # Carregar perfil
        perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
        if not perfil_path.exists():
            flash(f'Examinador {examinador_id} não encontrado', 'error')
            return redirect(url_for('index'))
        
        with open(perfil_path, 'r', encoding='utf-8') as f:
            perfil = yaml.safe_load(f)
        
        # Carregar prompt se existir
        prompt_path = Path(f"data/examinadores/prompts/{examinador_id}_sistema.txt")
        prompt_conteudo = ""
        if prompt_path.exists():
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_conteudo = f.read()
        
        # Obter estatísticas
        stats = get_examiner_stats(examinador_id)
        
        # Listar materiais por categoria
        materiais_path = Path(f"data/examinadores/materiais/{examinador_id}")
        materiais_por_categoria = {}
        
        if materiais_path.exists():
            for categoria_path in materiais_path.iterdir():
                if categoria_path.is_dir():
                    arquivos = []
                    for arquivo in categoria_path.iterdir():
                        if arquivo.is_file():
                            arquivos.append({
                                'nome': arquivo.name,
                                'tamanho': arquivo.stat().st_size,
                                'modificado': datetime.fromtimestamp(arquivo.stat().st_mtime)
                            })
                    materiais_por_categoria[categoria_path.name] = arquivos
        
        return render_template('examinador_detalhes.html', 
                             examinador_id=examinador_id,
                             perfil=perfil,
                             prompt_conteudo=prompt_conteudo,
                             stats=stats,
                             materiais_por_categoria=materiais_por_categoria)
    
    except Exception as e:
        flash(f'Erro ao carregar examinador: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/criar_examinador', methods=['GET', 'POST'])
def criar_examinador():
    """Criar novo examinador"""
    if request.method == 'GET':
        return render_template('criar_examinador.html')
    
    try:
        # Obter dados do formulário
        examinador_id = request.form['examinador_id'].strip().lower()
        nome = request.form['nome'].strip()
        area_especialidade = request.form['area_especialidade'].strip()
        
        # Validações básicas
        if not examinador_id or not nome or not area_especialidade:
            flash('Todos os campos obrigatórios devem ser preenchidos', 'error')
            return render_template('criar_examinador.html')
        
        # Verificar se já existe
        perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
        if perfil_path.exists():
            flash(f'Examinador {examinador_id} já existe', 'error')
            return render_template('criar_examinador.html')
        
        # Criar estrutura de dados
        perfil_data = {
            'nome': nome,
            'area_especialidade': area_especialidade,
            'prompt_sistema': f"Você é {nome}, especialista em {area_especialidade}.",
            'prompt_contexto': request.form.get('prompt_contexto', '').strip(),
            'bibliografia': [b.strip() for b in request.form.get('bibliografia', '').split('\n') if b.strip()],
            'estilo_cobranca': request.form.get('estilo_cobranca', '').strip(),
            'criterios_avaliacao': [c.strip() for c in request.form.get('criterios_avaliacao', '').split('\n') if c.strip()],
            'nivel_rigor': request.form.get('nivel_rigor', 'medio'),
            'peso_legislacao': float(request.form.get('peso_legislacao', 1.0)),
            'peso_jurisprudencia': float(request.form.get('peso_jurisprudencia', 1.0)),
            'peso_doutrina': float(request.form.get('peso_doutrina', 1.0)),
            'peso_bibliografia': float(request.form.get('peso_bibliografia', 1.0)),
            'preferencias_resposta': {
                'formato': request.form.get('formato_resposta', 'questoes_discursivas'),
                'interatividade': request.form.get('interatividade') == 'on',
                'feedback_detalhado': request.form.get('feedback_detalhado') == 'on',
                'limite_linhas': int(request.form.get('limite_linhas', 30))
            },
            'preferencias_busca': {
                'priorizar_tags': [t.strip() for t in request.form.get('tags_priorizadas', '').split(',') if t.strip()],
                'filtros_especiais': {}
            }
        }
        
        # Salvar perfil
        perfil_path.parent.mkdir(parents=True, exist_ok=True)
        with open(perfil_path, 'w', encoding='utf-8') as f:
            yaml.dump(perfil_data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        
        # Criar prompt específico se fornecido
        prompt_personalizado = request.form.get('prompt_personalizado', '').strip()
        if prompt_personalizado:
            prompt_path = Path(f"data/examinadores/prompts/{examinador_id}_sistema.txt")
            prompt_path.parent.mkdir(parents=True, exist_ok=True)
            with open(prompt_path, 'w', encoding='utf-8') as f:
                f.write(prompt_personalizado)
        
        # Criar estrutura de pastas para materiais
        materiais_path = Path(f"data/examinadores/materiais/{examinador_id}")
        for categoria in ['legislacao', 'jurisprudencia', 'doutrina', 'casos_praticos']:
            (materiais_path / categoria).mkdir(parents=True, exist_ok=True)
        
        flash(f'Examinador {nome} criado com sucesso!', 'success')
        return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
    
    except Exception as e:
        flash(f'Erro ao criar examinador: {str(e)}', 'error')
        return render_template('criar_examinador.html')

@app.route('/editar_perfil/<examinador_id>', methods=['GET', 'POST'])
def editar_perfil(examinador_id):
    """Editar perfil de examinador"""
    perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
    
    if not perfil_path.exists():
        flash(f'Examinador {examinador_id} não encontrado', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'GET':
        # Carregar dados atuais
        with open(perfil_path, 'r', encoding='utf-8') as f:
            perfil = yaml.safe_load(f)
        return render_template('editar_perfil.html', examinador_id=examinador_id, perfil=perfil)
    
    try:
        # Atualizar perfil com dados do formulário
        with open(perfil_path, 'r', encoding='utf-8') as f:
            perfil = yaml.safe_load(f)
        
        # Atualizar campos
        perfil['nome'] = request.form['nome'].strip()
        perfil['area_especialidade'] = request.form['area_especialidade'].strip()
        perfil['prompt_contexto'] = request.form.get('prompt_contexto', '').strip()
        perfil['bibliografia'] = [b.strip() for b in request.form.get('bibliografia', '').split('\n') if b.strip()]
        perfil['estilo_cobranca'] = request.form.get('estilo_cobranca', '').strip()
        perfil['criterios_avaliacao'] = [c.strip() for c in request.form.get('criterios_avaliacao', '').split('\n') if c.strip()]
        perfil['nivel_rigor'] = request.form.get('nivel_rigor', 'medio')
        
        # Salvar
        with open(perfil_path, 'w', encoding='utf-8') as f:
            yaml.dump(perfil, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        
        flash('Perfil atualizado com sucesso!', 'success')
        return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
    
    except Exception as e:
        flash(f'Erro ao atualizar perfil: {str(e)}', 'error')
        return redirect(url_for('editar_perfil', examinador_id=examinador_id))

@app.route('/editar_prompt/<examinador_id>', methods=['GET', 'POST'])
def editar_prompt(examinador_id):
    """Editar prompt específico do examinador"""
    prompt_path = Path(f"data/examinadores/prompts/{examinador_id}_sistema.txt")
    
    if request.method == 'GET':
        # Carregar prompt atual se existir
        prompt_conteudo = ""
        if prompt_path.exists():
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_conteudo = f.read()
        
        return render_template('editar_prompt.html', 
                             examinador_id=examinador_id, 
                             prompt_conteudo=prompt_conteudo)
    
    try:
        # Salvar novo prompt
        prompt_conteudo = request.form['prompt_conteudo'].strip()
        
        if prompt_conteudo:
            prompt_path.parent.mkdir(parents=True, exist_ok=True)
            with open(prompt_path, 'w', encoding='utf-8') as f:
                f.write(prompt_conteudo)
            flash('Prompt atualizado com sucesso!', 'success')
        else:
            # Remover prompt se vazio
            if prompt_path.exists():
                prompt_path.unlink()
            flash('Prompt removido', 'info')
        
        return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
    
    except Exception as e:
        flash(f'Erro ao atualizar prompt: {str(e)}', 'error')
        return redirect(url_for('editar_prompt', examinador_id=examinador_id))

@app.route('/upload_materiais/<examinador_id>', methods=['GET', 'POST'])
def upload_materiais(examinador_id):
    """Upload de materiais para um examinador"""
    # Garantir que pasta de uploads existe
    ensure_upload_folder()
    
    if request.method == 'GET':
        return render_template('upload_materiais.html', examinador_id=examinador_id)
    
    try:
        # Obter dados do formulário
        categoria = request.form.get('categoria', 'doutrina')
        usar_rag = request.form.get('usar_rag') == 'on'
        pasta_ingestao = request.form.get('pasta_ingestao', '').strip()
        modo_organizacao = request.form.get('modo_organizacao', 'padrao')
        criar_subpastas = request.form.get('criar_subpastas') == 'on'
        preservar_estrutura = request.form.get('preservar_estrutura') == 'on'
        embedding_provider = request.form.get('embedding_provider', 'auto')
        enable_ocr = request.form.get('enable_ocr') == 'on'
        
        # Verificar se arquivos foram enviados
        if 'arquivos' not in request.files:
            flash('Nenhum arquivo selecionado', 'error')
            return redirect(url_for('upload_materiais', examinador_id=examinador_id))
        
        arquivos = request.files.getlist('arquivos')
        arquivos_processados = []
        
        # Determinar pasta de destino
        if modo_organizacao == 'personalizado' and pasta_ingestao:
            # Usar pasta personalizada
            base_path = Path(pasta_ingestao)
            if not base_path.is_absolute():
                # Se não for caminho absoluto, usar relativo ao projeto
                base_path = Path.cwd() / base_path
        else:
            # Usar pasta padrão
            base_path = Path(f"data/examinadores/materiais/{examinador_id}")
        
        # Adicionar categoria se criar_subpastas estiver habilitado
        if criar_subpastas or modo_organizacao == 'padrao':
            destino_path = base_path / categoria
        else:
            destino_path = base_path
        
        # Criar pasta de destino
        try:
            destino_path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            flash(f'Erro ao criar pasta de destino: {str(e)}', 'error')
            return redirect(url_for('upload_materiais', examinador_id=examinador_id))
        
        for arquivo in arquivos:
            if arquivo and arquivo.filename and allowed_file(arquivo.filename):
                filename = secure_filename(arquivo.filename)
                
                # Salvar temporariamente
                temp_path = Path(UPLOAD_FOLDER) / filename
                arquivo.save(str(temp_path))
                
                # Determinar nome final do arquivo
                if preservar_estrutura and hasattr(arquivo, 'filename'):
                    # Preservar estrutura de pastas se especificado
                    original_path = Path(arquivo.filename)
                    if len(original_path.parts) > 1:
                        # Criar subpastas se necessário
                        subfolder_path = destino_path / original_path.parent
                        subfolder_path.mkdir(parents=True, exist_ok=True)
                        destino_final = subfolder_path / original_path.name
                    else:
                        destino_final = destino_path / filename
                else:
                    destino_final = destino_path / filename
                
                # Verificar se arquivo já existe e criar nome único se necessário
                counter = 1
                original_destino = destino_final
                while destino_final.exists():
                    stem = original_destino.stem
                    suffix = original_destino.suffix
                    destino_final = original_destino.parent / f"{stem}_{counter}{suffix}"
                    counter += 1
                
                # Mover arquivo
                temp_path.rename(destino_final)
                arquivos_processados.append({
                    'nome': filename,
                    'categoria': categoria,
                    'caminho': str(destino_final),
                    'pasta_personalizada': modo_organizacao == 'personalizado',
                    'pasta_base': str(base_path)
                })
        
        # Atualizar configurações de materiais no perfil do examinador
        if arquivos_processados:
            try:
                atualizar_config_materiais_examinador(
                    examinador_id, 
                    str(base_path), 
                    categoria, 
                    modo_organizacao == 'personalizado',
                    pasta_ingestao,
                    criar_subpastas,
                    preservar_estrutura,
                    len(arquivos_processados)
                )
            except Exception as e:
                print(f"Aviso: Erro ao atualizar config de materiais: {e}")
        
        if not arquivos_processados:
            flash('Nenhum arquivo válido foi processado', 'error')
            return redirect(url_for('upload_materiais', examinador_id=examinador_id))
        
        # Processar com RAG se solicitado
        if usar_rag and arquivos_processados:
            try:
                # Criar tarefa de progresso
                task_id = criar_tarefa_progresso()
                
                # Iniciar processamento em background
                thread = threading.Thread(
                    target=processar_materiais_com_rag_async,
                    args=(examinador_id, arquivos_processados, task_id, embedding_provider, enable_ocr)
                )
                thread.daemon = True
                thread.start()
                
                flash(f'Processamento RAG iniciado! Acompanhe o progresso na página.', 'info')
                # Redirecionar para página com progresso
                return redirect(url_for('progresso_rag', task_id=task_id, examinador_id=examinador_id))
                
            except Exception as e:
                flash(f'Erro ao iniciar processamento RAG: {str(e)}', 'warning')
        else:
            # Carregar materiais normalmente
            try:
                total = asyncio.run(carregar_materiais_examinador(examinador_id))
                flash(f'{total} materiais carregados no banco vetorial', 'success')
            except Exception as e:
                flash(f'Erro ao carregar materiais: {str(e)}', 'warning')
        
        flash(f'{len(arquivos_processados)} arquivo(s) enviado(s) com sucesso!', 'success')
        return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))
    
    except RequestEntityTooLarge:
        flash('Arquivo muito grande. Limite: 100MB', 'error')
        return redirect(url_for('upload_materiais', examinador_id=examinador_id))
    except Exception as e:
        flash(f'Erro no upload: {str(e)}', 'error')
        return redirect(url_for('upload_materiais', examinador_id=examinador_id))

class ProgressTracker:
    """Classe para rastrear progresso de tarefas em background"""
    def __init__(self, task_id: str):
        self.task_id = task_id
        self.status = "iniciando"
        self.progress = 0
        self.message = "Preparando processamento..."
        self.details = []
        self.error = None
        self.completed = False
        
    def update(self, progress: int, message: str, details: str = None):
        with progress_lock:
            # garantir status ativo durante atualizações
            if not self.completed and self.status not in ("erro", "concluido"):
                self.status = "processando"
            self.progress = progress
            self.message = message
            if details:
                self.details.append(f"[{datetime.now().strftime('%H:%M:%S')}] {details}")
    
    def complete(self, message: str = "Processamento concluído"):
        with progress_lock:
            self.status = "concluido"
            self.progress = 100
            self.message = message
            self.completed = True
    
    def error(self, error_message: str):
        with progress_lock:
            self.status = "erro"
            self.error = error_message
            self.completed = True

def criar_tarefa_progresso() -> str:
    """Cria uma nova tarefa de progresso e retorna o ID"""
    task_id = str(uuid.uuid4())
    with progress_lock:
        progress_tasks[task_id] = ProgressTracker(task_id)
    return task_id

def obter_progresso_tarefa(task_id: str) -> Dict:
    """Obtém o progresso atual de uma tarefa"""
    with progress_lock:
        if task_id not in progress_tasks:
            return {"error": "Tarefa não encontrada"}
        
        tracker = progress_tasks[task_id]
        return {
            "task_id": task_id,
            "status": tracker.status,
            "progress": tracker.progress,
            "message": tracker.message,
            "details": tracker.details[-10:],  # Últimos 10 detalhes
            "error": tracker.error,
            "completed": tracker.completed
        }

def limpar_tarefa_progresso(task_id: str):
    """Remove uma tarefa de progresso concluída"""
    with progress_lock:
        if task_id in progress_tasks:
            del progress_tasks[task_id]

def verificar_dependencias_rag() -> Dict[str, bool]:
    """Verifica se as dependências do script RAG estão disponíveis."""
    dependencias = {
        'script_existe': False,
        'pypdf': False,
        'pymupdf': False,
        'chromadb': False,
        'sentence_transformers': False,
        'openai_key': False
    }
    
    try:
        # Verificar se script existe
        script_path = Path(__file__).parent / "script_ingestor_ROBUSTO.py"
        dependencias['script_existe'] = script_path.exists()
        
        # Verificar bibliotecas Python
        try:
            import pypdf
            dependencias['pypdf'] = True
        except ImportError:
            pass
            
        try:
            import fitz  # PyMuPDF
            dependencias['pymupdf'] = True
        except ImportError:
            pass
            
        try:
            import chromadb
            dependencias['chromadb'] = True
        except ImportError:
            pass
            
        try:
            import sentence_transformers
            dependencias['sentence_transformers'] = True
        except ImportError:
            pass
        
        # Verificar chave OpenAI
        import os
        dependencias['openai_key'] = bool(os.getenv('OPENAI_API_KEY'))
        
    except Exception as e:
        print(f"Erro ao verificar dependências: {e}")
    
    return dependencias

def processar_materiais_com_rag_async(examinador_id: str, arquivos: List[Dict], task_id: str, embedding_provider: str = 'auto', enable_ocr: bool = False):
    """Processar materiais usando o script RAG robusto com progresso em tempo real."""
    import subprocess
    import sys
    from pathlib import Path
    import re
    import time as _time
    
    tracker = progress_tasks.get(task_id)
    if not tracker:
        return
    
    try:
        tracker.update(5, "Verificando script RAG...", "Localizando script_ingestor_ROBUSTO.py")
        
        # Preparar argumentos para o script RAG robusto
        script_path = Path(__file__).parent / "script_ingestor_ROBUSTO.py"
        
        if not script_path.exists():
            tracker.error(f"Script RAG não encontrado: {script_path}")
            return
        
        tracker.update(10, "Preparando arquivos...", f"Processando {len(arquivos)} arquivo(s)")
        
        # Coletar todas as pastas que contêm os arquivos
        pastas_para_processar = set()
        for arquivo in arquivos:
            pasta_arquivo = Path(arquivo['caminho']).parent
            pastas_para_processar.add(str(pasta_arquivo))
        
        tracker.update(20, f"Encontradas {len(pastas_para_processar)} pasta(s) para processar", 
                      f"Pastas: {', '.join([Path(p).name for p in pastas_para_processar])}")
        
        resultados = []
        total_pastas = len(pastas_para_processar)
        
        for i, pasta in enumerate(pastas_para_processar, 1):
            progress_base = 20 + (i - 1) * (70 // total_pastas)
            tracker.update(progress_base, f"Processando pasta {i}/{total_pastas}: {Path(pasta).name}", 
                          f"Iniciando processamento RAG para {Path(pasta).name}")
            
            # Configurar argumentos para o script RAG
            cmd_args = [
                sys.executable,
                "-u",  # saída sem buffer para streaming
                str(script_path),
                "--root", pasta,
                "--collection", f"examinador_{examinador_id}",
                "--embed-provider", embedding_provider,  # Usa a escolha do usuário
                "--chunk-medium", "1000",
                "--debug"
            ]
            
            # Adicionar OCR se habilitado
            if enable_ocr:
                cmd_args.extend(["--enable-ocr"])
            
            try:
                tracker.update(progress_base + 5, f"Executando RAG para {Path(pasta).name}...",
                              f"Comando: {' '.join(cmd_args)}")

                # Executar processo com streaming de saída
                import os
                env = os.environ.copy()
                env["PYTHONUNBUFFERED"] = "1"
                proc = subprocess.Popen(
                    cmd_args,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    cwd=str(Path(__file__).parent),
                    env=env
                )

                output_lines = []
                stats_line = None
                start_time = _time.time()
                last_output = start_time
                timeout_s = 15 * 60  # timeout total 15min
                idle_timeout_s = 180   # sem saída por 3min

                # padrões de progresso
                re_file = re.compile(r"Processando arquivo\s+(\d+)\/(\d+)")
                re_chunks = re.compile(r"Enviando para o banco de dados:\s*(\d+)\/(\d+)\s*chunks")

                while True:
                    line = proc.stdout.readline()
                    now = _time.time()

                    if line:
                        last_output = now
                        line_stripped = line.rstrip()
                        output_lines.append(line_stripped)

                        # Propagar detalhes no log da UI
                        if len(line_stripped) < 400:
                            tracker.update(tracker.progress, tracker.message, line_stripped)

                        # Mapear progressos a partir do stdout do ingestor
                        if "PROGRESS:" in line_stripped:
                            # Fase 2/2 início
                            if "Iniciando Fase 2/2" in line_stripped:
                                tracker.update(min(progress_base + 60, 95),
                                               f"{Path(pasta).name}: Vetorizando e enviando chunks...",
                                               line_stripped)
                            # Processando arquivo X/N
                            m = re_file.search(line_stripped)
                            if m:
                                cur, total = int(m.group(1)), int(m.group(2)) if int(m.group(2)) else 1
                                pct = progress_base + int((cur / max(total,1)) * 40)  # 20->60
                                tracker.update(min(pct, 95),
                                               f"{Path(pasta).name}: Extraindo e segmentando PDFs ({cur}/{total})",
                                               line_stripped)
                            # Enviando i/total chunks
                            m2 = re_chunks.search(line_stripped)
                            if m2:
                                curc, totc = int(m2.group(1)), int(m2.group(2)) if int(m2.group(2)) else 1
                                pct = progress_base + 40 + int((curc / max(totc,1)) * 30)  # 60->90
                                tracker.update(min(pct, 95),
                                               f"{Path(pasta).name}: Enviando chunks ({curc}/{totc})",
                                               line_stripped)

                        # Capturar linha de estatística
                        if ('processados' in line_stripped.lower()) and ('chunks' in line_stripped.lower()):
                            stats_line = line_stripped

                    # Verificar término do processo
                    if proc.poll() is not None:
                        break

                    # Timeouts
                    if now - last_output > idle_timeout_s:
                        proc.kill()
                        resultados.append(f"⏱️ {Path(pasta).name}: Timeout por inatividade (>3min)")
                        tracker.update(min(progress_base + 45, 95),
                                       f"⏱️ Timeout em {Path(pasta).name}",
                                       "Sem saída do ingestor por mais de 3 minutos")
                        break
                    if now - start_time > timeout_s:  # salvaguarda de tempo total
                        proc.kill()
                        resultados.append(f"⏱️ {Path(pasta).name}: Timeout total (>15min)")
                        tracker.update(min(progress_base + 45, 95),
                                       f"⏱️ Timeout total em {Path(pasta).name}",
                                       "Tempo total excedido")
                        break

                rc = proc.poll()
                if rc == 0:
                    if stats_line:
                        resultados.append(f"✅ {Path(pasta).name}: {stats_line}")
                        tracker.update(min(progress_base + 70, 95), f"✅ {Path(pasta).name} processado", stats_line)
                    else:
                        resultados.append(f"✅ {Path(pasta).name}: Processado com sucesso")
                        tracker.update(min(progress_base + 70, 95), f"✅ {Path(pasta).name} processado", "Processamento concluído com sucesso")
                elif rc is not None:
                    # erro conhecido: juntar últimas linhas como mensagem
                    tail = "\n".join(output_lines[-20:])
                    error_msg = tail or "Erro desconhecido"
                    resultados.append(f"❌ {Path(pasta).name}: {error_msg}")
                    tracker.update(min(progress_base + 45, 95), f"❌ Erro em {Path(pasta).name}", error_msg)
                # se rc é None, já foi tratado por timeout acima

            except Exception as e:
                resultados.append(f"❌ {Path(pasta).name}: {str(e)}")
                tracker.update(progress_base + 15, f"❌ Erro em {Path(pasta).name}", str(e))
        
        # Compilar resultado final
        total_arquivos = len(arquivos)
        pastas_processadas = len(pastas_para_processar)
        
        resultado_final = f"RAG Processamento: {total_arquivos} arquivo(s) em {pastas_processadas} pasta(s)\n"
        resultado_final += "\n".join(resultados)
        
        tracker.complete(f"Processamento concluído: {total_arquivos} arquivo(s) em {pastas_processadas} pasta(s)")
        
    except Exception as e:
        tracker.error(f"Erro no processamento RAG: {str(e)}")

def processar_materiais_com_rag(examinador_id: str, arquivos: List[Dict], embedding_provider: str = 'auto', enable_ocr: bool = False) -> str:
    """Processar materiais usando o script RAG robusto."""
    import subprocess
    import sys
    from pathlib import Path
    
    try:
        # Preparar argumentos para o script RAG robusto
        script_path = Path(__file__).parent / "script_ingestor_ROBUSTO.py"
        
        if not script_path.exists():
            raise Exception(f"Script RAG não encontrado: {script_path}")
        
        # Coletar todas as pastas que contêm os arquivos
        pastas_para_processar = set()
        for arquivo in arquivos:
            pasta_arquivo = Path(arquivo['caminho']).parent
            pastas_para_processar.add(str(pasta_arquivo))
        
        resultados = []
        
        for pasta in pastas_para_processar:
            # Configurar argumentos para o script RAG
            cmd_args = [
                sys.executable,
                str(script_path),
                "--root", pasta,
                "--collection", f"examinador_{examinador_id}",
                "--embed-provider", embedding_provider,  # Usa a escolha do usuário
                "--chunk-medium", "1000",
                "--debug"
            ]
            
            # Adicionar OCR se habilitado
            if enable_ocr:
                cmd_args.extend(["--enable-ocr"])
            
            # Executar script RAG
            print(f"Executando RAG para pasta: {pasta}")
            print(f"Comando: {' '.join(cmd_args)}")
            
            try:
                result = subprocess.run(
                    cmd_args,
                    capture_output=True,
                    text=True,
                    timeout=180,  # 5 minutos timeout
                    cwd=str(Path(__file__).parent)
                )
                
                if result.returncode == 0:
                    # Extrair estatísticas do output
                    output_lines = result.stdout.split('\n')
                    stats_line = None
                    for line in output_lines:
                        if 'processados' in line.lower() and 'chunks' in line.lower():
                            stats_line = line.strip()
                            break
                    
                    if stats_line:
                        resultados.append(f"✅ {Path(pasta).name}: {stats_line}")
                    else:
                        resultados.append(f"✅ {Path(pasta).name}: Processado com sucesso")
                else:
                    error_msg = result.stderr.strip() if result.stderr else "Erro desconhecido"
                    resultados.append(f"❌ {Path(pasta).name}: {error_msg}")
                    print(f"Erro no RAG para {pasta}: {error_msg}")
                    
            except subprocess.TimeoutExpired:
                resultados.append(f"⏱️ {Path(pasta).name}: Timeout (>3min)")
            except Exception as e:
                resultados.append(f"❌ {Path(pasta).name}: {str(e)}")
        
        # Compilar resultado final
        total_arquivos = len(arquivos)
        pastas_processadas = len(pastas_para_processar)
        
        resultado_final = f"RAG Processamento: {total_arquivos} arquivo(s) em {pastas_processadas} pasta(s)\n"
        resultado_final += "\n".join(resultados)
        
        return resultado_final
        
    except Exception as e:
        raise Exception(f"Erro no processamento RAG: {str(e)}")

def atualizar_config_materiais_examinador(
    examinador_id: str,
    pasta_base: str,
    categoria: str,
    usar_pasta_personalizada: bool,
    pasta_personalizada: str,
    criar_subpastas: bool,
    preservar_estrutura: bool,
    arquivos_processados: int
):
    """Atualiza as configurações de materiais no perfil do examinador."""
    from datetime import datetime
    
    perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
    
    if not perfil_path.exists():
        return
    
    try:
        # Carregar perfil existente
        with open(perfil_path, 'r', encoding='utf-8') as f:
            perfil = yaml.safe_load(f) or {}
        
        # Inicializar seção de materiais_config se não existir
        if 'materiais_config' not in perfil:
            perfil['materiais_config'] = {
                'pasta_base': f"data/examinadores/materiais/{examinador_id}",
                'usar_pasta_personalizada': False,
                'pasta_personalizada': "",
                'criar_subpastas_categoria': True,
                'preservar_estrutura_arquivos': False,
                'caminhos_categoria': {},
                'historico_uploads': []
            }
        
        # Atualizar configurações
        config = perfil['materiais_config']
        config['pasta_base'] = pasta_base
        config['usar_pasta_personalizada'] = usar_pasta_personalizada
        config['pasta_personalizada'] = pasta_personalizada or ""
        config['criar_subpastas_categoria'] = criar_subpastas
        config['preservar_estrutura_arquivos'] = preservar_estrutura
        
        # Atualizar caminho da categoria
        if 'caminhos_categoria' not in config:
            config['caminhos_categoria'] = {}
        
        if criar_subpastas:
            config['caminhos_categoria'][categoria] = f"{pasta_base}/{categoria}"
        else:
            config['caminhos_categoria'][categoria] = pasta_base
        
        # Adicionar ao histórico
        if 'historico_uploads' not in config:
            config['historico_uploads'] = []
        
        novo_upload = {
            'data_upload': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'arquivos_processados': arquivos_processados,
            'categoria': categoria,
            'metodo_processamento': 'rag_avancado' if usar_pasta_personalizada else 'padrao',
            'pasta_destino': config['caminhos_categoria'][categoria],
            'pasta_personalizada': usar_pasta_personalizada
        }
        
        config['historico_uploads'].append(novo_upload)
        
        # Manter apenas os últimos 10 uploads no histórico
        if len(config['historico_uploads']) > 10:
            config['historico_uploads'] = config['historico_uploads'][-10:]
        
        # Salvar perfil atualizado
        with open(perfil_path, 'w', encoding='utf-8') as f:
            yaml.dump(perfil, f, default_flow_style=False, allow_unicode=True, indent=2)
        
        print(f"✓ Configurações de materiais atualizadas para {examinador_id}")
        
    except Exception as e:
        print(f"Erro ao atualizar config de materiais para {examinador_id}: {e}")
        raise

@app.route('/api/stats/<examinador_id>')
def api_stats(examinador_id):
    """API para obter estatísticas de um examinador"""
    stats = get_examiner_stats(examinador_id)
    return jsonify(stats)

@app.route('/status_rag')
def status_rag():
    """Verifica status das dependências RAG"""
    dependencias = verificar_dependencias_rag()
    return jsonify(dependencias)

@app.route('/progresso_rag/<task_id>')
def progresso_rag(task_id):
    """Página para acompanhar progresso do RAG"""
    examinador_id = request.args.get('examinador_id', 'unknown')
    return render_template('progresso_rag.html', task_id=task_id, examinador_id=examinador_id)

@app.route('/api/progresso/<task_id>')
def api_progresso(task_id):
    """API para obter progresso de uma tarefa"""
    progresso = obter_progresso_tarefa(task_id)
    return jsonify(progresso)

@app.route('/api/progresso/<task_id>/stream')
def api_progresso_stream(task_id):
    """Stream de progresso em tempo real usando Server-Sent Events"""
    def generate():
        while True:
            progresso = obter_progresso_tarefa(task_id)
            
            if progresso.get('error'):
                yield f"data: {json.dumps(progresso)}\n\n"
                break
            
            yield f"data: {json.dumps(progresso)}\n\n"
            
            if progresso.get('completed'):
                # Limpar tarefa após 30 segundos
                threading.Timer(30.0, limpar_tarefa_progresso, args=[task_id]).start()
                break
                
            time.sleep(1)  # Atualizar a cada segundo
    
    resp = Response(generate(), mimetype='text/event-stream')
    # Headers importantes para SSE estável
    resp.headers['Cache-Control'] = 'no-cache'
    resp.headers['X-Accel-Buffering'] = 'no'
    resp.headers['Connection'] = 'keep-alive'
    return resp

@app.route('/api/progresso/<task_id>/limpar', methods=['POST'])
def api_limpar_progresso(task_id):
    """Limpa uma tarefa de progresso"""
    limpar_tarefa_progresso(task_id)
    return jsonify({"success": True})

@app.route('/api/limpar_progresso/<task_id>', methods=['DELETE'])
def api_limpar_progresso_delete(task_id: str):
    """Limpa uma tarefa de progresso"""
    limpar_tarefa_progresso(task_id)
    return jsonify({"status": "success"})

@app.route('/chat')
def chat():
    """Página do chat integrado"""
    
    # Listar examinadores disponíveis
    examinadores = []
    try:
        if config_manager:
            examinadores = [
                {
                    'id': exam_id,
                    'nome': exam.nome,
                    'area_especialidade': exam.area_especialidade
                }
                for exam_id, exam in config_manager.examinadores.items()
            ]
    except Exception as e:
        print(f"Erro ao listar examinadores: {e}")
    
    return render_template('chat_integrado.html', examinadores=examinadores)

@app.route('/api/upload_document', methods=['POST'])
def upload_document():
    """API para upload e processamento de documentos no chat"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'Nenhum arquivo enviado'})
        
        file = request.files['file']
        file_id = request.form.get('file_id', '')
        examinador_id = request.form.get('examinador_id', '')
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Nome do arquivo vazio'})
        
        if not examinador_id:
            return jsonify({'success': False, 'error': 'ID do examinador obrigatório'})
        
        # Processar arquivo baseado na extensão
        filename = secure_filename(file.filename)
        file_extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        
        content = ""
        file_type = "unknown"
        
        if file_extension == 'txt':
            content = extract_text_from_txt(file)
            file_type = "text"
        elif file_extension == 'pdf':
            content = extract_text_from_pdf(file)
            file_type = "pdf"
        elif file_extension == 'docx':
            content = extract_text_from_docx(file)
            file_type = "docx"
        elif file_extension in ['png', 'jpg', 'jpeg']:
            content = extract_text_from_image(file)
            file_type = "image"
        else:
            return jsonify({'success': False, 'error': f'Formato {file_extension} não suportado'})
        
        if not content.strip():
            return jsonify({'success': False, 'error': 'Não foi possível extrair texto do arquivo'})
        
        return jsonify({
            'success': True,
            'file_id': file_id,
            'content': content[:2000] + "..." if len(content) > 2000 else content,  # Limitar para preview
            'full_content': content,
            'file_type': file_type,
            'filename': filename
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Erro ao processar arquivo: {str(e)}'})

# ===== SISTEMA DE CHAT UNIFICADO SEM LANGGRAPH =====

def determinar_tipo_agente(message, tipo_operacao):
    """Determina o tipo de agente baseado na mensagem e operação"""
    message_lower = message.lower()
    
    # Palavras-chave para geração de questões
    palavras_geracao = ["elaborar", "elabore", "criar", "crie", "gerar", "gere", 
                        "formular", "formule", "desenvolver", "desenvolva",
                        "questão", "questões", "pergunta", "exercício", "prova"]
    
    # Palavras-chave para correção
    palavras_correcao = ["corrigir", "corrija", "correção", "avaliar", "avalie", 
                         "nota", "pontuação", "feedback", "revisar", "revise"]
    
    if any(palavra in message_lower for palavra in palavras_geracao):
        return "gerador"
    elif any(palavra in message_lower for palavra in palavras_correcao):
        return "corretor"
    elif tipo_operacao == "revisar":
        return "revisor"
    else:
        return "consultor"

def processar_chat_unificado(examinador_config, message, tipo_operacao, web_search=True, use_rag=True, conversation_history=[], uploaded_documents=[]):
    """
    Função unificada para processar todas as operações de chat sem LangGraph.
    Usa um único LLM com acesso a todos os recursos: RAG, documentos, web search, prompts personalizados.
    """
    try:
        if not examinador_config:
            return {"error": "Perfil do examinador não encontrado"}
            
        # Extrair dados do perfil do examinador
        nome = examinador_config.nome
        area = examinador_config.area_especialidade  
        estilo = examinador_config.estilo_cobranca
        nivel_rigor = getattr(examinador_config, 'nivel_rigor', 'Médio')
        contexto_experiencia = getattr(examinador_config, 'contexto_experiencia', '')
        bibliografia = getattr(examinador_config, 'bibliografia', [])
        criterios = getattr(examinador_config, 'criterios_avaliacao', [])
        prompt_sistema = getattr(examinador_config, 'prompt_sistema', '')
        examinador_id = getattr(examinador_config, 'id', '')
        
        # Buscar materiais RAG se habilitado - EXPANDIDO para incluir TODOS os documentos
        materiais_rag = ""
        if use_rag and examinador_id:
            # Usar None para buscar TODOS os documentos relevantes (até 50)
            materiais_rag = buscar_materiais_rag(examinador_id, message, area, top_k=None)
            if materiais_rag:
                materiais_rag = f"\n\n📚 **MATERIAIS DE REFERÊNCIA DO EXAMINADOR (BUSCA EXPANDIDA):**\n{materiais_rag}"
        
        # Realizar web search se habilitado
        web_results = ""
        if web_search:
            search_query = f"{message} {area}"
            web_results = realizar_web_search(search_query, area)
            if web_results:
                web_results = f"\n\n🌐 **PESQUISA WEB ATUALIZADA:**\n{web_results}"
        
        # Contexto de documentos enviados
        doc_context = ""
        if uploaded_documents:
            doc_context = "\n\n📄 **DOCUMENTOS ANALISADOS:**\n"
            for doc in uploaded_documents:
                doc_context += f"- {doc['name']}: {doc['content'][:500]}...\n"
        
        # Contexto do histórico da conversa - CRUCIAL PARA CONTINUIDADE
        # Filtrar apenas histórico do examinador atual para evitar contaminação de contexto
        history_context = ""
        if conversation_history:
            history_context = "\n\n=== HISTÓRICO DA CONVERSA ANTERIOR ===\n"
            examinador_current_id = getattr(examinador_config, 'id', '')
            
            # Filtrar mensagens do examinador atual (mais permissivo)
            filtered_history = []
            for h in conversation_history[-10:]:  # Considerar até 10 mensagens recentes
                h_examinador = h.get('examinador_id', '')
                # Incluir se: examinador_id bate, OU se não tem examinador_id, OU se nome bate
                # MAIS PERMISSIVO: incluir sempre que não há conflito claro de examinador
                should_include = (
                    h_examinador == examinador_current_id or  # ID exato
                    h_examinador == nome or                   # Nome exato
                    h_examinador == '' or                     # Sem ID
                    not h_examinador or                       # Campo vazio/None
                    h_examinador == examinador_id             # ID passado na requisição
                )
                
                if should_include:
                    filtered_history.append(h)
            
            print(f"📜 Histórico filtrado: {len(filtered_history)} de {len(conversation_history)} mensagens para {nome}")
            
            # Manter apenas as últimas 5 interações do examinador atual
            for h in filtered_history[-5:]:
                history_context += f"Usuário: {h.get('user', '')}\n"
                history_context += f"Você ({nome}): {h.get('assistant', '')[:300]}...\n\n"
            
            if filtered_history:
                history_context += "=== FIM DO HISTÓRICO ===\n"
            else:
                history_context = ""  # Não mostrar histórico se não há mensagens do examinador atual
        
        # Construir prompt estilo chatbot conversacional
        prompt = f"""Você é {nome}, um assistente de IA especializado em {area}. {contexto_experiencia if contexto_experiencia else ''}

ESTILO DE CONVERSA:
- Seja natural, amigável e conversacional como o ChatGPT
- Mantenha respostas CONCISAS (máximo 3-4 parágrafos)
- Use linguagem clara e acessível
- Seja direto ao ponto, sem formalidades excessivas

{f'Bibliografia principal: {", ".join(bibliografia[:3])}' if bibliografia else ''}

{history_context}
{materiais_rag}
{web_results}
{doc_context}

Usuário: {message}

INSTRUÇÕES:
• Responda de forma conversacional e direta
• Se pedir uma questão: crie APENAS a questão, sem gabarito
• Se pedir para responder: dê a resposta baseada no contexto anterior  
• Se pedir explicação: seja didático mas conciso
• Mantenha continuidade natural da conversa
• Use exemplos práticos quando relevante

FONTES (formato expandido - cite TODAS as fontes disponíveis):

---
📚 **FONTES CONSULTADAS (EXPANDIDO):**
[Liste TODAS as fontes disponíveis - tanto as que usou diretamente quanto as disponíveis para aprofundamento]

**MATERIAIS RAG DO EXAMINADOR:**
• [Liste todos os materiais internos encontrados]

**FONTES WEB (até 20):**
• [Liste todas as fontes web encontradas com URLs]

**OUTROS RECURSOS:**
• [Bibliografia, documentos enviados, etc.]

**Inclua o máximo de fontes possível para dar ao usuário acesso completo ao conhecimento disponível.**"""
        
        # Determinar tipo de agente baseado na mensagem
        agent_type = determinar_tipo_agente(message, tipo_operacao)
        print(f"🎯 Tipo de agente detectado: {agent_type} para mensagem: {message[:50]}...")
        
        # Chamar LLM com o prompt construído e tipo de agente correto
        response = chamar_openrouter_llm(prompt, agent_type=agent_type)
        
        return {
            "success": True,
            "response": response,
            "tipo_operacao": tipo_operacao,
            "examinador": nome,
            "area": area,
            "recursos_usados": {
                "rag": bool(materiais_rag),
                "web_search": bool(web_results),
                "documentos": bool(uploaded_documents),
                "historico": bool(conversation_history)
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Erro ao processar chat: {str(e)}"
        }

@app.route('/api/chat/invoke', methods=['POST'])
def invoke_chat_system():
    """
    Ponto de entrada único para o sistema de chat unificado sem LangGraph.
    """
    print("🔥 REGULAR ENDPOINT CHAMADO! (deveria usar streaming)")
    try:
        data = request.json
        message = data.get('message')
        examinador_id = data.get('examinador_id')
        tipo_operacao = data.get('tipo_operacao', 'consultar')
        conversation_history = data.get('history', [])
        use_web_search = bool(data.get('use_web_search', False))
        use_rag = bool(data.get('use_rag', True))
        uploaded_documents = data.get('documents', [])

        if not message or not examinador_id:
            return jsonify({'error': 'Mensagem e ID do examinador são obrigatórios'}), 400
        
        # Carregar configuração do examinador
        examinador_config = None
        if config_manager:
            # Tentar carregar diretamente pelo ID
            examinador_config = config_manager.carregar_examinador_sync(examinador_id)
            
            # Se não encontrar, procurar na lista
            if not examinador_config:
                examinadores = config_manager.listar_examinadores_sync()
                for exam_nome in examinadores:
                    if exam_nome == examinador_id:
                        examinador_config = config_manager.carregar_examinador_sync(exam_nome)
                        break
        
        if not examinador_config:
            return jsonify({'error': 'Examinador não encontrado'}), 404
        
        # Processar com função unificada
        result = processar_chat_unificado(
            examinador_config=examinador_config,
            message=message,
            tipo_operacao=tipo_operacao,
            web_search=use_web_search,
            use_rag=use_rag,
            conversation_history=conversation_history,
            uploaded_documents=uploaded_documents
        )

        return jsonify(result)

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'Erro interno no servidor: {str(e)}'}), 500

@app.route('/api/chat/stream', methods=['POST'])
def stream_chat_response():
    """
    Endpoint para streaming de respostas em tempo real
    """
    print("🔥 STREAMING ENDPOINT CHAMADO!")
    try:
        data = request.json
        message = data.get('message')
        examinador_id = data.get('examinador_id')
        use_web_search = bool(data.get('use_web_search', False))
        use_rag = bool(data.get('use_rag', True))
        conversation_history = data.get('history', [])
        
        print(f"📨 Dados recebidos no streaming:")
        print(f"  - Message: {message}")
        print(f"  - Examinador: {examinador_id}")
        print(f"  - Use Web: {use_web_search}")
        print(f"  - Use RAG: {use_rag}")
        print(f"  - History length: {len(conversation_history)}")
        
        if not message or not examinador_id:
            return Response("data: " + json.dumps({'error': 'Mensagem e examinador obrigatórios'}) + "\n\n", 
                          mimetype='text/event-stream')
        
        # Carregar configuração do examinador
        examinador_config = config_manager.carregar_examinador_sync(examinador_id)
        if not examinador_config:
            return Response("data: " + json.dumps({'error': 'Examinador não encontrado'}) + "\n\n",
                          mimetype='text/event-stream')
        
        def generate_stream():
            try:
                # Importar workflow
                from workflow import create_workflow
                from state import AgentState
                
                # Enviar evento de início
                yield "data: " + json.dumps({"type": "start", "message": "Inicializando workflow..."}) + "\n\n"
                
                # Criar instância do workflow
                workflow = create_workflow()
                
                yield "data: " + json.dumps({"type": "status", "message": "Analisando intenção..."}) + "\n\n"
                
                # Preparar estado inicial
                initial_state = AgentState(
                    question=message,
                    examinador_id=examinador_id,
                    session_id=f"stream_{int(time.time())}",
                    conversation_history=conversation_history,
                    rag_results=[],
                    web_results=[],
                    intent="",
                    final_response="",
                    execution_path=[],
                    sources_used=[]
                )
                
                # Executar workflow e capturar estado intermediário
                last_node = None
                final_result = None
                steps_count = 0
                max_steps = 10  # Limite de segurança
                
                # Configuração para o checkpointer do LangGraph
                config = {
                    "configurable": {
                        "thread_id": f"stream_{int(time.time())}_{examinador_id}"
                    }
                }
                
                print(f"🚀 Iniciando workflow stream para: {message}")
                
                for step in workflow.stream(initial_state, config=config):
                    steps_count += 1
                    current_node = list(step.keys())[0] if step else None
                    
                    print(f"📍 Stream Step {steps_count}: {current_node}")
                    
                    if current_node != last_node:
                        if current_node == "intent_detection":
                            yield "data: " + json.dumps({"type": "status", "message": "Detectando intenção da mensagem..."}) + "\n\n"
                        elif current_node == "parallel_search":
                            if use_rag:
                                yield "data: " + json.dumps({"type": "status", "message": "Buscando materiais internos (RAG)..."}) + "\n\n"
                            if use_web_search:
                                yield "data: " + json.dumps({"type": "status", "message": "Pesquisando na internet..."}) + "\n\n"
                        elif current_node == "generate_response":
                            yield "data: " + json.dumps({"type": "status", "message": "Gerando resposta com IA..."}) + "\n\n"
                        
                        last_node = current_node
                    
                    final_result = step
                    
                    # Limite de segurança
                    if steps_count >= max_steps:
                        print(f"⚠️ Limite de steps atingido ({max_steps}), finalizando...")
                        break
                
                print(f"✅ Workflow stream concluído em {steps_count} steps")
                
                # Extrair resultado final
                if final_result:
                    state_key = list(final_result.keys())[0]
                    final_state = final_result[state_key]
                    response_text = final_state.get('final_response', 'Erro: resposta não gerada')
                    
                    # Simular streaming palavra por palavra da resposta final
                    yield "data: " + json.dumps({"type": "status", "message": "Transmitindo resposta..."}) + "\n\n"
                    
                    words = response_text.split()
                    for i, word in enumerate(words):
                        yield "data: " + json.dumps({"type": "content", "content": word + " "}) + "\n\n"
                        time.sleep(0.02)  # Velocidade de streaming
                    
                    # Sinalizar fim
                    yield "data: " + json.dumps({"type": "done", "sources": final_state.get('sources_used', [])}) + "\n\n"
                else:
                    yield "data: " + json.dumps({"type": "error", "message": "Workflow não retornou resultado"}) + "\n\n"
                    
            except Exception as e:
                yield "data: " + json.dumps({"type": "error", "message": f"Erro no workflow: {str(e)}"}) + "\n\n"
        
        return Response(stream_with_context(generate_stream()), 
                       mimetype='text/event-stream',
                       headers={
                           'Cache-Control': 'no-cache',
                           'Connection': 'keep-alive',
                           'Access-Control-Allow-Origin': '*'
                       })
        
    except Exception as e:
        return Response("data: " + json.dumps({'error': str(e)}) + "\n\n", 
                       mimetype='text/event-stream')

# ===== FUNCIONALIDADES DE CHAT =====
# Sistema de chat unificado sem dependências do LangGraph

# Sistema de sessões de chat
chat_sessions = {}

class ChatSession:
    def __init__(self, session_id, examinador_id):
        self.session_id = session_id
        self.examinador_id = examinador_id
        self.messages = []
        self.context_history = ""
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        
    def add_message(self, message, response, operation_type):
        self.messages.append({
            'timestamp': datetime.now(),
            'message': message,
            'response': response,
            'operation_type': operation_type,
            'examinador_id': self.examinador_id  # Incluir ID do examinador
        })
        self.last_activity = datetime.now()
        self._update_context()
        
    def _update_context(self):
        """Atualiza o contexto histórico mantendo as últimas 5 interações"""
        recent_messages = self.messages[-5:]  # Manter últimas 5 mensagens
        context_parts = []
        
        for msg in recent_messages:
            context_parts.append(f"USUÁRIO: {msg['message']}")
            context_parts.append(f"ASSISTENTE: {msg['response'][:200]}...")
            
        self.context_history = "\n\n".join(context_parts)
        
    def get_context(self):
        """Retorna o contexto formatado para incluir no prompt"""
        if not self.context_history:
            return ""
        return f"\n\n=== HISTÓRICO DA CONVERSA ===\n{self.context_history}\n=== FIM DO HISTÓRICO ===\n"
        
    def is_expired(self, hours=2):
        """Verifica se a sessão expirou (default: 2 horas)"""
        return (datetime.now() - self.last_activity).total_seconds() > (hours * 3600)

def get_or_create_session(session_id, examinador_id):
    """Obtém ou cria uma sessão de chat"""
    # Limpar sessões expiradas
    clean_expired_sessions()
    
    # Verificar se existe sessão e se o examinador mudou
    if session_id in chat_sessions and not chat_sessions[session_id].is_expired():
        existing_session = chat_sessions[session_id]
        if existing_session.examinador_id != examinador_id:
            # Examinador mudou - criar nova sessão
            print(f"⚠️ Examinador mudou de {existing_session.examinador_id} para {examinador_id} - criando nova sessão")
            chat_sessions[session_id] = ChatSession(session_id, examinador_id)
    elif session_id not in chat_sessions or chat_sessions[session_id].is_expired():
        chat_sessions[session_id] = ChatSession(session_id, examinador_id)
    
    return chat_sessions[session_id]

def clean_expired_sessions():
    """Remove sessões expiradas"""
    expired_sessions = [sid for sid, session in chat_sessions.items() if session.is_expired()]
    for sid in expired_sessions:
        del chat_sessions[sid]

# Sistema de chat unificado
print("✅ Sistema de chat unificado pronto para uso")

# Funções auxiliares para geração de respostas via LLM real
import requests
import json

def chamar_openrouter_llm(prompt, model="openai/gpt-4o", agent_type="consultor"):
    """Chama o OpenRouter para gerar resposta natural via LLM com modelo específico por agente"""
    
    # Mapear modelos específicos por tipo de agente
    modelos_agentes = {
        "gerador": "google/gemini-2.5-pro",  # Gemini 2.5 Pro para geração de questões
        "corretor": "anthropic/claude-sonnet-4",  # Claude Sonnet 4.0 para correção
        "consultor": "google/gemini-2.5-pro",  # Gemini 2.5 Pro para consultas
        "revisor": "anthropic/claude-sonnet-4"  # Claude Sonnet 4 para revisão
    }
    
    # Mapear limites de tokens por tipo de agente (2024 best practices - context window expandido)
    tokens_por_agente = {
        "gerador": 16000,   # Questões discursivas com RAG expandido e múltiplas fontes
        "corretor": 12000,  # Análises detalhadas com contexto completo
        "consultor": 8192,  # Consultas com RAG e web search expandidos (padrão 2024)
        "revisor": 6000     # Revisões com contexto adequado
    }
    
    # Usar modelo específico do agente se disponível
    modelo_final = modelos_agentes.get(agent_type, model)
    max_tokens_final = tokens_por_agente.get(agent_type, 2500)
    
    try:
        api_key = os.getenv('OPENROUTER_API_KEY')
        if not api_key:
            return "Erro: Chave API do OpenRouter não encontrada"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "http://localhost:5001",
            "X-Title": "Banca Examinadora Virtual",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": modelo_final,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": max_tokens_final
        }
        
        print(f"🤖 Chamando {modelo_final} ({agent_type}) com {max_tokens_final} tokens máx.")
        
        url = "https://openrouter.ai/api/v1/chat/completions"
        response = requests.post(url, json=data, headers=headers, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            # Fallback inteligente baseado no modelo e agente
            print(f"OpenRouter falhou para {modelo_final}, tentando fallback direto...")
            return try_direct_api_fallback(prompt, agent_type, modelo_final)
            
    except Exception as e:
        print(f"Erro OpenRouter: {str(e)}, tentando fallback direto...")
        return try_direct_api_fallback(prompt, agent_type, modelo_final)

def try_direct_api_fallback(prompt, agent_type, original_model):
    """Tenta fallback direto para APIs específicas baseado no modelo e agente"""
    try:
        # Gemini models - fallback para API direta do Google
        if "gemini" in original_model.lower():
            return call_gemini_direct(prompt)
        
        # Claude models - fallback para API direta da Anthropic
        elif "claude" in original_model.lower():
            return call_claude_direct(prompt)
        
        # Fallback genérico para OpenAI GPT-4
        else:
            return call_openai_direct(prompt)
            
    except Exception as e:
        print(f"Erro no fallback direto: {str(e)}")
        return f"Erro: Não foi possível processar sua solicitação. Modelos indisponíveis."

def call_gemini_direct(prompt):
    """Fallback direto para Gemini via API Google"""
    try:
        import google.generativeai as genai
        
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise Exception("Chave API do Google não encontrada")
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-pro')
        
        response = model.generate_content(prompt)
        return response.text
        
    except ImportError:
        print("Biblioteca google-generativeai não instalada, tentando via requests...")
        return call_gemini_via_requests(prompt)
    except Exception as e:
        print(f"Erro Gemini direto: {str(e)}")
        return call_openai_direct(prompt)

def call_gemini_via_requests(prompt):
    """Fallback para Gemini via requests direto"""
    try:
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise Exception("Chave API do Google não encontrada")
        
        url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-pro:generateContent?key={api_key}"
        
        # Gemini é usado principalmente para "gerador", então usar limite alto
        max_tokens = 8000 if "elabore" in prompt.lower() or "questão" in prompt.lower() else 3000
        
        data = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": max_tokens
            }
        }
        
        print(f"🤖 Fallback Gemini direto com {max_tokens} tokens máx.")
        
        headers = {"Content-Type": "application/json"}
        response = requests.post(url, json=data, headers=headers, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            return result['candidates'][0]['content']['parts'][0]['text']
        else:
            raise Exception(f"Erro API Gemini: {response.status_code}")
            
    except Exception as e:
        print(f"Erro Gemini via requests: {str(e)}")
        return call_openai_direct(prompt)

def call_claude_direct(prompt):
    """Fallback direto para Claude via API Anthropic"""
    try:
        import anthropic
        
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise Exception("Chave API da Anthropic não encontrada")
        
        client = anthropic.Anthropic(api_key=api_key)
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=8000,
            temperature=0.7,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.content[0].text
        
    except ImportError:
        print("Biblioteca anthropic não instalada, tentando via requests...")
        return call_claude_via_requests(prompt)
    except Exception as e:
        print(f"Erro Claude direto: {str(e)}")
        return call_openai_direct(prompt)

def call_claude_via_requests(prompt):
    """Fallback para Claude via requests direto"""
    try:
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise Exception("Chave API da Anthropic não encontrada")
        
        url = "https://api.anthropic.com/v1/messages"
        
        headers = {
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": 8000,
            "temperature": 0.7,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        
        response = requests.post(url, json=data, headers=headers, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            return result['content'][0]['text']
        else:
            raise Exception(f"Erro API Claude: {response.status_code}")
            
    except Exception as e:
        print(f"Erro Claude via requests: {str(e)}")
        return call_openai_direct(prompt)

def call_openai_direct(prompt):
    """Fallback final para OpenAI GPT-4"""
    try:
        import openai
        
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise Exception("Chave API da OpenAI não encontrada")
        
        client = openai.OpenAI(api_key=api_key)
        
        # Aumentar tokens para questões elaboradas
        max_tokens = 8000 if "elabore" in prompt.lower() or "questão" in prompt.lower() else 3000
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=max_tokens
        )
        
        print(f"🤖 Fallback OpenAI direto com {max_tokens} tokens máx.")
        
        return response.choices[0].message.content
        
    except ImportError:
        print("Biblioteca openai não instalada, tentando via requests...")
        return call_openai_via_requests(prompt)
    except Exception as e:
        print(f"Erro OpenAI direto: {str(e)}")
        return f"Erro: Todas as APIs falharam. Detalhes: {str(e)}"

def call_openai_via_requests(prompt):
    """Fallback final via requests para OpenAI"""
    try:
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise Exception("Chave API da OpenAI não encontrada")
        
        url = "https://api.openai.com/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Aumentar tokens para questões elaboradas
        max_tokens = 8000 if "elabore" in prompt.lower() or "questão" in prompt.lower() else 3000
        
        data = {
            "model": "gpt-4o",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": max_tokens
        }
        
        print(f"🤖 Fallback OpenAI requests com {max_tokens} tokens máx.")
        
        response = requests.post(url, json=data, headers=headers, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            raise Exception(f"Erro API OpenAI: {response.status_code} - {response.text}")
            
    except Exception as e:
        return f"Erro: Todas as APIs falharam. Último erro: {str(e)}"

def buscar_materiais_rag(examinador_id, query, area_especialidade, top_k=None):
    """Busca materiais relevantes na base vetorial RAG do examinador"""
    try:
        if not vector_manager:
            return ""
            
        # Realizar busca multi-database (específico + geral)
        search_query = f"{query} {area_especialidade}"
        # Converter None para um número alto para busca ilimitada
        limite_busca = 50 if top_k is None else top_k
        
        resultados = vector_manager.buscar_multi_database(
            query=search_query, 
            examinador_id=examinador_id, 
            limite=limite_busca, 
            usar_geral=True
        )
        
        if not resultados:
            # Fallback: tentar busca apenas no banco geral
            try:
                resultados = vector_manager.main_db.buscar_documentos(search_query, n_results=limite_busca)
                if not resultados:
                    # Fallback final: busca com termos mais simples
                    simple_query = query.split()[0] if query.split() else "direito"
                    resultados = vector_manager.main_db.buscar_documentos(simple_query, n_results=limite_busca)
            except Exception as e:
                print(f"Erro na busca RAG fallback: {e}")
                return ""
            if not resultados:
                return ""
        
        # Formatar resultados para o prompt
        materiais_contexto = "\n📚 **MATERIAIS DA BASE DE CONHECIMENTO:**\n"
        
        for i, resultado in enumerate(resultados, 1):
            titulo = resultado.get('titulo', f'Documento {i}')
            conteudo = resultado.get('conteudo', '')[:500]  # Limitar tamanho
            fonte = resultado.get('fonte', 'Material interno')
            fonte_db = resultado.get('fonte_db', 'geral')
            categoria = resultado.get('categoria', 'Geral')
            score = resultado.get('score', resultado.get('similaridade', 0.0))
            
            materiais_contexto += f"\n**{i}. {titulo}** (DB: {fonte_db})\n"
            materiais_contexto += f"📄 {conteudo}{'...' if len(resultado.get('conteudo', '')) > 500 else ''}\n"
            materiais_contexto += f"🔗 Fonte: {fonte} | Relevância: {score:.3f}\n"
        
        materiais_contexto += f"\n📋 **TOTAL DE MATERIAIS CONSULTADOS: {len(resultados)}**\n"
        
        return materiais_contexto
        
    except Exception as e:
        print(f"Erro na busca RAG: {str(e)}")
        return ""

def realizar_web_search(query, area_especialidade):
    """Realiza web search usando as APIs disponíveis (Tavily, Serper, Wikipedia) com LINKS e FONTES"""
    import requests  # Importar requests localmente
    try:
        resultados_web = ""
        fontes_encontradas = []
        
        # Tavily Academic Search (OTIMIZADO)
        try:
            tavily_key = os.getenv('TAVILY_API_KEY')
            if tavily_key:
                url = "https://api.tavily.com/search"
                payload = {
                    "api_key": tavily_key,
                    "query": f"{query} {area_especialidade} academic research",
                    "search_depth": "advanced",
                    "include_answer": True,
                    "include_domains": [
                        "scholar.google.com", "jstor.org", "scielo.org", "researchgate.net",
                        "stf.jus.br", "stj.jus.br", "tse.jus.br", "tst.jus.br", "tcu.gov.br",
                        "conjur.com.br", "jusbrasil.com.br", "migalhas.com.br", "jota.info",
                        "planalto.gov.br", "senado.leg.br", "camara.leg.br"
                    ],
                    "max_results": 20,
                    "include_raw_content": True
                }
                headers = {
                    "Content-Type": "application/json"
                }
                response = requests.post(url, json=payload, headers=headers, timeout=12)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('results'):
                        resultados_web += f"\n🎓 **Tavily Academic ({len(data['results'])} resultados):**\n"
                        for i, result in enumerate(data['results'][:12], 1):
                            title = result.get('title', 'Artigo Acadêmico')
                            content = result.get('content', '')[:300]
                            url = result.get('url', '')
                            score = result.get('score', 0.0)
                            resultados_web += f"{i}. **{title}** (Relevância: {score:.2f})\n"
                            resultados_web += f"   📄 {content}...\n"
                            if url:
                                resultados_web += f"   🔗 Fonte: {url}\n"
                                fontes_encontradas.append(f"[Tavily Academic] {title}: {url}")
                        
                        # Incluir resposta resumida se disponível
                        if data.get('answer'):
                            resultados_web += f"\n💡 **Resumo Tavily**: {data['answer'][:200]}...\n"
        except Exception as e:
            print(f"Erro Tavily: {e}")
            pass
        
        # Serper Google Search (OTIMIZADO)
        try:
            serper_key = os.getenv('SERPER_API_KEY')
            if serper_key:
                url = "https://google.serper.dev/search"
                payload = {
                    "q": f"{query} {area_especialidade} jurisprudência tribunal decisão",
                    "num": 20,
                    "gl": "br",  # Geolocalização Brasil
                    "hl": "pt",  # Idioma português
                    "type": "search"
                }
                headers = {
                    "X-API-KEY": serper_key,
                    "Content-Type": "application/json"
                }
                response = requests.post(url, json=payload, headers=headers, timeout=8)
                if response.status_code == 200:
                    data = response.json()
                    total_results = 0
                    
                    # Resultados orgânicos
                    if data.get('organic'):
                        resultados_web += f"\n⚖️ **Serper Jurisprudência ({len(data['organic'])} resultados):**\n"
                        for i, result in enumerate(data['organic'][:12], 1):
                            title = result.get('title', 'Decisão Judicial')
                            snippet = result.get('snippet', '')[:250]
                            link = result.get('link', '')
                            resultados_web += f"{i}. **{title}**\n"
                            resultados_web += f"   📄 {snippet}...\n"
                            if link:
                                resultados_web += f"   🔗 Fonte: {link}\n"
                                fontes_encontradas.append(f"[Serper Jurisprudência] {title}: {link}")
                        total_results += len(data['organic'][:12])
                    
                    # Knowledge Graph (se disponível)
                    if data.get('knowledgeGraph'):
                        kg = data['knowledgeGraph']
                        if kg.get('description'):
                            resultados_web += f"\n📚 **Definição**: {kg['description'][:200]}...\n"
                    
                    # Answer Box (se disponível)
                    if data.get('answerBox'):
                        answer = data['answerBox']
                        if answer.get('answer'):
                            resultados_web += f"\n💡 **Resposta Direta**: {answer['answer'][:200]}...\n"
                        elif answer.get('snippet'):
                            resultados_web += f"\n💡 **Resumo**: {answer['snippet'][:200]}...\n"
                    
                    if total_results > 0:
                        resultados_web += f"\n📊 **Total de fontes jurídicas consultadas: {total_results}**\n"
                        
        except Exception as e:
            print(f"Erro Serper: {e}")
            pass
        
        # Buscas especializadas em sites jurídicos específicos
        juridical_sites = [
            {
                "name": "STF - Supremo Tribunal Federal",
                "query_template": f"site:stf.jus.br {query} {area_especialidade}",
                "icon": "⚖️"
            },
            {
                "name": "STJ - Superior Tribunal de Justiça", 
                "query_template": f"site:stj.jus.br {query} {area_especialidade}",
                "icon": "🏛️"
            },
            {
                "name": "JusBrasil - Jurisprudência",
                "query_template": f"site:jusbrasil.com.br {query} {area_especialidade} jurisprudencia",
                "icon": "📚"
            },
            {
                "name": "Planalto - Legislação",
                "query_template": f"site:planalto.gov.br {query} {area_especialidade} lei decreto",
                "icon": "📜"
            }
        ]
        
        # Executar buscas especializadas se Serper estiver disponível
        if os.getenv('SERPER_API_KEY'):
            for site in juridical_sites:
                try:
                    payload = {
                        "q": site["query_template"],
                        "num": 8,
                        "gl": "br",
                        "hl": "pt",
                        "type": "search"
                    }
                    response = requests.post("https://google.serper.dev/search", 
                                           json=payload, 
                                           headers={"X-API-KEY": os.getenv('SERPER_API_KEY'), "Content-Type": "application/json"}, 
                                           timeout=8)
                    
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('organic'):
                            site_results = data['organic'][:3]  # Top 3 por site
                            if site_results:
                                resultados_web += f"\n{site['icon']} **{site['name']} ({len(site_results)} resultados):**\n"
                                for i, result in enumerate(site_results, 1):
                                    title = result.get('title', 'Documento')
                                    snippet = result.get('snippet', '')[:200]
                                    link = result.get('link', '')
                                    resultados_web += f"{i}. **{title}**\n"
                                    resultados_web += f"   📄 {snippet}...\n"
                                    if link:
                                        resultados_web += f"   🔗 Fonte: {link}\n"
                                        fontes_encontradas.append(f"[{site['name']}] {title}: {link}")
                except Exception as e:
                    print(f"Erro busca {site['name']}: {e}")
                    continue
        
        # Google Books Search para literatura jurídica
        try:
            if os.getenv('SERPER_API_KEY'):
                books_payload = {
                    "q": f"site:books.google.com.br {query} {area_especialidade} direito",
                    "num": 8,
                    "gl": "br",
                    "hl": "pt",
                    "type": "search"
                }
                response = requests.post("https://google.serper.dev/search", 
                                       json=books_payload, 
                                       headers={"X-API-KEY": os.getenv('SERPER_API_KEY'), "Content-Type": "application/json"}, 
                                       timeout=8)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('organic'):
                        books_results = data['organic'][:6]
                        if books_results:
                            resultados_web += f"\n📖 **Google Books - Literatura Jurídica ({len(books_results)} resultados):**\n"
                            for i, result in enumerate(books_results, 1):
                                title = result.get('title', 'Livro')
                                snippet = result.get('snippet', '')[:150]
                                link = result.get('link', '')
                                resultados_web += f"{i}. **{title}**\n"
                                resultados_web += f"   📄 {snippet}...\n"
                                if link:
                                    resultados_web += f"   🔗 Fonte: {link}\n"
                                    fontes_encontradas.append(f"[Google Books] {title}: {link}")
        except Exception as e:
            print(f"Erro Google Books: {e}")
            pass
        
        # Wikipedia Search
        try:
            wiki_query = query.replace(" ", "_")
            url = f"https://pt.wikipedia.org/api/rest_v1/page/summary/{wiki_query}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
            }
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code == 200:
                data = response.json()
                if data.get('extract'):
                    title = data.get('title', 'Wikipedia')
                    extract = data['extract'][:300]
                    wiki_url = data.get('content_urls', {}).get('desktop', {}).get('page', '')
                    resultados_web += f"\n📚 **Wikipedia:**\n• **{title}**: {extract}...\n"
                    if wiki_url:
                        resultados_web += f"  🔗 Fonte: {wiki_url}\n"
                        fontes_encontradas.append(f"[Wikipedia] {title}: {wiki_url}")
        except Exception as e:
            print(f"Erro Wikipedia: {e}")
            pass
        
        # Estatísticas de busca
        total_sources = len(fontes_encontradas)
        academic_sources = len([f for f in fontes_encontradas if any(x in f.lower() for x in ['tavily', 'scholar', 'scielo', 'researchgate'])])
        juridical_sources = len([f for f in fontes_encontradas if any(x in f.lower() for x in ['stf', 'stj', 'jusbrasil', 'planalto'])])
        
        # Resumo final da pesquisa
        if fontes_encontradas:
            resultados_web += f"\n🎯 **RESUMO DA PESQUISA WEB:**\n"
            resultados_web += f"• **Total de fontes:** {total_sources}\n"
            resultados_web += f"• **Fontes acadêmicas:** {academic_sources}\n" 
            resultados_web += f"• **Fontes jurídicas:** {juridical_sources}\n"
            resultados_web += f"• **Outras fontes:** {total_sources - academic_sources - juridical_sources}\n"
            
            resultados_web += f"\n📋 **LISTA COMPLETA DE FONTES ({total_sources}):**\n"
            for i, fonte in enumerate(fontes_encontradas, 1):
                resultados_web += f"{i}. {fonte}\n"
        else:
            resultados_web += f"\n⚠️ **Nenhuma fonte web encontrada para: {query}**\n"
            
        return resultados_web
        
    except Exception as e:
        return f"\n⚠️ Erro na pesquisa web: {str(e)}"

def gerar_questao_exemplo(examinador_config, message, web_search, document_context=""):
    """Gera uma questão usando LLM real baseada no perfil COMPLETO do examinador com WEB SEARCH REAL e RAG"""
    try:
        if not examinador_config:
            return "Erro: Perfil do examinador não encontrado"
            
        # Extrair TODOS os dados do perfil
        nome = examinador_config.nome
        area = examinador_config.area_especialidade
        estilo = examinador_config.estilo_cobranca
        nivel_rigor = getattr(examinador_config, 'nivel_rigor', 'Médio')
        contexto_experiencia = getattr(examinador_config, 'contexto_experiencia', '')
        bibliografia = getattr(examinador_config, 'bibliografia', [])
        criterios = getattr(examinador_config, 'criterios_avaliacao', [])
        prompt_sistema = getattr(examinador_config, 'prompt_sistema', '')
        peso_bibliografia = getattr(examinador_config, 'peso_bibliografia', 1.0)
        peso_jurisprudencia = getattr(examinador_config, 'peso_jurisprudencia', 1.0)
        examinador_id = getattr(examinador_config, 'id', '')
        
        # BUSCAR MATERIAIS RAG RELEVANTES
        materiais_rag = ""
        if examinador_id:
            materiais_rag = buscar_materiais_rag(examinador_id, message, area, top_k=None)
        
        # REALIZAR WEB SEARCH REAL se solicitado
        web_search_results = ""
        if web_search:
            search_query = f"{message} {area} jurisprudência atualizada"
            web_search_results = realizar_web_search(search_query, area)
        
        # Construir prompt ESPECÍFICO para GERAÇÃO DE QUESTÃO (sem espelho)
        prompt = f"""{prompt_sistema if prompt_sistema else f'Você é {nome}, especialista em {area}.'}

PERFIL COMPLETO DO EXAMINADOR:
- Nome: {nome}
- Área: {area}
- Estilo de Cobrança: {estilo}
- Nível de Rigor: {nivel_rigor}
- Contexto/Experiência: {contexto_experiencia}

BIBLIOGRAFIA PRINCIPAL:
{chr(10).join([f'• {bib}' for bib in bibliografia]) if bibliografia else '• Bibliografia não especificada'}

CRITÉRIOS DE AVALIAÇÃO:
{chr(10).join([f'• {crit}' for crit in criterios]) if criterios else '• Critérios não especificados'}

PESOS:
- Bibliografia: {peso_bibliografia}
- Jurisprudência: {peso_jurisprudencia}

SOLICITAÇÃO DO USUÁRIO: "{message}"

{document_context}

{materiais_rag if materiais_rag else ""}

{web_search_results if web_search_results else ""}

INSTRUÇÕES ESPECÍFICAS PARA GERAÇÃO DE QUESTÃO:
- APENAS elabore a questão, NÃO forneça a resposta ou gabarito
- A questão deve ser clara, bem estruturada e desafiadora
- Use seu perfil completo e experiência específica
- Considere os critérios de avaliação listados
- Baseie-se na bibliografia principal mencionada
- Mantenha o estilo {estilo} com rigor {nivel_rigor}
- {contexto_experiencia}
{"- Use as informações atualizadas da pesquisa web para enriquecer a questão" if web_search_results else ""}

IMPORTANTE: 
- NÃO inclua resposta, gabarito ou espelho
- NÃO faça correção antecipada
- APENAS apresente a questão e aguarde a resposta do usuário
- Termine com: "Aguardo sua resposta para proceder com a correção."
- **SEMPRE cite as fontes consultadas após a questão**

FORMATO OBRIGATÓRIO PARA FONTES (após a questão):
---
📚 **FONTES CONSULTADAS:**
• Se usou materiais internos: "Material interno: [nome específico]"
• Se usou web search: "Web: [título] - [URL]"  
• Se usou bibliografia: "Bibliografia: [autor - obra]"

Elabore APENAS a questão acadêmica seguindo exatamente seu perfil."""

        response = chamar_openrouter_llm(prompt, agent_type="gerador")
        return response
        
    except Exception as e:
        return f"Erro ao gerar questão: {str(e)}"

def gerar_correcao_exemplo(examinador_config, message, uploaded_documents=[]):
    """Gera correção individualizada usando LLM real baseada no perfil COMPLETO do examinador com RAG"""
    try:
        if not examinador_config:
            return "Erro: Perfil do examinador não encontrado"
            
        # Extrair dados do perfil
        nome = examinador_config.nome
        area = examinador_config.area_especialidade
        estilo = examinador_config.estilo_cobranca
        nivel_rigor = getattr(examinador_config, 'nivel_rigor', 'Médio')
        contexto_experiencia = getattr(examinador_config, 'contexto_experiencia', '')
        bibliografia = getattr(examinador_config, 'bibliografia', [])
        criterios = getattr(examinador_config, 'criterios_avaliacao', [])
        prompt_sistema = getattr(examinador_config, 'prompt_sistema', '')
        examinador_id = getattr(examinador_config, 'id', '')
        
        # BUSCAR MATERIAIS RAG RELEVANTES para correção
        materiais_rag = ""
        if examinador_id:
            materiais_rag = buscar_materiais_rag(examinador_id, message, area, top_k=None)
        
        doc_context = ""
        if uploaded_documents:
            doc_context = "\n\nDOCUMENTOS PARA ANÁLISE:\n"
            for doc in uploaded_documents:
                doc_context += f"- {doc['name']}: {doc['content'][:800]}...\n"
        
        prompt = f"""{prompt_sistema if prompt_sistema else f'Você é {nome}, especialista em {area}.'}

PERFIL COMPLETO DO EXAMINADOR:
- Nome: {nome}
- Área: {area}
- Estilo de Cobrança: {estilo}
- Nível de Rigor: {nivel_rigor}
- Contexto/Experiência: {contexto_experiencia}

CRITÉRIOS DE AVALIAÇÃO QUE VOCÊ USA:
{chr(10).join([f'• {crit}' for crit in criterios]) if criterios else '• Critérios não especificados'}

BIBLIOGRAFIA DE REFERÊNCIA:
{chr(10).join([f'• {bib}' for bib in bibliografia]) if bibliografia else '• Bibliografia não especificada'}

RESPOSTA DO USUÁRIO PARA CORREÇÃO: "{message}"
{doc_context}

{materiais_rag if materiais_rag else ""}

INSTRUÇÕES ESPECÍFICAS PARA CORREÇÃO:
- Analise a resposta do usuário de forma detalhada e construtiva
- Use seus critérios de avaliação específicos listados acima
- Baseie-se na bibliografia de referência mencionada
- Mantenha o estilo {estilo} com rigor {nivel_rigor}
- {contexto_experiencia}
- Forneça feedback construtivo e detalhado
- Inclua sugestões específicas baseadas na sua bibliografia
- Atribua uma nota ou conceito baseado nos critérios
- Identifique pontos fortes e áreas para melhoria
- Sugira estudos complementares específicos

ESTRUTURA DA CORREÇÃO:
1. **AVALIAÇÃO GERAL** (conceito/nota)
2. **PONTOS FORTES** identificados na resposta
3. **PONTOS PARA MELHORIA** com explicações detalhadas
4. **SUGESTÕES DE ESTUDO** baseadas na bibliografia
5. **COMENTÁRIOS FINAIS** encorajadores

Faça uma correção detalhada e pedagógica seguindo exatamente seu perfil de examinador."""

        response = chamar_openrouter_llm(prompt, agent_type="corretor")
        return response
        
    except Exception as e:
        return f"Erro ao gerar correção: {str(e)}"

def gerar_resposta_geral(examinador_config, message, web_search=True):
    """Gera resposta geral usando LLM real baseada no perfil do examinador com WEB SEARCH REAL e RAG"""
    try:
        if not examinador_config:
            return "Erro: Perfil do examinador não encontrado"
            
        # Extrair dados do perfil
        nome = examinador_config.nome
        area = examinador_config.area_especialidade
        estilo = examinador_config.estilo_cobranca
        contexto_experiencia = getattr(examinador_config, 'contexto_experiencia', 'Professor experiente')
        bibliografia = examinador_config.bibliografia or []
        prompt_sistema = examinador_config.prompt_sistema
        examinador_id = getattr(examinador_config, 'id', '')
        
        # BUSCAR MATERIAIS RAG RELEVANTES para consulta
        materiais_rag = ""
        if examinador_id:
            materiais_rag = buscar_materiais_rag(examinador_id, message, area, top_k=None)
        
        # Realizar web search se habilitado
        web_search_results = ""
        if web_search:
            search_query = f"{message} {area}"
            web_search_results = realizar_web_search(search_query, area)
        
        prompt = f"""{prompt_sistema if prompt_sistema else f'Você é {nome}, especialista em {area}.'}

PERFIL DO EXAMINADOR:
- Nome: {nome}
- Área: {area}
- Estilo: {estilo}
- Contexto/Experiência: {contexto_experiencia}

BIBLIOGRAFIA PRINCIPAL:
{chr(10).join([f'• {bib}' for bib in bibliografia]) if bibliografia else '• Bibliografia não especificada'}

CONSULTA DO USUÁRIO: "{message}"

{materiais_rag if materiais_rag else ""}

{web_search_results if web_search_results else ""}

INSTRUÇÕES ESPECÍFICAS PARA CONSULTA:
- Responda como {nome}, mantendo sua personalidade e expertise de professor
- Use seu conhecimento específico em {area}
- {contexto_experiencia}
- Se for cumprimento, seja amigável mas mantenha o tom professoral
- Se for pergunta técnica, explique com clareza e didática pedagógica
- Baseie-se na bibliografia mencionada quando relevante
- Mantenha o estilo {estilo} mas seja acessível e educativo
- Forneça exemplos práticos quando apropriado
- Sugira leituras complementares se pertinente
{"- Use as informações atualizadas da pesquisa web para enriquecer sua resposta" if web_search_results else ""}

MODO: CONSULTA EDUCACIONAL
Responda de forma didática e professoral, como um mentor experiente orientando um estudante."""

        response = chamar_openrouter_llm(prompt, agent_type="consultor")
        return response
        
    except Exception as e:
        return f"Erro ao gerar resposta geral: {str(e)}"

def revisar_correcao(examinador_config, correcao_original, resposta_usuario, questao_original=""):
    """Revisor analisa a correção feita pelo corretor e sugere melhorias com RAG"""
    try:
        if not examinador_config:
            return "Erro: Perfil do examinador não encontrado"
            
        # Extrair dados do perfil
        nome = examinador_config.nome
        area = examinador_config.area_especialidade
        estilo = examinador_config.estilo_cobranca
        contexto_experiencia = getattr(examinador_config, 'contexto_experiencia', 'Professor experiente')
        bibliografia = examinador_config.bibliografia or []
        criterios = examinador_config.criterios_avaliacao or []
        prompt_sistema = examinador_config.prompt_sistema
        examinador_id = getattr(examinador_config, 'id', '')
        
        # BUSCAR MATERIAIS RAG RELEVANTES para revisão
        materiais_rag = ""
        if examinador_id:
            # Buscar com base na resposta do usuário e correção
            search_query = f"{resposta_usuario} {questao_original}"
            materiais_rag = buscar_materiais_rag(examinador_id, search_query, area, top_k=None)
        
        prompt = f"""{prompt_sistema if prompt_sistema else f'Você é {nome}, especialista em {area}.'}

PERFIL COMPLETO DO EXAMINADOR:
- Nome: {nome}
- Área: {area}
- Estilo de Cobrança: {estilo}
- Contexto/Experiência: {contexto_experiencia}

CRITÉRIOS DE AVALIAÇÃO:
{chr(10).join([f'• {crit}' for crit in criterios]) if criterios else '• Critérios não especificados'}

BIBLIOGRAFIA DE REFERÊNCIA:
{chr(10).join([f'• {bib}' for bib in bibliografia]) if bibliografia else '• Bibliografia não especificada'}

CONTEXTO PARA REVISÃO:
{f"QUESTÃO ORIGINAL: {questao_original}" if questao_original else ""}

RESPOSTA DO USUÁRIO: "{resposta_usuario}"

CORREÇÃO FEITA PELO CORRETOR:
{correcao_original}

{materiais_rag if materiais_rag else ""}

INSTRUÇÕES ESPECÍFICAS PARA REVISÃO:
- Você é o REVISOR SÊNIOR, analisando a correção feita pelo corretor
- Avalie se a correção está adequada aos seus critérios de avaliação
- Verifique se todos os pontos importantes foram abordados
- Analise se a nota/conceito atribuído está justo
- Identifique pontos que podem ser melhorados na correção
- Sugira ajustes pedagógicos se necessário
- Mantenha o estilo {estilo} mas seja construtivo
- {contexto_experiencia}

ESTRUTURA DA REVISÃO:
1. **VALIDAÇÃO DA CORREÇÃO** (aprovada/ajustes necessários)
2. **PONTOS POSITIVOS** da correção realizada
3. **SUGESTÕES DE MELHORIA** (se houver)
4. **COMENTÁRIO PEDAGÓGICO ADICIONAL** para o estudante
5. **RECOMENDAÇÃO FINAL** sobre a avaliação

IMPORTANTE: Seja construtivo tanto para o estudante quanto para validar/melhorar a correção.

Faça uma revisão pedagógica e construtiva da correção apresentada."""

        response = chamar_openrouter_llm(prompt, agent_type="revisor")
        return response
        
    except Exception as e:
        return f"Erro ao revisar correção: {str(e)}"

def fluxo_colaborativo_completo(examinador_config, message, tipo_operacao, web_search=True, uploaded_documents=[], questao_gerada=""):
    """Gerencia o fluxo colaborativo completo entre os agentes"""
    try:
        respostas_agentes = []
        
        if tipo_operacao == 'gerar_questao':
            # 1. Gerador cria questão
            questao = gerar_questao_exemplo(examinador_config, message, web_search)
            respostas_agentes.append({
                'agent': 'gerador',
                'model': 'GPT-4o',
                'response': questao,
                'type': 'questao'
            })
            return respostas_agentes
            
        elif tipo_operacao == 'corrigir_resposta':
            # 1. Corretor analisa resposta
            correcao = gerar_correcao_exemplo(examinador_config, message, uploaded_documents)
            respostas_agentes.append({
                'agent': 'corretor', 
                'model': 'Claude Sonnet 4.0',
                'response': correcao,
                'type': 'correcao'
            })
            
            # 2. Revisor analisa a correção (automático)
            revisao = revisar_correcao(examinador_config, correcao, message, questao_gerada)
            respostas_agentes.append({
                'agent': 'revisor',
                'model': 'GPT-5 Turbo', 
                'response': revisao,
                'type': 'revisao'
            })
            
            return respostas_agentes
            
        else:  # consultar
            # Consultor responde diretamente
            consulta = gerar_resposta_geral(examinador_config, message, web_search)
            respostas_agentes.append({
                'agent': 'consultor',
                'model': 'GPT-5 Turbo',
                'response': consulta,
                'type': 'consulta'
            })
            return respostas_agentes
            
    except Exception as e:
        return [{'agent': 'sistema', 'response': f"Erro no fluxo colaborativo: {str(e)}", 'type': 'erro'}]

# Eventos SocketIO para chat (sempre definidos)
@socketio.on('connect')
def handle_connect():
    print('Cliente conectado ao chat')
    emit('connection_response', {'status': 'connected'})

@socketio.on('disconnect')
def handle_disconnect():
    print('Cliente desconectado do chat')

# Função para agentes lerem documentos enviados
def ler_documento_enviado(document_id: str, document_name: str) -> str:
    """Lê o conteúdo completo de um documento enviado pelo usuário"""
    # Esta função será chamada pelos agentes para acessar documentos
    return f"Conteúdo do documento {document_name} (ID: {document_id}) será acessado dinamicamente"

@socketio.on('chat_message')
def handle_chat_message(data):
    """Processar mensagem do chat usando sistema unificado"""
    try:
        message = data.get('message', '')
        examinador_id = data.get('examinador_id', '')
        tipo_operacao = data.get('tipo_operacao', 'consultar')
        web_search = data.get('web_search', True)
        use_rag = data.get('use_rag', True)
        uploaded_documents = data.get('uploaded_documents', [])
        session_id = data.get('session_id', f"session_{request.sid}")
        
        if not message or not examinador_id:
            emit('chat_error', {'error': 'Mensagem e examinador são obrigatórios'})
            return
        
        # Obter ou criar sessão de chat
        session = get_or_create_session(session_id, examinador_id)
        
        # Preparar histórico da conversa
        conversation_history = []
        if session.messages:
            for msg in session.messages[-5:]:  # Últimas 5 mensagens
                conversation_history.append({
                    'user': msg['message'],
                    'assistant': msg['response'],
                    'examinador_id': msg.get('examinador_id', session.examinador_id)  # Incluir ID do examinador
                })
        
        # Carregar configuração do examinador
        examinador_config = None
        if config_manager:
            # Tentar carregar diretamente pelo ID
            examinador_config = config_manager.carregar_examinador_sync(examinador_id)
            
            # Se não encontrar, procurar na lista
            if not examinador_config:
                examinadores = config_manager.listar_examinadores_sync()
                for exam_nome in examinadores:
                    if exam_nome == examinador_id:
                        examinador_config = config_manager.carregar_examinador_sync(exam_nome)
                        break
        
        if not examinador_config:
            emit('chat_error', {'error': 'Examinador não encontrado'})
            return
        
        # Processar com função unificada
        emit('processing_start', {'status': 'Processando sua mensagem...'})  
        
        result = processar_chat_unificado(
            examinador_config=examinador_config,
            message=message,
            tipo_operacao=tipo_operacao,
            web_search=web_search,
            use_rag=use_rag,
            conversation_history=conversation_history,
            uploaded_documents=uploaded_documents
        )
        
        if result.get('success'):
            # Adicionar à sessão
            session.add_message(message, result['response'], tipo_operacao)
            
            # Emitir resposta
            emit('chat_response', {
                'response': result['response'],
                'tipo_operacao': tipo_operacao,
                'examinador': result.get('examinador'),
                'area': result.get('area'),
                'recursos_usados': result.get('recursos_usados', {})
            })
        else:
            emit('chat_error', {'error': result.get('error', 'Erro desconhecido')})
        
    except Exception as e:
        emit('chat_error', {'error': f'Erro ao processar mensagem: {str(e)}'})

@app.route('/excluir_examinador/<examinador_id>', methods=['POST'])
def excluir_examinador(examinador_id):
    """Excluir completamente um examinador e todos os seus dados"""
    try:
        import shutil
        
        # Verificar se examinador existe
        perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
        if not perfil_path.exists():
            flash('Examinador não encontrado', 'error')
            return redirect(url_for('index'))
        
        # Carregar nome do examinador para feedback
        try:
            with open(perfil_path, 'r', encoding='utf-8') as f:
                perfil = yaml.safe_load(f)
                nome_examinador = perfil.get('nome', examinador_id)
        except:
            nome_examinador = examinador_id
        
        # Lista de itens a serem removidos
        itens_removidos = []
        
        # 1. Remover perfil YAML
        if perfil_path.exists():
            perfil_path.unlink()
            itens_removidos.append("Perfil YAML")
        
        # 2. Remover prompt personalizado
        prompt_path = Path(f"data/examinadores/prompts/{examinador_id}.txt")
        if prompt_path.exists():
            prompt_path.unlink()
            itens_removidos.append("Prompt personalizado")
        
        # 3. Remover pasta de materiais
        materiais_path = Path(f"data/examinadores/materiais/{examinador_id}")
        if materiais_path.exists():
            shutil.rmtree(materiais_path)
            itens_removidos.append("Pasta de materiais")
        
        # 4. Remover banco vetorial específico
        vectordb_path = Path(f"data/examinadores/vectordb/{examinador_id}")
        if vectordb_path.exists():
            shutil.rmtree(vectordb_path)
            itens_removidos.append("Banco vetorial")
        
        # 5. Remover do cache do sistema (se existir)
        try:
            # Limpar cache do gerenciador de configurações
            if hasattr(config_manager, 'cache') and examinador_id in config_manager.cache:
                del config_manager.cache[examinador_id]
            
            # Limpar cache do gerenciador de vetores
            if hasattr(vector_manager, 'databases') and examinador_id in vector_manager.databases:
                del vector_manager.databases[examinador_id]
            
            itens_removidos.append("Cache do sistema")
        except Exception as e:
            print(f"Aviso: Erro ao limpar cache: {e}")
        
        # Feedback de sucesso
        itens_texto = ", ".join(itens_removidos)
        flash(f'Examinador "{nome_examinador}" removido com sucesso! Itens removidos: {itens_texto}', 'success')
        
        return redirect(url_for('index'))
        
    except Exception as e:
        flash(f'Erro ao remover examinador: {str(e)}', 'error')
        return redirect(url_for('examinador_detalhes', examinador_id=examinador_id))

@app.route('/api/listar_examinadores')
def api_listar_examinadores():
    """API para listar todos os examinadores"""
    try:
        perfis_path = Path("data/examinadores/perfis")
        if not perfis_path.exists():
            return jsonify([])
        
        examinadores = []
        for arquivo in perfis_path.glob("*.yaml"):
            try:
                with open(arquivo, 'r', encoding='utf-8') as f:
                    perfil = yaml.safe_load(f)
                    if perfil:
                        examinadores.append({
                            'id': arquivo.stem,
                            'nome': perfil.get('nome', arquivo.stem),
                            'area': perfil.get('area_especialidade', 'Não especificada')
                        })
            except Exception as e:
                print(f"Erro ao carregar {arquivo}: {e}")
        
        return jsonify(examinadores)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/deletar_examinador/<examinador_id>', methods=['POST'])
def deletar_examinador(examinador_id):
    """Deletar examinador (cuidado!)"""
    try:
        # Remover perfil
        perfil_path = Path(f"data/examinadores/perfis/{examinador_id}.yaml")
        if perfil_path.exists():
            perfil_path.unlink()
        
        # Remover prompt
        prompt_path = Path(f"data/examinadores/prompts/{examinador_id}_sistema.txt")
        if prompt_path.exists():
            prompt_path.unlink()
        
        # Remover materiais (opcional - comentado por segurança)
        # materiais_path = Path(f"data/examinadores/materiais/{examinador_id}")
        # if materiais_path.exists():
        #     shutil.rmtree(materiais_path)
        
        flash(f'Examinador {examinador_id} removido (materiais preservados)', 'success')
        return redirect(url_for('index'))
    
    except Exception as e:
        flash(f'Erro ao remover examinador: {str(e)}', 'error')
        return redirect(url_for('index'))

if __name__ == '__main__':
    import sys
    
    # Verificar se está sendo executado pelo Streamlit
    if 'streamlit' in sys.modules or any('streamlit' in arg for arg in sys.argv):
        print("🎯 Modo Streamlit detectado - Flask desabilitado")
    else:
        import argparse
        
        parser = argparse.ArgumentParser(description='Frontend da Banca Examinadora Virtual')
        parser.add_argument('--port', type=int, default=5001, help='Porta do servidor (padrão: 5001)')
        parser.add_argument('--host', default='0.0.0.0', help='Host do servidor (padrão: 0.0.0.0)')
        args = parser.parse_args()
        
        print("🌐 Frontend da Banca Examinadora Virtual")
        print(f"📍 Acesse: http://localhost:{args.port}")
        print("🔧 Pressione Ctrl+C para parar")
        
        # Usar SocketIO para chat em tempo real
        print("🚀 Iniciando com suporte ao chat em tempo real")
        socketio.run(
            app,
            host=args.host,
            port=args.port,
            debug=True,
            allow_unsafe_werkzeug=True  # Permitir em desenvolvimento
        )
