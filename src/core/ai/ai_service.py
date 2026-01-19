"""
Serviço de comunicação com LLMs via Groq API.
Motor genérico para chamadas de IA (reutilizável).
"""
import os
from typing import Optional
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from src.utils import logger


class AIService:
    """
    Serviço genérico para comunicação com LLMs via Groq API.
    Encapsula a lógica de autenticação e chamadas.
    """

    def __init__(self, model_name: str = "llama-3.3-70b-versatile", temperature: float = 0.3):
        """
        Inicializa serviço de IA.

        Args:
            model_name: Nome do modelo LLM
            temperature: Temperatura para geração (0-1)
        """
        self.model_name = model_name
        self.temperature = temperature
        self.llm: Optional[ChatGroq] = None
        logger.info(f"AIService criado (model={model_name}, temp={temperature})")

    def initialize(self):
        """
        Inicializa conexão com Groq API.

        Raises:
            ValueError: Se GROQ_API_KEY não estiver configurada
        """
        api_key = os.getenv('GROQ_API_KEY')
        if not api_key:
            raise ValueError("GROQ_API_KEY não encontrada no .env")

        self.llm = ChatGroq(
            groq_api_key=api_key,
            model_name=self.model_name,
            temperature=self.temperature
        )
        logger.info(f"AIService conectado ao Groq API (model={self.model_name})")

    def generate_document(
        self,
        input_text: str,
        system_message: str = "Você é um assistente jurídico especializado."
    ) -> str:
        """
        Gera texto usando o modelo LLM.

        Args:
            input_text: Texto de entrada (prompt do usuário)
            system_message: Mensagem de sistema (contexto/instrução)

        Returns:
            Texto gerado pelo modelo

        Raises:
            Exception: Se LLM não estiver inicializado ou houver erro na geração
        """
        if not self.llm:
            raise Exception("AIService não inicializado. Chame initialize() primeiro.")

        try:
            messages = [
                SystemMessage(content=system_message),
                HumanMessage(content=input_text)
            ]

            response = self.llm.invoke(messages)
            return response.content

        except Exception as e:
            logger.error(f"Erro ao gerar texto com IA: {e}")
            raise
