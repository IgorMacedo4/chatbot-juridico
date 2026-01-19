"""
Motor genérico de extração de dados de documentos via regex.
Separa a lógica de extração (motor) das regras específicas (domínio).
"""
import re
from typing import Dict, List, Any, Optional
from src.utils import logger
from src.core.base import ExtractionRule


class DataExtractor:
    """
    Motor genérico de extração de dados usando regex.
    Recebe regras de extração e aplica nos documentos.
    """

    def extract(
        self,
        text: str,
        rules: List[ExtractionRule],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """
        Extrai dados do texto usando regras de regex.

        Args:
            text: Texto onde buscar dados
            rules: Lista de regras de extração
            context: Contexto adicional (documentos organizados, etc)

        Returns:
            Dicionário com dados extraídos {campo: valor}
        """
        extracted_data = {}

        for rule in rules:
            match = re.search(rule.pattern, text, re.IGNORECASE | re.DOTALL)

            if match:
                # Se regex tem grupo de captura, usa o grupo 1
                if match.groups():
                    value = match.group(1).strip()
                    # Remove espaços múltiplos
                    value = re.sub(r'\s+', ' ', value)
                else:
                    value = match.group(0).strip()

                extracted_data[rule.field_name] = value
                logger.debug(f"✓ Extraído '{rule.field_name}': {value[:50]}...")
            else:
                if rule.required:
                    logger.warning(f"✗ Campo obrigatório '{rule.field_name}' não encontrado")
                    extracted_data[rule.field_name] = f"[{rule.field_name.upper()}]"
                else:
                    logger.debug(f"Campo opcional '{rule.field_name}' não encontrado")

        logger.info(f"✓ Extraídos {len(extracted_data)} campos via regex")
        return extracted_data

    def extract_from_documents(
        self,
        organized_documents: Dict[str, List[Dict]],
        rules: List[ExtractionRule]
    ) -> Dict[str, str]:
        """
        Extrai dados de documentos organizados.

        Args:
            organized_documents: Documentos organizados por tipo
            rules: Regras de extração

        Returns:
            Dados extraídos
        """
        # Concatena todos os textos dos documentos
        all_text = ""
        for doc_type, docs in organized_documents.items():
            if isinstance(docs, list):
                for doc in docs:
                    all_text += doc.get('extracted_text', '') + "\n\n"
            else:
                all_text += docs.get('extracted_text', '') + "\n\n"

        return self.extract(all_text, rules, context={'documents': organized_documents})

    def extract_field(self, text: str, pattern: str, default: str = "") -> str:
        """
        Método auxiliar para extrair um campo específico.

        Args:
            text: Texto onde buscar
            pattern: Padrão regex
            default: Valor padrão se não encontrar

        Returns:
            Valor extraído ou padrão
        """
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match and match.groups():
            value = match.group(1).strip()
            return re.sub(r'\s+', ' ', value)
        return default

    def extract_all_matches(self, text: str, pattern: str, max_results: int = 5) -> List[str]:
        """
        Extrai todas as ocorrências de um padrão.

        Args:
            text: Texto onde buscar
            pattern: Padrão regex
            max_results: Número máximo de resultados

        Returns:
            Lista de valores encontrados
        """
        matches = re.findall(pattern, text, re.IGNORECASE)
        unique_matches = list(set([m.strip() for m in matches if len(m.strip()) > 5]))
        return unique_matches[:max_results]
