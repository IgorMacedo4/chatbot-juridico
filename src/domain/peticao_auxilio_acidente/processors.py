"""
Processadores auxiliares para petição de auxílio-acidente.
"""
import re
from datetime import datetime
from typing import Dict, List
from src.utils import logger
from src.core.base import ExtractionRule
from src.core.document.extractor import DataExtractor
from .config import DEFAULT_VALUES


class PeticaoDataProcessor:
    """Processa e formata dados específicos de petição"""

    def __init__(self):
        self.extractor = DataExtractor()

    def extract_with_defaults(
        self,
        organized_documents: Dict,
        rules: List[ExtractionRule]
    ) -> Dict[str, str]:
        """
        Extrai dados aplicando regras e valores padrão inteligentes.

        Args:
            organized_documents: Documentos organizados
            rules: Regras de extração

        Returns:
            Dados extraídos com valores padrão
        """
        # Obtém documentos específicos
        entrevista = self._get_doc(organized_documents, 'Entrevista')
        dados_comp = self._get_doc(organized_documents, 'Dados Complementares', 'DADOS_COMPLEMENTARES')
        cat = self._get_doc(organized_documents, 'CAT')
        decisao = self._get_doc(organized_documents, 'Decisão', 'Indeferimento')

        # Extrai com motor genérico
        extracted = self.extractor.extract_from_documents(organized_documents, rules)

        # Aplica valores padrão inteligentes
        result = {}

        # Endereçamento (sempre fixo)
        result['ENDEREÇAMENTO'] = DEFAULT_VALUES['[ENDEREÇAMENTO]']

        # Nome completo
        result['NOME COMPLETO'] = self._extract_nome_completo(entrevista, dados_comp)
        result['NOME_COMPLETO'] = result['NOME COMPLETO']

        # Qualificação
        result['QUALIFICAÇÃO'] = self._extract_qualificacao(entrevista)

        # Função
        funcao_extraida = self._extract_funcao(cat, entrevista)
        result['FUNCAO'] = funcao_extraida
        logger.info(f"[DEBUG] Função extraída: '{funcao_extraida}'")

        # Descrição CBO
        result['DESCRIÇÃO CBO'] = self._extract_descricao_cbo(cat, entrevista)

        # Tempo de mora
        result['TEMPO DE MORA DO INSS'] = self._extract_tempo_mora(dados_comp, decisao)

        # Valor da causa
        valor_causa = self._extract_valor_causa(dados_comp)
        result['VALOR_DA_CAUSA'] = valor_causa
        result['ATUALIZAR VALOR DA CAUSA'] = valor_causa

        # Redução funcional
        reducao = self._extract_reducao_funcional(dados_comp)
        result['REDUCAO_FUNCIONAL_ABMLPM'] = reducao
        result['estimada de'] = reducao

        # Data de cessação
        data_cessacao = self._extract_data_cessacao(dados_comp, entrevista)
        result['DATA_CESSACAO_AUXILIO_DOENCA'] = data_cessacao
        result['xx/xx/xxxx'] = data_cessacao

        # Data de protocolo
        result['DATA_PROTOCOLO_ADMINISTRATIVO'] = self._extract_data_protocolo(dados_comp, decisao)

        return result

    def format_placeholders(self, data: Dict[str, str]) -> Dict[str, str]:
        """
        Formata dados para placeholders do template (adiciona colchetes).

        Args:
            data: Dados brutos {campo: valor}

        Returns:
            Dados formatados {[PLACEHOLDER]: valor}
        """
        formatted = {}

        # Mapear campos para placeholders
        field_to_placeholder = {
            'ENDEREÇAMENTO': '[ENDEREÇAMENTO]',
            'NOME COMPLETO': '[NOME COMPLETO]',
            'NOME_COMPLETO': '[NOME_COMPLETO]',
            'QUALIFICAÇÃO': '[QUALIFICAÇÃO]',
            'FUNCAO': '[FUNCAO]',
            'DESCRIÇÃO CBO': '[DESCRIÇÃO CBO]',
            'TEMPO DE MORA DO INSS': '[TEMPO DE MORA DO INSS]',
            'VALOR_DA_CAUSA': '[VALOR_DA_CAUSA]',
            'ATUALIZAR VALOR DA CAUSA': '[ATUALIZAR VALOR DA CAUSA]',
            'REDUCAO_FUNCIONAL_ABMLPM': '[REDUCAO_FUNCIONAL_ABMLPM]',
            'estimada de': 'estimada de [...]',
            'DATA_CESSACAO_AUXILIO_DOENCA': '[DATA_CESSACAO_AUXILIO_DOENCA]',
            'xx/xx/xxxx': '[xx/xx/xxxx]',
            'DATA_PROTOCOLO_ADMINISTRATIVO': '[DATA_PROTOCOLO_ADMINISTRATIVO]',
            'narrativa_fatos': '[FATOS]',
            'descricao_lesoes': '[LESÕES]',
            'descricao_sequelas': '[SEQUELAS]',
            'descricao_limitacoes': '[LIMITAÇÕES]',
        }

        for field, value in data.items():
            placeholder = field_to_placeholder.get(field, f'[{field.upper()}]')
            formatted[placeholder] = value

        # Debug: mostrar placeholder de FUNCAO
        if '[FUNCAO]' in formatted:
            logger.info(f"[DEBUG] Placeholder [FUNCAO] = '{formatted['[FUNCAO]']}'")
        else:
            logger.warning("[DEBUG] Placeholder [FUNCAO] NÃO está nos placeholders formatados!")
            logger.info(f"[DEBUG] Chaves disponíveis: {list(formatted.keys())}")

        return formatted

    def _get_doc(self, docs: Dict, *keys: str) -> Dict:
        """Obtém documento por chaves de busca (case-insensitive)"""
        for doc_key in docs:
            doc_key_lower = doc_key.lower()
            if any(key.lower() in doc_key_lower for key in keys):
                doc = docs[doc_key]
                return doc[0] if isinstance(doc, list) else doc
        return {}

    def _extract_nome_completo(self, entrevista: Dict, dados_comp: Dict) -> str:
        """Extrai nome completo"""
        text = dados_comp.get('extracted_text', '')
        match = re.search(r'Nome:\s+(.+?)\s+CPF', text, re.IGNORECASE)
        if match:
            nome = re.sub(r'\s+', ' ', match.group(1).strip())
            return nome.upper()

        text = entrevista.get('extracted_text', '')
        match = re.search(r'Nome:\s*(.+)', text, re.IGNORECASE)
        if match:
            return match.group(1).strip().upper()

        return DEFAULT_VALUES['[NOME COMPLETO]']

    def _extract_qualificacao(self, entrevista: Dict) -> str:
        """Extrai qualificação completa"""
        text = entrevista.get('extracted_text', '')

        cpf = re.search(r'CPF[:\s]*(\d{3}\.\d{3}\.\d{3}-\d{2})', text, re.IGNORECASE)
        estado_civil = re.search(r'Estado Civil[:\s]*(.+)', text, re.IGNORECASE)
        profissao = re.search(r'Profissão[:\s]*(.+)', text, re.IGNORECASE)

        partes = ["brasileiro"]
        if estado_civil:
            partes.append(estado_civil.group(1).strip().lower())
        if profissao:
            partes.append(profissao.group(1).strip().lower())
        if cpf:
            partes.append(f"portador do CPF nº {cpf.group(1)}")

        return ", ".join(partes)

    def _extract_funcao(self, cat: Dict, entrevista: Dict) -> str:
        """Extrai função"""
        text = cat.get('extracted_text', '') + " " + entrevista.get('extracted_text', '')
        # Busca por Função/Cargo/Profissão e captura até o fim da linha
        match = re.search(r'(Função|Cargo|Profissão)[:\s]*([^\n]+)', text, re.IGNORECASE)
        if match:
            funcao = match.group(2).strip()
            # Remove caracteres extras no final
            funcao = re.sub(r'\s{2,}.*', '', funcao)
            return funcao if funcao else DEFAULT_VALUES['[FUNCAO]']
        return DEFAULT_VALUES['[FUNCAO]']

    def _extract_descricao_cbo(self, cat: Dict, entrevista: Dict) -> str:
        """Extrai descrição CBO"""
        text = cat.get('extracted_text', '') + " " + entrevista.get('extracted_text', '')
        match = re.search(r'(atividades|atribuições|funções)[:\s]*(.{50,200})', text, re.IGNORECASE | re.DOTALL)
        return match.group(2).strip() if match else DEFAULT_VALUES['[DESCRIÇÃO CBO]']

    def _extract_tempo_mora(self, dados_comp: Dict, decisao: Dict) -> str:
        """Extrai tempo de mora do INSS"""
        text = dados_comp.get('extracted_text', '')

        # Tenta direto
        match = re.search(r'Tempo\s+de\s+Mora\s+do\s+INSS:\s*(\d+)\s*dias?', text, re.IGNORECASE)
        if match:
            dias = int(match.group(1))
            return self._format_dias_para_tempo(dias)

        # Tenta calcular
        data_req = re.search(r'Data\s+do\s+Requerimento\s+Administrativo:\s*(\d{2}/\d{2}/\d{4})', text, re.IGNORECASE)
        data_dec = re.search(r'Data\s+da\s+Decisão\s+Administrativa[^:]*:\s*(\d{2}/\d{2}/\d{4})', text, re.IGNORECASE)

        if data_req and data_dec:
            try:
                d1 = datetime.strptime(data_req.group(1), '%d/%m/%Y')
                d2 = datetime.strptime(data_dec.group(1), '%d/%m/%Y')
                dias = (d2 - d1).days
                return self._format_dias_para_tempo(dias)
            except:
                pass

        return DEFAULT_VALUES['[TEMPO DE MORA DO INSS]']

    def _format_dias_para_tempo(self, dias: int) -> str:
        """Formata dias em anos/meses"""
        if dias >= 365:
            anos = dias // 365
            meses = (dias % 365) // 30
            if meses > 0:
                return f"{anos} ano{'s' if anos > 1 else ''} e {meses} mes{'es' if meses > 1 else ''}"
            return f"{anos} ano{'s' if anos > 1 else ''}"
        elif dias >= 30:
            meses = dias // 30
            return f"{meses} mes{'es' if meses > 1 else ''}"
        else:
            return f"{dias} dias"

    def _extract_valor_causa(self, dados_comp: Dict) -> str:
        """Extrai valor da causa"""
        text = dados_comp.get('extracted_text', '')
        match = re.search(r'Valor\s+da\s+Causa:\s*R\$\s*([\d.,]+)', text, re.IGNORECASE)
        if match:
            return f"R$ {match.group(1).strip()}"
        return DEFAULT_VALUES['[VALOR_DA_CAUSA]']

    def _extract_reducao_funcional(self, dados_comp: Dict) -> str:
        """Extrai redução funcional"""
        text = dados_comp.get('extracted_text', '')
        match = re.search(r'Estimativa\s+de\s+Redu[çc][ãa]o\s+Funcional[^:]*:\s*(.+?)(?:\s{3,}|\n|$)', text, re.IGNORECASE)
        if match:
            valor = re.sub(r'\s+', ' ', match.group(1).strip())
            if valor.endswith('por'):
                extended_match = re.search(r'Estimativa\s+de\s+Redu[çc][ãa]o\s+Funcional[^:]*:\s*(.+?(?:cento|cem)\))', text, re.IGNORECASE | re.DOTALL)
                if extended_match:
                    valor = re.sub(r'\s+', ' ', extended_match.group(1).strip())
            return valor
        return DEFAULT_VALUES['estimada de [...]']

    def _extract_data_cessacao(self, dados_comp: Dict, entrevista: Dict) -> str:
        """Extrai data de cessação"""
        text = dados_comp.get('extracted_text', '')
        match = re.search(r'Data\s+de\s+Cessa[çc][ãa]o\s+do\s+Aux[íi]lio-Doen[çc]a:\s*(\d{2}/\d{2}/\d{4})', text, re.IGNORECASE)
        if match:
            return match.group(1)

        text = entrevista.get('extracted_text', '')
        match = re.search(r'Per[íi]odo\s+de\s+Afastamento.*?a\s+(\d{2}/\d{2}/\d{4})', text, re.IGNORECASE)
        if match:
            return match.group(1)

        return DEFAULT_VALUES['[xx/xx/xxxx]']

    def _extract_data_protocolo(self, dados_comp: Dict, decisao: Dict) -> str:
        """Extrai data de protocolo"""
        text = dados_comp.get('extracted_text', '')
        match = re.search(r'Data\s+do\s+Requerimento\s+Administrativo:\s*(\d{2}/\d{2}/\d{4})', text, re.IGNORECASE)
        if match:
            return match.group(1)

        text = decisao.get('extracted_text', '')
        match = re.search(r'Protocolo.*?(\d{2}/\d{2}/\d{4})', text, re.IGNORECASE)
        if match:
            return match.group(1)

        return DEFAULT_VALUES['[DATA_PROTOCOLO_ADMINISTRATIVO]']
