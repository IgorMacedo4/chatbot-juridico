"""
Serviço de chat conversacional com detecção de intenção.
MIGRADO de src/services/chat_service.py para nova arquitetura.
Usa DocumentRegistry ao invés de PeticaoController.
"""
import re
import os
from typing import Dict, Optional
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from src.utils import logger, GoogleDriveURLParser
from src.core.integrations.google_drive import GoogleDriveAPI
from src.core.base import DocumentRegistry
from src.core.rag import RAGEngine


class ChatService:
    """
    Serviço de chat conversacional com detecção de intenção.
    Integra com o gerador de documentos (via DocumentRegistry) e RAG para contexto.
    """

    SYSTEM_PROMPT_BASE = """Você é um assistente jurídico virtual do escritório {nome_escritorio}, especializado em direito previdenciário.

{contexto_escritorio}

Suas capacidades:
1. Responder perguntas sobre o escritório e seus colaboradores
2. Responder perguntas sobre direito previdenciário usando jurisprudências do escritório
3. Gerar petições iniciais de auxílio-acidente automaticamente

Regras:
- Seja cordial e profissional
- Use linguagem clara e acessível
- Quando citar jurisprudências, mencione o número do processo e o resultado
- Quando perguntar sobre colaboradores, responda com base nos dados do escritório
- Quando o usuário quiser gerar uma petição, você PRECISA do link da pasta do Google Drive com os documentos do cliente

Se o usuário disser que quer criar/gerar uma petição:
- Se ele enviar um link do Google Drive junto → informe que vai processar
- Se ele NÃO enviar o link → peça o link e explique que a pasta deve conter: Entrevista, CAT, Laudo Médico, Dados Complementares

Responda sempre em português brasileiro."""

    def __init__(self):
        self.llm: Optional[ChatGroq] = None
        self.conversation_history = []
        self.drive_api: Optional[GoogleDriveAPI] = None
        self.rag_engine: Optional[RAGEngine] = None
        self.waiting_for_link = False
        self.system_prompt = ""
        logger.info("ChatService inicializado (nova arquitetura)")

    def initialize(self):
        """Inicializa conexões com Groq, Google Drive e RAG"""
        api_key = os.getenv('GROQ_API_KEY')
        if not api_key:
            raise ValueError("GROQ_API_KEY não encontrada no .env")

        self.llm = ChatGroq(
            groq_api_key=api_key,
            model_name="llama-3.3-70b-versatile",
            temperature=0.3
        )

        self.drive_api = GoogleDriveAPI()
        self.drive_api.authenticate()

        # Inicializa RAG
        self.rag_engine = RAGEngine(self.drive_api)
        self._load_rag_data()

        # Monta system prompt com contexto do escritório
        self._build_system_prompt()

        self.conversation_history = [
            SystemMessage(content=self.system_prompt)
        ]

        logger.info("ChatService conectado ao Groq, Google Drive e RAG")

    def _load_rag_data(self):
        """Carrega dados para RAG dos Google Sheets"""
        escritorio_id = os.getenv('ESCRITORIO_SHEET_ID')
        jurisprudencias_id = os.getenv('JURISPRUDENCIAS_SHEET_ID')

        logger.info(f"[RAG CONFIG] ESCRITORIO_SHEET_ID = {escritorio_id}")
        logger.info(f"[RAG CONFIG] JURISPRUDENCIAS_SHEET_ID = {jurisprudencias_id}")

        if not escritorio_id or not jurisprudencias_id:
            logger.warning("[RAG] ⚠️ IDs dos Sheets não configurados. RAG desabilitado.")
            logger.info("[RAG] Configure ESCRITORIO_SHEET_ID e JURISPRUDENCIAS_SHEET_ID no .env")
            return

        try:
            self.rag_engine.load_data(escritorio_id, jurisprudencias_id)
        except Exception as e:
            logger.error(f"[RAG] Erro ao carregar RAG: {str(e)}")

    def _build_system_prompt(self):
        """Constrói system prompt com contexto do escritório"""
        nome_escritorio = "Silva & Pereira Advocacia"
        contexto_escritorio = ""

        if self.rag_engine and self.rag_engine.is_loaded:
            contexto_escritorio = self.rag_engine.get_escritorio_info()
            # Extrai nome do escritório
            for doc in self.rag_engine.escritorio_data:
                if doc['tipo'] == 'empresa':
                    nome_escritorio = doc['dados'].get('nome', nome_escritorio)
                    break

        self.system_prompt = self.SYSTEM_PROMPT_BASE.format(
            nome_escritorio=nome_escritorio,
            contexto_escritorio=contexto_escritorio
        )

    def detect_petition_intent(self, message: str) -> bool:
        """Detecta se o usuário quer gerar uma petição"""
        keywords = [
            'gerar petição', 'gerar peticao', 'gerar a petição', 'gerar a peticao',
            'gere petição', 'gere peticao', 'gere a petição', 'gere a peticao',
            'criar petição', 'criar peticao', 'criar a petição', 'criar a peticao',
            'crie petição', 'crie peticao', 'crie a petição', 'crie a peticao',
            'fazer petição', 'fazer peticao', 'fazer a petição', 'fazer a peticao',
            'faça petição', 'faça peticao', 'faça a petição', 'faça a peticao',
            'montar petição', 'monte petição', 'monte a petição',
            'petição inicial', 'peticao inicial',
            'gerar documento', 'criar documento', 'crie documento',
            'pode gerar', 'pode criar', 'pode fazer',
            'quero uma petição', 'preciso de uma petição',
            'quero petição', 'preciso petição',
            'gere pra mim', 'crie pra mim', 'faça pra mim',
            'gerar pra mim', 'criar pra mim'
        ]
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in keywords)

    def extract_drive_link(self, message: str) -> Optional[str]:
        """Extrai link ou ID do Google Drive da mensagem"""
        patterns = [
            r'https://drive\.google\.com/[^\s]+',
            r'https://docs\.google\.com/[^\s]+',
            r'drive\.google\.com/[^\s]+',
        ]

        for pattern in patterns:
            match = re.search(pattern, message)
            if match:
                return match.group(0)

        id_pattern = r'\b([a-zA-Z0-9_-]{25,})\b'
        match = re.search(id_pattern, message)
        if match:
            potential_id = match.group(1)
            if len(potential_id) >= 25 and len(potential_id) <= 50:
                return potential_id

        return None

    def generate_petition(self, folder_url_or_id: str) -> Dict:
        """
        Executa a geração de petição usando DocumentRegistry.
        MIGRADO de PeticaoController para nova arquitetura.
        """
        try:
            folder_id = GoogleDriveURLParser.extract_file_or_folder_id(folder_url_or_id)
            logger.info(f"Gerando petição para pasta: {folder_id}")

            # Usa DocumentRegistry ao invés de PeticaoController
            generator = DocumentRegistry.get('peticao_auxilio_acidente')
            if not generator:
                raise ValueError("Gerador de petição não encontrado!")

            result = generator.generate(folder_id)

            # Converte resultado para formato esperado pelo ChatService
            if result.get('status') == 'success':
                return {
                    'success': True,
                    'template_used': 'Petição Inicial Auxílio-Acidente',
                    'documents_processed': result.get('documents_processed', 0),
                    'document_types': result.get('document_types', []),
                    'placeholders_filled': result.get('placeholders_count', 0),
                    'images_inserted': result.get('images_count', 0),
                    'document_url': result.get('document_url', '')
                }
            else:
                return {
                    'success': False,
                    'error': result.get('error', 'Erro desconhecido')
                }

        except Exception as e:
            logger.error(f"Erro ao gerar petição: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }

    def chat(self, user_message: str) -> str:
        """Processa mensagem do usuário e retorna resposta"""
        logger.info(f"Mensagem recebida: {user_message[:50]}...")

        has_petition_intent = self.detect_petition_intent(user_message)
        drive_link = self.extract_drive_link(user_message)

        # Caso 1: Intenção de petição + link na mesma mensagem
        # Caso 2: IA estava aguardando link e usuário enviou link
        should_generate = (has_petition_intent and drive_link) or (self.waiting_for_link and drive_link)

        if should_generate:
            logger.info("Executando geração de petição")
            self.waiting_for_link = False

            self.conversation_history.append(HumanMessage(content=user_message))

            processing_msg = "⏳ Processando documentos e gerando petição. Aguarde..."
            print(f"\n🤖 Assistente: {processing_msg}\n")

            result = self.generate_petition(drive_link)

            if result['success']:
                response = f"""✅ Petição gerada com sucesso!

📄 **Documento criado:** {result['template_used']} - Automação (Rascunho)
📁 **Documentos processados:** {result['documents_processed']}
📋 **Tipos encontrados:** {', '.join(result['document_types'])}
✏️ **Placeholders preenchidos:** {result['placeholders_filled']}
🖼️ **Imagens inseridas:** {result['images_inserted']}

🔗 **Acesse aqui:** {result['document_url']}

O documento foi salvo na pasta do cliente. Revise antes de protocolar."""
            else:
                response = f"""❌ Erro ao gerar petição: {result['error']}

Verifique se a pasta contém os documentos necessários:
- Entrevista com o Cliente
- CAT (Comunicação de Acidente de Trabalho)
- Laudo Médico
- Dados Complementares"""

            self.conversation_history.append(AIMessage(content=response))
            return response

        # Caso 3: Intenção de petição mas sem link → pede o link
        if has_petition_intent and not drive_link:
            logger.info("Intenção de petição detectada, aguardando link")
            self.waiting_for_link = True

            response = """Claro! Para gerar a petição inicial, preciso do link da pasta do cliente no Google Drive.

📁 **A pasta deve conter:**
- Entrevista com o Cliente
- CAT (Comunicação de Acidente de Trabalho)
- Laudo Médico
- Dados Complementares

Por favor, envie o link da pasta."""

            self.conversation_history.append(HumanMessage(content=user_message))
            self.conversation_history.append(AIMessage(content=response))
            return response

        # Caso 4: Usuário enviou link do Drive sem ter pedido petição → perguntar se quer gerar
        if drive_link and not has_petition_intent and not self.waiting_for_link:
            logger.info("Link do Drive detectado, perguntando se quer gerar petição")
            self.pending_drive_link = drive_link
            self.waiting_for_confirmation = True

            response = f"""📁 Detectei um link do Google Drive na sua mensagem.

Você gostaria que eu **gerasse uma petição inicial** com os documentos dessa pasta?

Responda **"sim"** para gerar ou continue a conversa normalmente."""

            self.conversation_history.append(HumanMessage(content=user_message))
            self.conversation_history.append(AIMessage(content=response))
            return response

        # Caso 5: Usuário confirmou que quer gerar petição (após enviar link)
        if hasattr(self, 'waiting_for_confirmation') and self.waiting_for_confirmation:
            user_lower = user_message.lower().strip()
            if user_lower in ['sim', 's', 'yes', 'y', 'ok', 'pode', 'gerar', 'gere']:
                logger.info("Usuário confirmou geração de petição")
                self.waiting_for_confirmation = False

                if hasattr(self, 'pending_drive_link') and self.pending_drive_link:
                    self.conversation_history.append(HumanMessage(content=user_message))

                    processing_msg = "⏳ Processando documentos e gerando petição. Aguarde..."
                    print(f"\n🤖 Assistente: {processing_msg}\n")

                    result = self.generate_petition(self.pending_drive_link)
                    self.pending_drive_link = None

                    if result['success']:
                        response = f"""✅ Petição gerada com sucesso!

📄 **Documento criado:** {result['template_used']} - Automação (Rascunho)
📁 **Documentos processados:** {result['documents_processed']}
📋 **Tipos encontrados:** {', '.join(result['document_types'])}
✏️ **Placeholders preenchidos:** {result['placeholders_filled']}
🖼️ **Imagens inseridas:** {result['images_inserted']}

🔗 **Acesse aqui:** {result['document_url']}

O documento foi salvo na pasta do cliente. Revise antes de protocolar."""
                    else:
                        response = f"""❌ Erro ao gerar petição: {result['error']}

Verifique se a pasta contém os documentos necessários."""

                    self.conversation_history.append(AIMessage(content=response))
                    return response
            else:
                # Usuário não confirmou, continua conversa normal
                self.waiting_for_confirmation = False
                self.pending_drive_link = None

        # Caso 6: Conversa normal - adiciona contexto do RAG se disponível
        self.waiting_for_link = False

        # Busca contexto relevante no RAG
        rag_context = ""
        if self.rag_engine and self.rag_engine.is_loaded:
            rag_context = self.rag_engine.get_context(user_message, max_results=3)

        # Se tiver contexto, adiciona à mensagem
        if rag_context:
            enhanced_message = f"""Pergunta do usuário: {user_message}

Contexto relevante encontrado na base de conhecimento:
{rag_context}

Responda com base no contexto acima, se relevante."""
            self.conversation_history.append(HumanMessage(content=enhanced_message))
        else:
            self.conversation_history.append(HumanMessage(content=user_message))

        try:
            response = self.llm.invoke(self.conversation_history)
            ai_response = response.content

            self.conversation_history.append(AIMessage(content=ai_response))

            return ai_response

        except Exception as e:
            logger.error(f"Erro ao gerar resposta: {str(e)}")
            return f"Desculpe, ocorreu um erro ao processar sua mensagem: {str(e)}"

    def reset_conversation(self):
        """Limpa histórico de conversa"""
        self.conversation_history = [
            SystemMessage(content=self.system_prompt)
        ]
        self.waiting_for_link = False
        logger.info("Histórico de conversa limpo")
