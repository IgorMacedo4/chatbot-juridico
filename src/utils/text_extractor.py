import io
from typing import Optional
from pypdf import PdfReader
from src.utils import logger


class TextExtractor:
    @staticmethod
    def extract_from_pdf(file_content: bytes) -> str:
        logger.info("Extraindo texto de PDF")

        try:
            pdf_file = io.BytesIO(file_content)
            reader = PdfReader(pdf_file)

            text_parts = []
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                    logger.debug(f"Página {page_num}: {len(page_text)} caracteres extraídos")

            full_text = '\n'.join(text_parts)
            logger.info(f"Texto extraído com sucesso: {len(full_text)} caracteres total")
            return full_text

        except Exception as e:
            logger.error(f"Erro ao extrair texto do PDF: {str(e)}", exc_info=True)
            return ""

    @staticmethod
    def extract_from_google_doc(document: dict) -> str:
        logger.info("Extraindo texto de Google Doc")

        try:
            text_parts = []

            if 'body' in document and 'content' in document['body']:
                for element in document['body']['content']:
                    if 'paragraph' in element:
                        paragraph = element['paragraph']
                        if 'elements' in paragraph:
                            for elem in paragraph['elements']:
                                if 'textRun' in elem and 'content' in elem['textRun']:
                                    text_parts.append(elem['textRun']['content'])

            full_text = ''.join(text_parts)
            logger.info(f"Texto extraído com sucesso: {len(full_text)} caracteres")
            return full_text

        except Exception as e:
            logger.error(f"Erro ao extrair texto do Google Doc: {str(e)}", exc_info=True)
            return ""

    @staticmethod
    def extract_from_file(file_content: bytes, mime_type: str, document: Optional[dict] = None) -> str:
        logger.info(f"Extraindo texto - Tipo: {mime_type}")

        if mime_type == 'application/pdf':
            return TextExtractor.extract_from_pdf(file_content)
        elif mime_type == 'application/vnd.google-apps.document' and document:
            return TextExtractor.extract_from_google_doc(document)
        elif mime_type == 'application/msword' or mime_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
            logger.warning("Extração de .doc/.docx ainda não implementada")
            return ""
        else:
            logger.warning(f"Tipo de arquivo não suportado: {mime_type}")
            return ""
