import re
from typing import Optional
from src.utils import logger


class GoogleDriveURLParser:
    @staticmethod
    def extract_file_or_folder_id(url_or_id: str) -> str:
        logger.debug(f"Extraindo ID de: {url_or_id}")

        if not url_or_id:
            raise ValueError("URL ou ID não pode ser vazio")

        if '/' not in url_or_id and len(url_or_id) < 100:
            logger.debug(f"Já é um ID: {url_or_id}")
            return url_or_id

        patterns = [
            r'/folders/([a-zA-Z0-9_-]+)',
            r'/d/([a-zA-Z0-9_-]+)',
            r'id=([a-zA-Z0-9_-]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                extracted_id = match.group(1)
                logger.debug(f"ID extraído: {extracted_id}")
                return extracted_id

        raise ValueError(f"Não foi possível extrair ID da URL: {url_or_id}")
