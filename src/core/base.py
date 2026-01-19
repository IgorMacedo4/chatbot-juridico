"""
Classes base e interfaces para o sistema de geração de documentos.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, List, Optional


@dataclass
class ExtractionRule:
    """Regra de extração de dados via regex"""
    field_name: str
    pattern: str
    required: bool = True


@dataclass
class PromptTemplate:
    """Template de prompt para geração de narrativas"""
    system: str
    user: str
    output_format: str = "json"


class DocumentGenerator(ABC):
    """Interface base para geradores de documentos"""

    @abstractmethod
    def get_extraction_rules(self) -> List[ExtractionRule]:
        """Retorna regras de extração para este tipo de documento"""
        pass

    @abstractmethod
    def get_narrative_prompts(self) -> Dict[str, PromptTemplate]:
        """Retorna prompts de IA para narrativas"""
        pass

    @abstractmethod
    def get_template_id(self) -> str:
        """Retorna ID do template no Google Drive"""
        pass

    @abstractmethod
    def get_required_document_types(self) -> List[str]:
        """Retorna tipos de documentos necessários"""
        pass

    @abstractmethod
    def generate(self, client_folder_id: str) -> Dict[str, Any]:
        """Gera o documento completo"""
        pass


class DocumentRegistry:
    """Registro central de geradores de documentos (padrão Registry)"""

    _generators: Dict[str, DocumentGenerator] = {}

    @classmethod
    def register(cls, name: str, generator: DocumentGenerator):
        """Registra um novo gerador de documento"""
        cls._generators[name] = generator

    @classmethod
    def get(cls, name: str) -> Optional[DocumentGenerator]:
        """Obtém gerador por nome"""
        return cls._generators.get(name)

    @classmethod
    def list_available(cls) -> List[str]:
        """Lista todos os geradores disponíveis"""
        return list(cls._generators.keys())

    @classmethod
    def has(cls, name: str) -> bool:
        """Verifica se gerador existe"""
        return name in cls._generators
