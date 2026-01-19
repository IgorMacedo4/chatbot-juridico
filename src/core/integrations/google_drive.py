import os
import io
from typing import List, Dict, Optional
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload
from src.utils import logger


class GoogleDriveAPI:
    SCOPES = [
        'https://www.googleapis.com/auth/drive',
        'https://www.googleapis.com/auth/documents',
        'https://www.googleapis.com/auth/spreadsheets.readonly'
    ]

    def __init__(self):
        self.creds: Optional[Credentials] = None
        self.service = None
        self.docs_service = None
        self.sheets_service = None
        logger.info("Inicializando GoogleDriveAPI")

    def authenticate(self, credentials_path: str = 'src/infrastructure/tokens/credentials.json'):
        logger.log_section("AUTENTICAÇÃO GOOGLE DRIVE API")
        token_path = 'src/infrastructure/tokens/token.json'

        try:
            if os.path.exists(token_path):
                logger.info(f"Carregando token existente de: {token_path}")
                self.creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)

            if not self.creds or not self.creds.valid:
                if self.creds and self.creds.expired and self.creds.refresh_token:
                    logger.info("Token expirado. Renovando...")
                    self.creds.refresh(Request())
                else:
                    logger.info(f"Iniciando fluxo de autenticação OAuth com: {credentials_path}")
                    flow = InstalledAppFlow.from_client_secrets_file(credentials_path, self.SCOPES)
                    self.creds = flow.run_local_server(port=8080)

                logger.info(f"Salvando token em: {token_path}")
                with open(token_path, 'w') as token:
                    token.write(self.creds.to_json())

            self.service = build('drive', 'v3', credentials=self.creds)
            self.docs_service = build('docs', 'v1', credentials=self.creds)
            self.sheets_service = build('sheets', 'v4', credentials=self.creds)
            logger.info("Autenticação realizada com sucesso")

        except Exception as e:
            logger.error(f"Erro ao autenticar: {str(e)}", exc_info=True)
            raise

    def get_file_by_id(self, file_id: str) -> Dict:
        logger.info(f"Buscando arquivo pelo ID: {file_id}")

        try:
            file = self.service.files().get(
                fileId=file_id,
                fields="id, name, mimeType, parents, createdTime, modifiedTime"
            ).execute()

            logger.info(f"Arquivo encontrado: {file['name']} ({file['mimeType']})")
            return file

        except Exception as e:
            logger.error(f"Erro ao buscar arquivo por ID: {str(e)}", exc_info=True)
            raise

    def search_files_by_name(self, search_term: str, folder_id: Optional[str] = None) -> List[Dict]:
        logger.info(f"Buscando arquivos com termo: '{search_term}' na pasta: {folder_id or 'Root'}")

        try:
            query_parts = [f"name contains '{search_term}'", "trashed=false"]

            if folder_id:
                query_parts.append(f"'{folder_id}' in parents")

            query = ' and '.join(query_parts)

            results = self.service.files().list(
                q=query,
                pageSize=100,
                fields="files(id, name, mimeType, parents)"
            ).execute()

            files = results.get('files', [])
            logger.info(f"Encontrados {len(files)} arquivo(s) com o termo '{search_term}'")

            for file in files:
                logger.debug(f"  - {file['name']} (ID: {file['id']})")

            return files

        except Exception as e:
            logger.error(f"Erro ao buscar arquivos por nome: {str(e)}", exc_info=True)
            raise

    def download_file(self, file_id: str, destination_path: str) -> str:
        logger.info(f"Baixando arquivo ID: {file_id} para {destination_path}")

        try:
            request = self.service.files().get_media(fileId=file_id)
            file_path = Path(destination_path)
            file_path.parent.mkdir(parents=True, exist_ok=True)

            with io.FileIO(destination_path, 'wb') as fh:
                downloader = MediaIoBaseDownload(fh, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    if status:
                        logger.debug(f"Download {int(status.progress() * 100)}% completo")

            logger.info(f"Arquivo baixado com sucesso: {destination_path}")
            return destination_path

        except Exception as e:
            logger.error(f"Erro ao baixar arquivo: {str(e)}", exc_info=True)
            raise

    def get_document_content(self, document_id: str) -> Dict:
        logger.info(f"Obtendo conteúdo do documento ID: {document_id}")

        try:
            document = self.docs_service.documents().get(documentId=document_id).execute()
            logger.info(f"Documento '{document.get('title')}' carregado com sucesso")
            return document

        except Exception as e:
            logger.error(f"Erro ao obter conteúdo do documento: {str(e)}", exc_info=True)
            raise

    def copy_file(self, file_id: str, new_name: str, destination_folder_id: str) -> Dict:
        logger.info(f"Copiando arquivo ID: {file_id} como '{new_name}' para pasta {destination_folder_id}")

        import time
        max_retries = 5
        base_delay = 2

        for attempt in range(1, max_retries + 1):
            try:
                body = {
                    'name': new_name,
                    'parents': [destination_folder_id]
                }

                copied_file = self.service.files().copy(fileId=file_id, body=body).execute()
                logger.info(f"Arquivo copiado com sucesso. Novo ID: {copied_file['id']}")
                return copied_file

            except Exception as e:
                error_str = str(e)

                if 'userRateLimitExceeded' in error_str or 'rateLimitExceeded' in error_str or 'quotaExceeded' in error_str:
                    if attempt < max_retries:
                        delay = base_delay * (2 ** (attempt - 1))
                        logger.warning(f"Rate limit atingido. Aguardando {delay}s (tentativa {attempt}/{max_retries})")
                        time.sleep(delay)
                        continue

                logger.error(f"Erro ao copiar arquivo: {error_str}", exc_info=True)
                raise

    def update_document(self, document_id: str, requests_list: List[Dict]) -> Dict:
        logger.info(f"Atualizando documento ID: {document_id}")
        logger.debug(f"Número de requisições: {len(requests_list)}")

        try:
            result = self.docs_service.documents().batchUpdate(
                documentId=document_id,
                body={'requests': requests_list}
            ).execute()

            logger.info("Documento atualizado com sucesso")
            return result

        except Exception as e:
            logger.error(f"Erro ao atualizar documento: {str(e)}", exc_info=True)
            raise

    def get_folder_info(self, folder_id: str) -> Dict:
        logger.info(f"Obtendo informações da pasta ID: {folder_id}")

        try:
            folder = self.service.files().get(fileId=folder_id, fields='id, name').execute()
            logger.info(f"Pasta encontrada: {folder['name']}")
            return folder

        except Exception as e:
            logger.error(f"Erro ao obter informações da pasta: {str(e)}", exc_info=True)
            raise

    def convert_to_google_docs(self, file_id: str) -> Dict:
        logger.info(f"Convertendo arquivo ID: {file_id} para Google Docs")

        try:
            file_metadata = self.get_file_by_id(file_id)
            original_name = file_metadata['name']
            mime_type = file_metadata['mimeType']

            logger.info(f"Arquivo original: {original_name} ({mime_type})")

            if mime_type == 'application/vnd.google-apps.document':
                logger.info("Arquivo já é um Google Docs")
                return file_metadata

            body = {
                'name': original_name.replace('.doc', '').replace('.docx', ''),
                'mimeType': 'application/vnd.google-apps.document'
            }

            converted_file = self.service.files().copy(
                fileId=file_id,
                body=body
            ).execute()

            logger.info(f"Arquivo convertido com sucesso. Novo ID: {converted_file['id']}")
            return converted_file

        except Exception as e:
            logger.error(f"Erro ao converter arquivo: {str(e)}", exc_info=True)
            raise

    def create_google_doc(self, title: str, content: str, folder_id: str) -> Dict:
        logger.info(f"Criando Google Docs: {title} na pasta {folder_id}")

        try:
            document_body = {
                'title': title
            }

            document = self.docs_service.documents().create(body=document_body).execute()
            document_id = document['documentId']
            logger.info(f"Documento criado com ID: {document_id}")

            requests = [
                {
                    'insertText': {
                        'location': {
                            'index': 1
                        },
                        'text': content
                    }
                }
            ]

            self.docs_service.documents().batchUpdate(
                documentId=document_id,
                body={'requests': requests}
            ).execute()

            logger.info("Conteúdo inserido no documento")

            self.service.files().update(
                fileId=document_id,
                addParents=folder_id,
                removeParents='root',
                fields='id, parents'
            ).execute()

            logger.info(f"Documento movido para pasta {folder_id}")

            return {
                'id': document_id,
                'name': title,
                'url': f'https://docs.google.com/document/d/{document_id}/edit'
            }

        except Exception as e:
            logger.error(f"Erro ao criar documento: {str(e)}", exc_info=True)
            raise

    def search_images_in_folder(self, folder_id: str, search_term: str = 'print') -> Dict[str, Dict]:
        """
        Busca imagens na pasta que contenham o termo especificado no nome.
        Retorna um dicionário onde a chave é o nome da imagem (para criar o placeholder)
        e o valor é o metadata da imagem.
        """
        logger.info(f"Buscando imagens com termo '{search_term}' na pasta: {folder_id}")

        try:
            # Query para buscar imagens (PNG, JPG, JPEG) que contenham o termo no nome
            query = (
                f"name contains '{search_term}' and "
                f"'{folder_id}' in parents and "
                f"trashed=false and "
                f"(mimeType='image/png' or mimeType='image/jpeg' or mimeType='image/jpg')"
            )

            results = self.service.files().list(
                q=query,
                pageSize=100,
                fields="files(id, name, mimeType, webContentLink)",
                orderBy='name'
            ).execute()

            images = results.get('files', [])
            logger.info(f"Encontradas {len(images)} imagem(ns) com o termo '{search_term}'")

            # Cria dicionário com múltiplas variações de cada imagem
            images_dict = {}
            for img in images:
                # Remove extensões
                name = img['name']
                name = name.replace('.png', '').replace('.jpg', '').replace('.jpeg', '').replace('.PNG', '').replace('.JPG', '').replace('.JPEG', '')

                # Remove "print_" ou "Print_" do início se existir
                import re
                clean_name = re.sub(r'^[Pp]rint[-_]?', '', name)

                # Cria variação com nome completo
                images_dict[clean_name.upper()] = {
                    'id': img['id'],
                    'original_name': img['name'],
                    'mime_type': img['mimeType']
                }

                # Cria variação com apenas a primeira palavra (nome curto)
                # Exemplo: "indeferimento_decreto_3048" → "indeferimento"
                short_name = clean_name.split('_')[0] if '_' in clean_name else clean_name
                if short_name.upper() != clean_name.upper():  # Evita duplicatas
                    images_dict[short_name.upper()] = {
                        'id': img['id'],
                        'original_name': img['name'],
                        'mime_type': img['mimeType']
                    }

                logger.debug(f"  - {img['name']} → placeholders: [PRINT_{clean_name.upper()}] e [PRINT_{short_name.upper()}]")

            return images_dict

        except Exception as e:
            logger.error(f"Erro ao buscar imagens: {str(e)}", exc_info=True)
            raise

    def get_image_url_for_docs(self, image_id: str) -> str:
        """Obtém URL da imagem que pode ser inserida no Google Docs"""
        logger.info(f"Obtendo URL da imagem ID: {image_id}")

        try:
            # Torna a imagem publicamente acessível (necessário para inserir no Google Docs)
            self.service.permissions().create(
                fileId=image_id,
                body={
                    'type': 'anyone',
                    'role': 'reader'
                }
            ).execute()

            # Obtém o webContentLink
            file_metadata = self.service.files().get(
                fileId=image_id,
                fields='webContentLink'
            ).execute()

            image_url = file_metadata.get('webContentLink')
            logger.info(f"URL da imagem obtida: {image_url}")
            return image_url

        except Exception as e:
            logger.error(f"Erro ao obter URL da imagem: {str(e)}", exc_info=True)
            raise

    def find_placeholder_position(self, document_id: str, placeholder: str) -> Optional[int]:
        """Encontra a posição (índice) de um placeholder no documento"""
        logger.info(f"Buscando posição do placeholder '{placeholder}' no documento")

        try:
            document = self.docs_service.documents().get(documentId=document_id).execute()
            content = document.get('body').get('content')

            for element in content:
                if 'paragraph' in element:
                    paragraph = element.get('paragraph')
                    for elem in paragraph.get('elements', []):
                        text_run = elem.get('textRun')
                        if text_run:
                            text = text_run.get('content', '')
                            if placeholder in text:
                                start_index = elem.get('startIndex')
                                logger.info(f"Placeholder '{placeholder}' encontrado no índice: {start_index}")
                                return start_index

            logger.warning(f"Placeholder '{placeholder}' não encontrado no documento")
            return None

        except Exception as e:
            logger.error(f"Erro ao buscar posição do placeholder: {str(e)}", exc_info=True)
            return None

    def insert_image_at_placeholder(self, document_id: str, placeholder: str, image_id: str) -> bool:
        """Insere uma imagem no local do placeholder"""
        logger.info(f"Inserindo imagem ID {image_id} no placeholder '{placeholder}'")

        import time
        max_retries = 5
        base_delay = 2

        for attempt in range(1, max_retries + 1):
            try:
                # Obtém URL da imagem
                image_url = self.get_image_url_for_docs(image_id)

                # Encontra posição do placeholder
                position = self.find_placeholder_position(document_id, placeholder)

                if position is None:
                    logger.warning(f"Não foi possível inserir imagem: placeholder '{placeholder}' não encontrado")
                    return False

                # Cria requisições para:
                # 1. Deletar o placeholder
                # 2. Inserir a imagem na mesma posição
                requests = [
                    {
                        'deleteContentRange': {
                            'range': {
                                'startIndex': position,
                                'endIndex': position + len(placeholder)
                            }
                        }
                    },
                    {
                        'insertInlineImage': {
                            'location': {
                                'index': position
                            },
                            'uri': image_url,
                            'objectSize': {
                                'height': {
                                    'magnitude': 300,
                                    'unit': 'PT'
                                },
                                'width': {
                                    'magnitude': 450,
                                    'unit': 'PT'
                                }
                            }
                        }
                    }
                ]

                self.docs_service.documents().batchUpdate(
                    documentId=document_id,
                    body={'requests': requests}
                ).execute()

                logger.info(f"Imagem inserida com sucesso no lugar do placeholder '{placeholder}'")
                return True

            except Exception as e:
                error_str = str(e)

                if 'userRateLimitExceeded' in error_str or 'rateLimitExceeded' in error_str or 'quotaExceeded' in error_str:
                    if attempt < max_retries:
                        delay = base_delay * (2 ** (attempt - 1))
                        logger.warning(f"Rate limit atingido. Aguardando {delay}s (tentativa {attempt}/{max_retries})")
                        time.sleep(delay)
                        continue

                logger.error(f"Erro ao inserir imagem: {error_str}", exc_info=True)
                return False

        return False

    def replace_placeholders_in_document(self, document_id: str, replacements: Dict[str, str]) -> None:
        logger.info(f"Substituindo placeholders no documento ID: {document_id}")
        logger.info(f"Total de placeholders: {len(replacements)}")

        import time
        max_retries = 5
        base_delay = 2

        requests = []
        for placeholder, value in replacements.items():
            # Garantir que o valor é uma string válida
            if value is None:
                value = ''
            elif not isinstance(value, str):
                value = str(value)
            
            requests.append({
                'replaceAllText': {
                    'containsText': {
                        'text': placeholder,
                        'matchCase': False
                    },
                    'replaceText': value
                }
            })

        if not requests:
            logger.warning("Nenhum placeholder para substituir")
            return

        for attempt in range(1, max_retries + 1):
            try:
                self.docs_service.documents().batchUpdate(
                    documentId=document_id,
                    body={'requests': requests}
                ).execute()

                logger.info(f"Placeholders substituídos com sucesso")
                return

            except Exception as e:
                error_str = str(e)

                if 'userRateLimitExceeded' in error_str or 'rateLimitExceeded' in error_str or 'quotaExceeded' in error_str:
                    if attempt < max_retries:
                        delay = base_delay * (2 ** (attempt - 1))
                        logger.warning(f"Rate limit atingido. Aguardando {delay}s (tentativa {attempt}/{max_retries})")
                        time.sleep(delay)
                        continue

                logger.error(f"Erro ao substituir placeholders: {error_str}", exc_info=True)
                raise

    def get_spreadsheet_data(self, spreadsheet_id: str, range_name: str = 'A:Z') -> List[List[str]]:
        """Lê dados de uma planilha do Google Sheets"""
        logger.info(f"Lendo dados do Google Sheets ID: {spreadsheet_id}")

        try:
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=range_name
            ).execute()

            values = result.get('values', [])
            logger.info(f"Lidas {len(values)} linhas do Sheets")
            return values

        except Exception as e:
            logger.error(f"Erro ao ler Sheets: {str(e)}", exc_info=True)
            raise

    def get_all_sheets_from_spreadsheet(self, spreadsheet_id: str) -> Dict[str, List[List[str]]]:
        """Lê todas as abas de uma planilha do Google Sheets"""
        logger.info(f"Lendo todas as abas do Google Sheets ID: {spreadsheet_id}")

        try:
            spreadsheet = self.sheets_service.spreadsheets().get(
                spreadsheetId=spreadsheet_id
            ).execute()

            sheets_data = {}
            for sheet in spreadsheet.get('sheets', []):
                sheet_name = sheet['properties']['title']
                logger.info(f"Lendo aba: {sheet_name}")

                result = self.sheets_service.spreadsheets().values().get(
                    spreadsheetId=spreadsheet_id,
                    range=f"'{sheet_name}'!A:Z"
                ).execute()

                sheets_data[sheet_name] = result.get('values', [])

            logger.info(f"Lidas {len(sheets_data)} aba(s) do Sheets")
            return sheets_data

        except Exception as e:
            logger.error(f"Erro ao ler abas do Sheets: {str(e)}", exc_info=True)
            raise
