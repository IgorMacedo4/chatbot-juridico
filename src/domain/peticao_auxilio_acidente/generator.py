"""
Gerador de Petição de Auxílio-Acidente.
Implementa a interface DocumentGenerator e orquestra o fluxo completo.
"""
from typing import Dict, List, Any
from src.utils import logger
from src.core.base import DocumentGenerator, ExtractionRule, PromptTemplate, DocumentRegistry
from src.core.document.extractor import DataExtractor
from src.core.ai.narrative_engine import NarrativeEngine
from src.core.integrations.google_drive import GoogleDriveAPI

from .config import (
    TEMPLATE_ID,
    REQUIRED_DOCUMENT_TYPES,
    EXTRACTION_RULES,
    NARRATIVE_PROMPT_FATOS,
    DEFAULT_VALUES
)
from .extractor import PeticaoDataExtractor
from .processors import PeticaoDataProcessor


class PeticaoAuxilioAcidenteGenerator(DocumentGenerator):
    """
    Gerador de Petição Inicial de Auxílio-Acidente.
    Usa motores genéricos (core) com configurações específicas (domain).
    """

    def __init__(self):
        """Inicializa gerador com dependências"""
        self.data_extractor = DataExtractor()
        self.narrative_engine = NarrativeEngine(temperature=0.3)
        self.peticao_extractor = PeticaoDataExtractor()
        self.processor = PeticaoDataProcessor()
        self.drive_api = GoogleDriveAPI()

        logger.info("PeticaoAuxilioAcidenteGenerator inicializado")

    def get_extraction_rules(self) -> List[ExtractionRule]:
        """Retorna regras de extração regex"""
        return EXTRACTION_RULES

    def get_narrative_prompts(self) -> Dict[str, PromptTemplate]:
        """Retorna prompts de IA para narrativas"""
        return {
            'narrativa_completa': NARRATIVE_PROMPT_FATOS
        }

    def get_template_id(self) -> str:
        """Retorna ID do template no Google Drive"""
        return TEMPLATE_ID

    def get_required_document_types(self) -> List[str]:
        """Retorna tipos de documentos necessários"""
        return REQUIRED_DOCUMENT_TYPES

    def generate(self, client_folder_id: str) -> Dict[str, Any]:
        """
        Gera petição completa.

        Args:
            client_folder_id: ID da pasta do cliente no Drive

        Returns:
            Resultado da geração {status, document_url, placeholders}
        """
        logger.info("="*80)
        logger.info("INICIANDO GERAÇÃO DE PETIÇÃO DE AUXÍLIO-ACIDENTE")
        logger.info("="*80)

        try:
            # 1. Processar documentos do cliente (usando motor genérico do core/)
            from src.core.document.processor import DocumentProcessor
            doc_processor = DocumentProcessor(self.drive_api)

            logger.info("📂 Etapa 1/7: Processando documentos do cliente...")
            processed_docs = doc_processor.process_client_folder(client_folder_id)

            # 2. Organizar documentos por tipo
            logger.info("📋 Etapa 2/7: Organizando documentos por tipo...")
            organized_docs = doc_processor.organize_by_type(processed_docs)

            # 3. Extrair dados simples (regex)
            logger.info("🔍 Etapa 3/7: Extraindo dados via regex...")
            regex_data = self.processor.extract_with_defaults(organized_docs, EXTRACTION_RULES)

            # 4. Coletar dados brutos para IA
            logger.info("📝 Etapa 4/7: Coletando dados brutos para IA...")
            dados_brutos = self.peticao_extractor.extract_dados_brutos(organized_docs)

            # 5. Gerar narrativas com IA
            logger.info("🤖 Etapa 5/7: Gerando narrativas jurídicas com IA...")
            narrativas = self.narrative_engine.generate_multiple(
                data=dados_brutos,
                prompt_templates={'narrativa_completa': NARRATIVE_PROMPT_FATOS},
                fallback_fields={
                    'narrativa_fatos': dados_brutos.get('descricao_acidente', '[FATOS]'),
                    'descricao_lesoes': dados_brutos.get('lesoes_brutas', '[LESÕES]'),
                    'descricao_sequelas': dados_brutos.get('sequelas_brutas', '[SEQUELAS]'),
                    'descricao_limitacoes': dados_brutos.get('limitacoes_brutas', '[LIMITAÇÕES]')
                }
            )

            # 6. Mesclar dados regex + narrativas IA
            all_placeholders = {**regex_data, **narrativas}

            # Formatar placeholders para o template (adicionar colchetes)
            formatted_placeholders = self.processor.format_placeholders(all_placeholders)

            logger.info(f"✓ Total de placeholders: {len(formatted_placeholders)}")

            # 7. Preencher template no Google Drive
            logger.info("📄 Etapa 6/7: Copiando template e preenchendo placeholders...")

            # Buscar nome do template original
            template_info = self.drive_api.get_file_by_id(self.get_template_id())
            template_name = template_info.get('name', 'Petição')
            new_doc_name = f"{template_name} - Automação"

            # Copiar template para a pasta do cliente
            copied_doc = self.drive_api.copy_file(
                self.get_template_id(),
                new_doc_name,
                client_folder_id  # Salva na mesma pasta do cliente
            )

            # Buscar URL do documento criado
            doc_info = self.drive_api.get_file_by_id(copied_doc['id'])
            document_url = f"https://docs.google.com/document/d/{copied_doc['id']}/edit"

            # Substituir placeholders
            self.drive_api.replace_placeholders_in_document(
                copied_doc['id'],
                formatted_placeholders
            )

            # 8. Inserir imagens
            logger.info("🖼️  Etapa 7/7: Inserindo imagens...")
            images = self.drive_api.search_images_in_folder(client_folder_id, 'print')

            # images é um dicionário {nome: {id, original_name, mime_type}}
            for image_name, image_data in images.items():
                placeholder = f"[PRINT_{image_name}]"
                try:
                    self.drive_api.insert_image_at_placeholder(
                        copied_doc['id'],
                        placeholder,
                        image_data['id']
                    )
                    logger.info(f"✓ Imagem inserida: {placeholder}")
                except Exception as e:
                    logger.warning(f"Não foi possível inserir imagem {placeholder}: {e}")

            logger.info("="*80)
            logger.info("✅ PETIÇÃO GERADA COM SUCESSO!")
            logger.info(f"📎 URL: {document_url}")
            logger.info("="*80)

            return {
                'status': 'success',
                'document_id': copied_doc['id'],
                'document_name': new_doc_name,
                'document_url': document_url,
                'placeholders_count': len(formatted_placeholders),
                'images_count': len(images)
            }

        except Exception as e:
            logger.error(f"❌ Erro ao gerar petição: {str(e)}")
            return {
                'status': 'error',
                'error': str(e)
            }


# Registro automático do gerador
DocumentRegistry.register('peticao_auxilio_acidente', PeticaoAuxilioAcidenteGenerator())
