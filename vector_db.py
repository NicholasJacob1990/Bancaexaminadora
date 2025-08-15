#!/usr/bin/env python3
"""
Gerenciador de banco de vetores para a base de conhecimento.
"""
import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import numpy as np
from pydantic import BaseModel

class DocumentoVetor(BaseModel):
    id: str
    titulo: str
    conteudo: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None

class VectorDatabase:
    """Gerenciador do banco de vetores usando ChromaDB."""
    
    def __init__(self, db_path: str = "./data/vectordb", model_name: str = "all-MiniLM-L6-v2", 
                 collection_name: str = "base_conhecimento", collection_description: str = None):
        self.db_path = Path(db_path)
        self.db_path.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        
        # Inicializar ChromaDB
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Inicializar modelo de embeddings (compartilhado entre instâncias)
        if not hasattr(VectorDatabase, '_shared_model'):
            VectorDatabase._shared_model = SentenceTransformer(model_name)
            print(f"✓ Modelo de embeddings carregado: {model_name}")
        self.model = VectorDatabase._shared_model
        
        # Coleção específica
        description = collection_description or f"Coleção {collection_name}"
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": description}
        )
        
        print(f"✓ Banco de vetores '{collection_name}' inicializado em: {self.db_path}")
    
    def gerar_id_documento(self, titulo: str, conteudo: str) -> str:
        """Gera um ID único para o documento baseado no conteúdo."""
        content_hash = hashlib.md5(f"{titulo}{conteudo}".encode()).hexdigest()
        return f"doc_{content_hash[:16]}"
    
    def adicionar_documento(
        self, 
        titulo: str, 
        conteudo: str, 
        metadata: Dict[str, Any] = None
    ) -> str:
        """Adiciona um documento ao banco de vetores."""
        if metadata is None:
            metadata = {}
        
        doc_id = self.gerar_id_documento(titulo, conteudo)
        
        # Verificar se já existe
        try:
            existing = self.collection.get(ids=[doc_id])
            if existing['ids']:
                print(f"Documento '{titulo}' já existe no banco")
                return doc_id
        except:
            pass
        
        # Gerar embedding
        embedding = self.model.encode(conteudo).tolist()
        
        # Preparar metadata (ChromaDB só aceita str, int, float, bool, None)
        full_metadata = {
            "titulo": titulo,
            "tipo": metadata.get("tipo", "texto"),
            "tags": json.dumps(metadata.get("tags", [])),
            "fonte": metadata.get("fonte", "")
        }
        
        # Adicionar outros metadados, convertendo listas para strings
        for key, value in metadata.items():
            if key not in ["tags"]:  # tags já foi processado
                if isinstance(value, list):
                    full_metadata[key] = json.dumps(value)
                elif isinstance(value, (str, int, float, bool)) or value is None:
                    full_metadata[key] = value
                else:
                    full_metadata[key] = str(value)
        
        # Adicionar à coleção
        self.collection.add(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[conteudo],
            metadatas=[full_metadata]
        )
        
        print(f"✓ Documento '{titulo}' adicionado ao banco de vetores")
        return doc_id
    
    def buscar_documentos(
        self, 
        query: str, 
        n_results: int = 5,
        filtros: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """Busca documentos similares à query."""
        
        # Gerar embedding da query
        query_embedding = self.model.encode(query).tolist()
        
        # Preparar filtros
        where_clause = {}
        if filtros:
            for key, value in filtros.items():
                if key == "tags":
                    # Para tags, usar busca por substring
                    continue
                else:
                    where_clause[key] = value
        
        # Buscar na coleção
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_clause if where_clause else None,
            include=["documents", "metadatas", "distances"]
        )
        
        # Formatar resultados
        documentos = []
        for i in range(len(results['ids'][0])):
            doc = {
                "id": results['ids'][0][i],
                "titulo": results['metadatas'][0][i].get('titulo', ''),
                "conteudo": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "similaridade": 1 - results['distances'][0][i],  # Converter distância para similaridade
            }
            
            # Filtrar por tags se especificado
            if filtros and "tags" in filtros:
                doc_tags = json.loads(doc['metadata'].get('tags', '[]'))
                if not any(tag in doc_tags for tag in filtros["tags"]):
                    continue
            
            documentos.append(doc)
        
        return documentos
    
    def listar_documentos(self) -> List[Dict[str, Any]]:
        """Lista todos os documentos no banco."""
        results = self.collection.get(include=["documents", "metadatas"])
        
        documentos = []
        for i in range(len(results['ids'])):
            doc = {
                "id": results['ids'][i],
                "titulo": results['metadatas'][i].get('titulo', ''),
                "metadata": results['metadatas'][i],
                "preview": results['documents'][i][:200] + "..." if len(results['documents'][i]) > 200 else results['documents'][i]
            }
            documentos.append(doc)
        
        return documentos
    
    def remover_documento(self, doc_id: str) -> bool:
        """Remove um documento do banco."""
        try:
            self.collection.delete(ids=[doc_id])
            print(f"✓ Documento {doc_id} removido")
            return True
        except Exception as e:
            print(f"Erro ao remover documento {doc_id}: {e}")
            return False
    
    def obter_estatisticas(self) -> Dict[str, Any]:
        """Retorna estatísticas do banco de vetores."""
        total_docs = self.collection.count()
        
        # Obter tipos de documentos
        results = self.collection.get(include=["metadatas"])
        tipos = {}
        tags_count = {}
        
        for metadata in results['metadatas']:
            tipo = metadata.get('tipo', 'desconhecido')
            tipos[tipo] = tipos.get(tipo, 0) + 1
            
            doc_tags = json.loads(metadata.get('tags', '[]'))
            for tag in doc_tags:
                tags_count[tag] = tags_count.get(tag, 0) + 1
        
        return {
            "total_documentos": total_docs,
            "tipos_documento": tipos,
            "tags_mais_comuns": dict(sorted(tags_count.items(), key=lambda x: x[1], reverse=True)[:10]),
            "modelo_embedding": len(self.model.encode("test")) if hasattr(self.model, 'encode') else 384
        }

