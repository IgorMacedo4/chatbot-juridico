"""
Motor genérico de geração de narrativas usando IA.
Separa a lógica de comunicação com LLM (motor) dos prompts específicos (domínio).
"""
import json
import re
from typing import Dict, Any
from src.utils import logger
from .ai_service import AIService
from src.core.base import PromptTemplate


class NarrativeEngine:
    """
    Motor genérico para geração de narrativas usando IA.
    Recebe templates de prompts e dados, retorna texto gerado.
    """

    def __init__(self, model_name: str = "llama-3.3-70b-versatile", temperature: float = 0.3):
        """
        Inicializa motor de narrativas.

        Args:
            model_name: Nome do modelo LLM
            temperature: Temperatura para geração (0-1)
        """
        self.ai_service = AIService(model_name=model_name, temperature=temperature)
        try:
            self.ai_service.initialize()
            self.ai_disponivel = True
            logger.info(f"NarrativeEngine inicializado com {model_name} (temp={temperature})")
        except Exception as e:
            self.ai_disponivel = False
            logger.warning(f"IA não disponível: {e}. Motor funcionará em modo fallback.")

    def generate(
        self,
        data: Dict[str, Any],
        prompt_template: PromptTemplate,
        fallback_fields: Dict[str, str] = None
    ) -> str:
        """
        Gera narrativa usando IA.

        Args:
            data: Dados para preencher no prompt
            prompt_template: Template do prompt
            fallback_fields: Campos para fallback caso IA falhe

        Returns:
            Texto gerado pela IA
        """
        if not self.ai_disponivel:
            logger.warning("IA não disponível. Usando fallback.")
            return self._fallback(data, fallback_fields)

        try:
            # Monta prompt de usuário com os dados
            user_prompt = self._format_data_for_prompt(data, prompt_template.user)

            # Gera resposta
            response = self.ai_service.generate_document(
                input_text=user_prompt,
                system_message=prompt_template.system
            )

            # Parseia resposta conforme formato esperado
            if prompt_template.output_format == "json":
                return self._parse_json_response(response)
            else:
                return response

        except Exception as e:
            logger.error(f"Erro ao gerar narrativa: {e}. Usando fallback.")
            return self._fallback(data, fallback_fields)

    def generate_multiple(
        self,
        data: Dict[str, Any],
        prompt_templates: Dict[str, PromptTemplate],
        fallback_fields: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """
        Gera múltiplas narrativas de uma vez (mais eficiente).

        Args:
            data: Dados para preencher
            prompt_templates: Dicionário de templates {chave: template}
            fallback_fields: Campos para fallback

        Returns:
            Dicionário {chave: texto_gerado}
        """
        if not self.ai_disponivel:
            logger.warning("IA não disponível. Usando fallback para todos os campos.")
            return fallback_fields or {}

        # Se temos apenas um template, gera e retorna
        if len(prompt_templates) == 1:
            key = list(prompt_templates.keys())[0]
            template = prompt_templates[key]
            result = self.generate(data, template, fallback_fields)
            # Se o resultado é um dicionário (JSON), retorna direto
            # Se é string, encapsula com a chave
            if isinstance(result, dict):
                return result
            return {key: result}

        # Se temos múltiplos templates que podem ser combinados em um único prompt
        # (como no caso de petição: fatos, lesões, sequelas, limitações)
        # Usamos o primeiro template como base e pedimos JSON com todas as chaves
        combined_template = self._combine_templates(prompt_templates, data)

        try:
            user_prompt = self._format_data_for_prompt(data, combined_template['user'])
            response = self.ai_service.generate_document(
                input_text=user_prompt,
                system_message=combined_template['system']
            )

            # Parseia resposta JSON com múltiplos campos
            result = self._parse_json_response(response)

            logger.info(f"✓ Gerados {len(result)} campos pela IA")
            return result

        except Exception as e:
            logger.error(f"Erro ao gerar narrativas: {e}. Usando fallback.")
            return fallback_fields or {}

    def _format_data_for_prompt(self, data: Dict[str, Any], user_template: str) -> str:
        """
        Formata dados em texto legível para o prompt.

        Args:
            data: Dados brutos
            user_template: Template de prompt do usuário

        Returns:
            Prompt formatado
        """
        # Se template já é um texto formatado, usa direto
        if "{" in user_template and "}" in user_template:
            # Template tem placeholders, substitui
            return user_template.format(**data)

        # Se não, formata dados em markdown
        texto = "# DADOS DO CASO\n\n"
        for key, value in data.items():
            if value:
                # Formata chave (snake_case -> Title Case)
                key_formatted = key.replace('_', ' ').title()
                texto += f"**{key_formatted}:** {value}\n\n"

        return texto

    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """
        Parseia resposta JSON da IA (remove texto extra se houver).

        Args:
            response: Resposta bruta da IA

        Returns:
            Dicionário parseado

        Raises:
            Exception: Se não conseguir parsear
        """
        try:
            # Tenta parsear direto
            return json.loads(response)
        except json.JSONDecodeError:
            # Tenta extrair JSON do meio do texto
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except:
                    pass

            logger.error("Resposta da IA não está em formato JSON válido")
            raise Exception("Formato JSON inválido")

    def _combine_templates(self, templates: Dict[str, PromptTemplate], data: Dict) -> Dict[str, str]:
        """
        Combina múltiplos templates em um único prompt que gera JSON.

        Args:
            templates: Dicionário de templates
            data: Dados

        Returns:
            Template combinado {system: str, user: str}
        """
        # Usa o primeiro template como base
        first_template = list(templates.values())[0]

        # Monta estrutura JSON esperada
        json_structure = {key: "..." for key in templates.keys()}

        system_prompt = first_template.system
        user_prompt = self._format_data_for_prompt(data, first_template.user)

        # Adiciona instrução de formato JSON no final do system
        system_prompt += f"\n\n# FORMATO DA RESPOSTA\nRetorne JSON com as chaves: {list(templates.keys())}"

        return {'system': system_prompt, 'user': user_prompt}

    def _fallback(self, data: Dict[str, Any], fallback_fields: Dict[str, str] = None) -> Any:
        """
        Retorna valores de fallback.

        Args:
            data: Dados originais
            fallback_fields: Campos de fallback

        Returns:
            Dados de fallback
        """
        if fallback_fields:
            # Tenta preencher fallback com dados brutos
            result = {}
            for key, default_value in fallback_fields.items():
                # Se existe dado bruto correspondente, usa
                if key in data:
                    result[key] = data[key]
                else:
                    result[key] = default_value
            return result

        return {}
