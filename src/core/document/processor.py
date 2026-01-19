"""
Motor genérico de processamento de documentos.
Busca arquivos em pastas do Drive, extrai texto, identifica tipo e organiza.
"""
import io
from typing import Dict, List, Any, Optional
from src.utils import logger
from src.utils.text_extractor import TextExtractor
from src.models.document_type import DOCUMENT_TYPES


class DocumentProcessor:
    """
    Motor genérico de processamento de documentos.
    Busca, extrai texto, identifica tipo e organiza documentos.
    """

    def __init__(self, drive_api):
        """
        Inicializa o processador.
        
        Args:
            drive_api: Instância de GoogleDriveAPI
        """
        self.drive_api = drive_api

    def process_client_folder(self, folder_id: str) -> List[Dict[str, Any]]:
        """
        Processa todos os documentos de uma pasta do cliente.
        
        Args:
            folder_id: ID da pasta do cliente no Google Drive
            
        Returns:
            Lista de documentos processados com texto extraído e tipo identificado
        """
        logger.info(f"📂 Processando pasta do cliente: {folder_id}")
        
        processed_documents = []
        
        # Buscar todos os arquivos da pasta
        files = self._list_folder_files(folder_id)
        logger.info(f"📄 Encontrados {len(files)} arquivos na pasta")
        
        for file_info in files:
            try:
                processed_doc = self._process_single_file(file_info)
                if processed_doc:
                    processed_documents.append(processed_doc)
            except Exception as e:
                logger.warning(f"Erro ao processar {file_info.get('name')}: {e}")
                continue
        
        logger.info(f"✓ {len(processed_documents)} documentos processados com sucesso")
        return processed_documents

    def _list_folder_files(self, folder_id: str) -> List[Dict]:
        """Lista todos os arquivos de uma pasta."""
        try:
            # Garantir que o drive_api está autenticado
            if self.drive_api.service is None:
                self.drive_api.authenticate()
            
            query = f"'{folder_id}' in parents and trashed=false"
            results = self.drive_api.service.files().list(
                q=query,
                pageSize=100,
                fields="files(id, name, mimeType, parents)"
            ).execute()
            return results.get('files', [])
        except Exception as e:
            logger.error(f"Erro ao listar arquivos da pasta: {e}")
            return []

    def _process_single_file(self, file_info: Dict) -> Optional[Dict[str, Any]]:
        """
        Processa um único arquivo: baixa, extrai texto e identifica tipo.
        """
        file_id = file_info['id']
        file_name = file_info['name']
        mime_type = file_info['mimeType']
        
        logger.debug(f"Processando: {file_name} ({mime_type})")
        
        # Ignorar pastas
        if mime_type == 'application/vnd.google-apps.folder':
            return None
        
        # Ignorar imagens (serão processadas separadamente)
        if mime_type.startswith('image/'):
            return None
        
        # Extrair texto baseado no tipo
        extracted_text = ""
        
        if mime_type == 'application/vnd.google-apps.document':
            # Google Docs - usar API diretamente
            try:
                document = self.drive_api.get_document_content(file_id)
                extracted_text = TextExtractor.extract_from_google_doc(document)
            except Exception as e:
                logger.warning(f"Erro ao ler Google Doc {file_name}: {e}")
                
        elif mime_type == 'application/pdf':
            # PDF - baixar e extrair
            try:
                file_content = self._download_file_content(file_id)
                extracted_text = TextExtractor.extract_from_pdf(file_content)
            except Exception as e:
                logger.warning(f"Erro ao processar PDF {file_name}: {e}")
        else:
            logger.debug(f"Tipo não suportado para extração: {mime_type}")
            return None
        
        if not extracted_text:
            logger.debug(f"Sem texto extraído de: {file_name}")
            return None
        
        # Identificar tipo do documento
        doc_type = self._identify_document_type(extracted_text)
        
        return {
            'id': file_id,
            'name': file_name,
            'mime_type': mime_type,
            'extracted_text': extracted_text,
            'document_type': doc_type,
            'validation_score': self._calculate_score(extracted_text, doc_type)
        }

    def _download_file_content(self, file_id: str) -> bytes:
        """Baixa o conteúdo do arquivo em memória."""
        request = self.drive_api.service.files().get_media(fileId=file_id)
        file_buffer = io.BytesIO()
        
        from googleapiclient.http import MediaIoBaseDownload
        downloader = MediaIoBaseDownload(file_buffer, request)
        
        done = False
        while not done:
            _, done = downloader.next_chunk()
        
        return file_buffer.getvalue()

    def _identify_document_type(self, text: str) -> str:
        """
        Identifica o tipo do documento baseado no conteúdo.
        Usa o sistema de pontuação para resolver conflitos.
        """
        best_type = 'DESCONHECIDO'
        best_score = 0
        
        for type_name, doc_type in DOCUMENT_TYPES.items():
            score = doc_type.calculate_validation_score(text)
            if score > best_score:
                best_score = score
                best_type = type_name
        
        if best_score > 0:
            logger.debug(f"Tipo identificado: {best_type} (score: {best_score})")
        
        return best_type

    def _calculate_score(self, text: str, doc_type: str) -> int:
        """Calcula score de validação para o tipo identificado."""
        if doc_type in DOCUMENT_TYPES:
            return DOCUMENT_TYPES[doc_type].calculate_validation_score(text)
        return 0

    def organize_by_type(self, documents: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Organiza documentos por tipo.
        
        Args:
            documents: Lista de documentos processados
            
        Returns:
            Dicionário {tipo: [documentos]}
        """
        organized = {}
        
        for doc in documents:
            doc_type = doc.get('document_type', 'DESCONHECIDO')
            
            if doc_type not in organized:
                organized[doc_type] = []
            
            organized[doc_type].append(doc)
        
        # Log da organização
        logger.info("📋 Documentos organizados por tipo:")
        for doc_type, docs in organized.items():
            logger.info(f"   {doc_type}: {len(docs)} documento(s)")
        
        return organized
