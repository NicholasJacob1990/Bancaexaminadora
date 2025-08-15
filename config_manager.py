#!/usr/bin/env python3
"""
Gerenciador de configurações e estrutura de dados modular.
Organiza materiais, perfis de examinadores e configurações em estrutura separada.
"""
import os
import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
import aiofiles
from pydantic import BaseModel

class ExaminadorConfig(BaseModel):
    nome: str
    area_especialidade: str
    prompt_sistema: str
    prompt_contexto: str
    bibliografia: List[str]
    estilo_cobranca: str
    criterios_avaliacao: List[str]
    peso_bibliografia: float = 1.0
    peso_jurisprudencia: float = 1.0
    nivel_rigor: str = "medio"  # baixo, medio, alto
    preferencias_resposta: Dict[str, Any] = {}

class MaterialConfig(BaseModel):
    titulo: str
    descricao: str
    tipo: str  # documento, jurisprudencia, doutrina, lei
    tags: List[str]
    prioridade: int = 1  # 1-5, sendo 5 mais importante
    fonte: str
    data_atualizacao: Optional[str] = None

class ConfigManager:
    """Gerenciador de configurações e estrutura de dados."""
    
    def __init__(self, base_path: str = "./data"):
        self.base_path = Path(base_path)
        self.setup_directories()
        
        # Caminhos das pastas principais
        self.paths = {
            "examinadores": self.base_path / "examinadores",
            "materiais": self.base_path / "materiais",
            "prompts": self.base_path / "prompts", 
            "vectordb": self.base_path / "vectordb",
            "config": self.base_path / "config",
            "logs": self.base_path / "logs"
        }
        
        print(f"✓ Gerenciador de configurações inicializado em: {self.base_path}")
    
    def setup_directories(self):
        """Cria a estrutura de diretórios necessária."""
        directories = [
            "examinadores/perfis",
            "examinadores/prompts",
            "materiais/documentos",
            "materiais/jurisprudencia", 
            "materiais/doutrina",
            "materiais/legislacao",
            "prompts/sistema",
            "prompts/contexto",
            "vectordb",
            "config",
            "logs"
        ]
        
        for dir_path in directories:
            full_path = self.base_path / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
    
    async def carregar_examinador(self, examinador_id: str) -> Optional[ExaminadorConfig]:
        """Carrega configuração de um examinador."""
        config_file = self.paths["examinadores"] / "perfis" / f"{examinador_id}.yaml"
        
        if not config_file.exists():
            return None
        
        try:
            async with aiofiles.open(config_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(await f.read())
                return ExaminadorConfig(**data)
        except Exception as e:
            print(f"Erro ao carregar examinador {examinador_id}: {e}")
            return None
    
    async def salvar_examinador(self, examinador_id: str, config: ExaminadorConfig):
        """Salva configuração de um examinador."""
        config_file = self.paths["examinadores"] / "perfis" / f"{examinador_id}.yaml"
        
        try:
            data = config.model_dump()
            async with aiofiles.open(config_file, 'w', encoding='utf-8') as f:
                await f.write(yaml.dump(data, default_flow_style=False, allow_unicode=True))
            print(f"✓ Examinador {examinador_id} salvo")
        except Exception as e:
            print(f"Erro ao salvar examinador {examinador_id}: {e}")
    
    async def listar_examinadores(self) -> List[str]:
        """Lista todos os examinadores disponíveis."""
        perfis_dir = self.paths["examinadores"] / "perfis"
        examinadores = []
        
        for arquivo in perfis_dir.glob("*.yaml"):
            examinadores.append(arquivo.stem)
        
        return sorted(examinadores)
    
    def listar_examinadores_sync(self) -> List[str]:
        """Lista todos os examinadores disponíveis (versão síncrona)."""
        perfis_dir = self.paths["examinadores"] / "perfis"
        examinadores = []
        
        for arquivo in perfis_dir.glob("*.yaml"):
            examinadores.append(arquivo.stem)
        
        return sorted(examinadores)
    
    def carregar_examinador_sync(self, examinador_id: str) -> Optional[ExaminadorConfig]:
        """Carrega configuração de examinador (versão síncrona)."""
        config_file = self.paths["examinadores"] / "perfis" / f"{examinador_id}.yaml"
        
        if not config_file.exists():
            return None
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            # Garantir que prompt_sistema existe
            if 'prompt_sistema' not in data:
                data['prompt_sistema'] = data.get('prompt_contexto', '')
            
            return ExaminadorConfig(**data)
        except Exception as e:
            print(f"Erro ao carregar examinador {examinador_id}: {e}")
            return None
    
    @property
    def examinadores(self) -> Dict[str, ExaminadorConfig]:
        """Propriedade para acessar todos os examinadores carregados."""
        examinadores_dict = {}
        examinadores_ids = self.listar_examinadores_sync()
        
        for exam_id in examinadores_ids:
            exam_config = self.carregar_examinador_sync(exam_id)
            if exam_config:
                examinadores_dict[exam_id] = exam_config
        
        return examinadores_dict
    
    async def carregar_prompt_sistema(self, examinador_id: str) -> str:
        """Carrega prompt de sistema específico do examinador."""
        prompt_file = self.paths["examinadores"] / "prompts" / f"{examinador_id}_sistema.txt"
        
        if prompt_file.exists():
            async with aiofiles.open(prompt_file, 'r', encoding='utf-8') as f:
                return await f.read()
        
        # Fallback para prompt genérico
        prompt_generico = self.paths["prompts"] / "sistema" / "generico.txt"
        if prompt_generico.exists():
            async with aiofiles.open(prompt_generico, 'r', encoding='utf-8') as f:
                return await f.read()
        
        return "Você é um examinador experiente. Analise a pergunta e forneça uma resposta fundamentada."
    
    async def carregar_materiais_metadata(self) -> Dict[str, MaterialConfig]:
        """Carrega metadados de todos os materiais."""
        metadata_file = self.paths["config"] / "materiais_metadata.yaml"
        
        if not metadata_file.exists():
            return {}
        
        try:
            async with aiofiles.open(metadata_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(await f.read())
                return {
                    material_id: MaterialConfig(**config)
                    for material_id, config in data.items()
                }
        except Exception as e:
            print(f"Erro ao carregar metadados de materiais: {e}")
            return {}
    
    async def salvar_materiais_metadata(self, materiais: Dict[str, MaterialConfig]):
        """Salva metadados dos materiais."""
        metadata_file = self.paths["config"] / "materiais_metadata.yaml"
        
        try:
            data = {
                material_id: config.model_dump()
                for material_id, config in materiais.items()
            }
            async with aiofiles.open(metadata_file, 'w', encoding='utf-8') as f:
                await f.write(yaml.dump(data, default_flow_style=False, allow_unicode=True))
        except Exception as e:
            print(f"Erro ao salvar metadados de materiais: {e}")
    
    def obter_caminho_material(self, tipo: str, nome_arquivo: str) -> Path:
        """Retorna o caminho completo para um material baseado no tipo."""
        tipo_map = {
            "documento": "documentos",
            "jurisprudencia": "jurisprudencia",
            "doutrina": "doutrina", 
            "legislacao": "legislacao"
        }
        
        subpasta = tipo_map.get(tipo, "documentos")
        return self.paths["materiais"] / subpasta / nome_arquivo
    
    async def criar_examinadores_exemplo(self):
        """Cria examinadores de exemplo se não existirem."""
        examinadores_exemplo = {
            "prof_silva": ExaminadorConfig(
                nome="Prof. Dr. João Silva",
                area_especialidade="Direito Constitucional",
                prompt_sistema="Você é o Prof. Dr. João Silva, especialista em Direito Constitucional com 20 anos de experiência acadêmica.",
                prompt_contexto="Suas respostas devem ser precisas, fundamentadas na doutrina clássica e na jurisprudência do STF. Sempre cite artigos constitucionais relevantes e precedentes importantes.",
                bibliografia=[
                    "MENDES, Gilmar Ferreira. Curso de Direito Constitucional",
                    "BARROSO, Luís Roberto. Curso de Direito Constitucional Contemporâneo",
                    "SILVA, José Afonso da. Curso de Direito Constitucional Positivo"
                ],
                estilo_cobranca="Rigoroso e técnico, exige fundamentação jurídica sólida",
                criterios_avaliacao=[
                    "Conhecimento dos princípios constitucionais fundamentais",
                    "Domínio da jurisprudência do STF",
                    "Capacidade de argumentação jurídica",
                    "Precisão técnica na linguagem jurídica"
                ],
                peso_bibliografia=1.5,
                peso_jurisprudencia=2.0,
                nivel_rigor="alto",
                preferencias_resposta={
                    "incluir_artigos": True,
                    "citar_precedentes": True,
                    "estilo_formal": True
                }
            ),
            
            "dra_santos": ExaminadorConfig(
                nome="Dra. Maria Santos",
                area_especialidade="Direito Civil",
                prompt_sistema="Você é a Dra. Maria Santos, especialista em Direito Civil com foco em contratos e responsabilidade civil.",
                prompt_contexto="Suas respostas devem ser práticas, com exemplos do cotidiano jurídico e sempre considerando as implicações do Código Civil de 2002.",
                bibliografia=[
                    "GONÇALVES, Carlos Roberto. Direito Civil Brasileiro",
                    "VENOSA, Sílvio de Salvo. Direito Civil",
                    "GAGLIANO, Pablo Stolze. Novo Curso de Direito Civil"
                ],
                estilo_cobranca="Prático e aplicado, valoriza conhecimento das situações cotidianas",
                criterios_avaliacao=[
                    "Conhecimento do Código Civil de 2002",
                    "Capacidade de análise de casos práticos",
                    "Domínio dos contratos em espécie",
                    "Aplicação prática dos institutos civilistas"
                ],
                peso_bibliografia=1.2,
                peso_jurisprudencia=1.0,
                nivel_rigor="medio",
                preferencias_resposta={
                    "incluir_exemplos": True,
                    "casos_praticos": True,
                    "linguagem_acessivel": True
                }
            )
        }
        
        for exam_id, config in examinadores_exemplo.items():
            if not (self.paths["examinadores"] / "perfis" / f"{exam_id}.yaml").exists():
                await self.salvar_examinador(exam_id, config)
    
    async def criar_prompts_exemplo(self):
        """Cria prompts de exemplo."""
        prompt_generico = """Você é um examinador experiente e qualificado em sua área de especialidade.

Instruções gerais:
1. Analise cuidadosamente a pergunta apresentada
2. Consulte a base de conhecimento relevante
3. Forneça uma resposta fundamentada e precisa
4. Cite fontes quando apropriado
5. Mantenha o nível técnico adequado ao contexto

Sua resposta deve ser:
- Tecnicamente precisa
- Bem fundamentada
- Clara e objetiva
- Adequada ao nível da consulta"""

        prompt_file = self.paths["prompts"] / "sistema" / "generico.txt"
        async with aiofiles.open(prompt_file, 'w', encoding='utf-8') as f:
            await f.write(prompt_generico)
    
    async def inicializar(self):
        """Inicializa o gerenciador com dados de exemplo."""
        await self.criar_examinadores_exemplo()
        await self.criar_prompts_exemplo()
        print("✓ Configurações iniciais criadas")

if __name__ == "__main__":
    import asyncio
    
    async def main():
        config = ConfigManager()
        await config.inicializar()
        
        # Listar examinadores
        examinadores = await config.listar_examinadores()
        print(f"Examinadores disponíveis: {examinadores}")
        
        # Carregar um examinador
        if examinadores:
            exam_config = await config.carregar_examinador(examinadores[0])
            print(f"Configuração do {examinadores[0]}: {exam_config.nome}")
    
    asyncio.run(main())