# Função utilitária para carregar documentos de uma pasta
def carregar_documentos_pasta(vector_db: VectorDatabase, pasta_path: str):
    """Carrega todos os documentos de uma pasta para o banco de vetores."""
    pasta = Path(pasta_path)
    if not pasta.exists():
        print(f"Pasta não encontrada: {pasta_path}")
        return
    
    arquivos_carregados = 0
    for arquivo in pasta.rglob("*"):
        if arquivo.is_file() and arquivo.suffix.lower() in ['.txt', '.md']:
            try:
                with open(arquivo, 'r', encoding='utf-8') as f:
                    conteudo = f.read()
                
                metadata = {
                    "tipo": arquivo.suffix.lower()[1:],  # Remove o ponto
                    "fonte": str(arquivo),
                    "tags": [arquivo.parent.name] if arquivo.parent.name != pasta.name else []
                }
                
                vector_db.adicionar_documento(
                    titulo=arquivo.stem,
                    conteudo=conteudo,
                    metadata=metadata
                )
                arquivos_carregados += 1
                
            except Exception as e:
                print(f"Erro ao carregar {arquivo}: {e}")
    
    print(f"✓ {arquivos_carregados} documentos carregados da pasta {pasta_path}")
    return arquivos_carregados

class MultiVectorManager:
    """Gerenciador de múltiplos bancos vetoriais para diferentes examinadores."""
    
    def __init__(self, base_path: str = "./data"):
        self.base_path = Path(base_path)
        self.databases: Dict[str, VectorDatabase] = {}
        
        # Banco principal (geral)
        self.main_db = VectorDatabase(
            db_path=str(self.base_path / "vectordb"),
            collection_name="base_conhecimento_geral",
            collection_description="Base de conhecimento geral compartilhada"
        )
        self.databases["geral"] = self.main_db
        
    def get_examiner_db(self, examinador_id: str, criar_se_nao_existe: bool = True) -> Optional[VectorDatabase]:
        """Obtém o banco vetorial específico de um examinador."""
        if examinador_id in self.databases:
            return self.databases[examinador_id]
            
        if not criar_se_nao_existe:
            return None
            
        # Criar banco específico do examinador
        examiner_db_path = self.base_path / "examinadores" / "vectordb" / examinador_id
        examiner_db = VectorDatabase(
            db_path=str(examiner_db_path),
            collection_name=f"conhecimento_{examinador_id}",
            collection_description=f"Base de conhecimento específica do examinador {examinador_id}"
        )
        
        self.databases[examinador_id] = examiner_db
        print(f"✓ Banco vetorial criado para examinador: {examinador_id}")
        return examiner_db
    
    def buscar_multi_database(self, query: str, examinador_id: Optional[str] = None, 
                             limite: int = 10, usar_geral: bool = True) -> List[Dict[str, Any]]:
        """Busca em múltiplos bancos: específico do examinador + geral."""
        resultados_combinados = []
        
        # Buscar no banco específico do examinador (se existir)
        if examinador_id:
            examiner_db = self.get_examiner_db(examinador_id, criar_se_nao_existe=False)
            if examiner_db:
                resultados_examiner = examiner_db.buscar_documentos(query, n_results=limite//2)
                for resultado in resultados_examiner:
                    resultado['fonte_db'] = f'examiner_{examinador_id}'
                    resultado['score'] = resultado.get('similaridade', 0) * 1.2  # Boost para documentos específicos
                resultados_combinados.extend(resultados_examiner)
        
        # Buscar no banco geral
        if usar_geral:
            limite_geral = limite - len(resultados_combinados) if resultados_combinados else limite
            if limite_geral > 0:
                resultados_geral = self.main_db.buscar_documentos(query, n_results=limite_geral)
                for resultado in resultados_geral:
                    resultado['fonte_db'] = 'geral'
                    resultado['score'] = resultado.get('similaridade', 0)  # Padronizar campo score
                resultados_combinados.extend(resultados_geral)
        
        # Ordenar por score e limitar resultados
        resultados_combinados.sort(key=lambda x: x['score'], reverse=True)
        return resultados_combinados[:limite]
    
    def adicionar_documento_examiner(self, examinador_id: str, documento: DocumentoVetor) -> bool:
        """Adiciona documento ao banco específico do examinador."""
        examiner_db = self.get_examiner_db(examinador_id)
        doc_id = examiner_db.adicionar_documento(
            titulo=documento.titulo,
            conteudo=documento.conteudo,
            metadata=documento.metadata
        )
        return doc_id is not None
    
    def carregar_materiais_examiner(self, examinador_id: str, pasta_materiais: str) -> int:
        """Carrega materiais específicos do examinador de uma pasta."""
        examiner_db = self.get_examiner_db(examinador_id)
        return carregar_documentos_pasta(examiner_db, pasta_materiais)
    
    def listar_databases(self) -> List[str]:
        """Lista todos os bancos vetoriais disponíveis."""
        return list(self.databases.keys())
    
    def obter_estatisticas_completas(self) -> Dict[str, Any]:
        """Obtém estatísticas de todos os bancos vetoriais."""
        stats = {
            "total_databases": len(self.databases),
            "databases": {}
        }
        
        total_docs = 0
        for db_name, db in self.databases.items():
            db_stats = db.obter_estatisticas()
            stats["databases"][db_name] = db_stats
            total_docs += db_stats.get("total_documentos", 0)
        
        stats["total_documentos_sistema"] = total_docs
        return stats

if __name__ == "__main__":
    # Teste do sistema multi-banco
    manager = MultiVectorManager()
    
    # Adicionar documento de teste no banco geral
    doc_geral = DocumentoVetor(
        id="teste_geral",
        titulo="Documento Geral",
        conteudo="Este é um documento geral disponível para todos os examinadores.",
        metadata={"tipo": "geral", "autor": "sistema"}
    )
    manager.main_db.adicionar_documento(doc_geral)
    
    # Criar banco específico para um examinador
    doc_especifico = DocumentoVetor(
        id="teste_prof_silva",
        titulo="Material Específico Prof Silva",
        conteudo="Este material é específico para o Prof Silva sobre contratos.",
        metadata={"tipo": "especifico", "examinador": "prof_silva"}
    )
    manager.adicionar_documento_examiner("prof_silva", doc_especifico)
    
    # Buscar usando múltiplos bancos
    resultados = manager.buscar_multi_database("documento contratos", examinador_id="prof_silva")
    print(f"✓ Encontrados {len(resultados)} resultados combinados")
    for resultado in resultados:
        print(f"  - {resultado['titulo']} (score: {resultado['score']:.3f}, fonte: {resultado['fonte_db']})")
    
    # Estatísticas
    stats = manager.obter_estatisticas_completas()
    print(f"✓ Sistema com {stats['total_databases']} bancos e {stats['total_documentos_sistema']} documentos")
