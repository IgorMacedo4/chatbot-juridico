"""
Extrator de dados brutos específico para Petição de Auxílio-Acidente.
Usa o motor genérico mas com lógica específica de petição.
"""
import re
from typing import Dict, List, Any
from src.utils import logger


class PeticaoDataExtractor:
    """
    Extrai dados brutos dos documentos para enviar à IA.
    Lógica específica de petição de auxílio-acidente.
    """

    def extract_dados_brutos(self, organized_documents: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """
        Coleta dados brutos de todos os documentos para enviar à IA.

        Args:
            organized_documents: Documentos organizados por tipo

        Returns:
            Dicionário com dados brutos
        """
        logger.info("Coletando dados brutos para IA (específico de petição)")

        # Obtém documentos específicos
        entrevista = self._get_document(organized_documents, 'Entrevista')
        cat = self._get_document(organized_documents, 'CAT')
        laudo = self._get_document(organized_documents, 'Laudo')
        decisao = self._get_document(organized_documents, 'Decisão', 'Indeferimento')
        dados_comp = self._get_document(organized_documents, 'Dados Complementares', 'DADOS_COMPLEMENTARES')

        # Extrai dados
        dados = {}

        # Data do acidente
        cat_text = cat.get('extracted_text', '')
        entrevista_text = entrevista.get('extracted_text', '')

        dados['data_acidente'] = self._extract_data_acidente(cat_text, entrevista_text)
        dados['descricao_acidente'] = self._extract_descricao_acidente(entrevista_text)
        dados['funcao'] = self._extract_funcao(cat_text, entrevista_text)
        dados['cbo'] = self._extract_cbo(cat_text, entrevista_text)
        dados['descricao_cbo'] = self._extract_descricao_cbo(cat_text, entrevista_text)
        dados['empresa_cnpj'] = self._extract_empresa_cnpj(cat_text, entrevista_text)
        dados['empresa_razao_social'] = self._extract_empresa_razao(cat_text, entrevista_text)

        # Lesões, sequelas, limitações
        laudo_text = laudo.get('extracted_text', '')
        dados['lesoes_brutas'] = self._extract_lesoes(cat_text, laudo_text)
        dados['sequelas_brutas'] = self._extract_sequelas(laudo_text)
        dados['limitacoes_brutas'] = self._extract_limitacoes(laudo_text)

        # Benefícios
        dados_comp_text = dados_comp.get('extracted_text', '')
        dados['beneficios'] = self._extract_beneficios(cat_text, entrevista_text, dados_comp_text)

        logger.debug(f"Dados brutos coletados: {len(dados)} campos")
        return dados

    def _get_document(self, docs: Dict, *search_keys: str) -> Dict:
        """Obtém documento por chave(s) de busca"""
        for key in docs:
            if any(search in key for search in search_keys):
                doc = docs[key]
                return doc[0] if isinstance(doc, list) else doc
        return {}

    def _extract_data_acidente(self, cat_text: str, entrevista_text: str) -> str:
        """Extrai data do acidente"""
        match = re.search(
            r'Data\s+do\s+Acidente[:\s]*(\d{2}/\d{2}/\d{4})',
            cat_text + entrevista_text,
            re.IGNORECASE
        )
        return match.group(1) if match else ''

    def _extract_descricao_acidente(self, entrevista_text: str) -> str:
        """Extrai descrição do acidente da entrevista"""
        match = re.search(
            r'(?:Descrição|Relato|Como\s+aconteceu)[^\n]*[:]\s*(.{100,2000})',
            entrevista_text,
            re.IGNORECASE | re.DOTALL
        )
        return match.group(1).strip() if match else entrevista_text[:1000]

    def _extract_funcao(self, cat_text: str, entrevista_text: str) -> str:
        """Extrai função/cargo"""
        match = re.search(
            r'(Função|Cargo|Profissão)[:\s]*(.+)',
            cat_text + entrevista_text,
            re.IGNORECASE
        )
        return match.group(2).strip() if match else ''

    def _extract_cbo(self, cat_text: str, entrevista_text: str) -> str:
        """Extrai CBO"""
        match = re.search(
            r'CBO[:\s]*(\d{4}-\d{2})',
            cat_text + entrevista_text,
            re.IGNORECASE
        )
        return match.group(1) if match else ''

    def _extract_descricao_cbo(self, cat_text: str, entrevista_text: str) -> str:
        """Extrai descrição das atividades"""
        match = re.search(
            r'(atividades|atribuições|funções)[:\s]*(.{50,200})',
            cat_text + entrevista_text,
            re.IGNORECASE | re.DOTALL
        )
        return match.group(2).strip() if match else ''

    def _extract_empresa_cnpj(self, cat_text: str, entrevista_text: str) -> str:
        """Extrai CNPJ da empresa"""
        match = re.search(
            r'CNPJ[:\s]*(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})',
            cat_text + entrevista_text,
            re.IGNORECASE
        )
        return match.group(1) if match else ''

    def _extract_empresa_razao(self, cat_text: str, entrevista_text: str) -> str:
        """Extrai razão social da empresa"""
        match = re.search(
            r'(?:Razão\s+Social|Empresa)[:\s]*(.+?)(?:\n|CNPJ)',
            cat_text + entrevista_text,
            re.IGNORECASE
        )
        return match.group(1).strip() if match else ''

    def _extract_lesoes(self, cat_text: str, laudo_text: str) -> str:
        """Extrai lesões brutas"""
        lesoes_raw = re.findall(
            r'(amputação|fratura|lesão|traumatismo|contusão|ferimento)[^.]{20,150}',
            cat_text + laudo_text,
            re.IGNORECASE
        )
        unique_lesoes = list(set([l.strip() for l in lesoes_raw[:5]]))
        return '; '.join(unique_lesoes) if unique_lesoes else ''

    def _extract_sequelas(self, laudo_text: str) -> str:
        """Extrai sequelas brutas"""
        sequelas_raw = re.findall(
            r'(?:sequelas?|limitações?|reduções?|perdas?)\s+(?:de|da|do|permanentes?|funcional|funcionais?|com)[^.]{5,150}',
            laudo_text,
            re.IGNORECASE
        )
        unique_sequelas = list(set([s.strip() for s in sequelas_raw[:3]]))
        return '; '.join(unique_sequelas) if unique_sequelas else ''

    def _extract_limitacoes(self, laudo_text: str) -> str:
        """Extrai limitações brutas"""
        limitacoes = []

        if 'dor' in laudo_text.lower():
            limitacoes.append("dor ao realizar movimentos")
        if 'dificuldade' in laudo_text.lower():
            limitacoes.append("dificuldade para executar tarefas habituais")
        if 'redução' in laudo_text.lower() or 'reducao' in laudo_text.lower():
            limitacoes.append("redução da amplitude de movimento")

        return '; '.join(limitacoes) if limitacoes else ''

    def _extract_beneficios(self, cat_text: str, entrevista_text: str, dados_comp_text: str) -> List[str]:
        """Extrai lista de benefícios recebidos"""
        beneficios = []

        # Procura padrões de benefícios
        beneficios_match = re.findall(
            r'(?:NB|Benefício)[:\s]*(\d+)[^\d]*(?:91|31)[^\d]*(\d{2}/\d{2}/\d{4})[^\d]*(?:até|a|cessação)[^\d]*(\d{2}/\d{2}/\d{4})',
            cat_text + entrevista_text + dados_comp_text,
            re.IGNORECASE
        )

        for match in beneficios_match:
            nb = match[0]
            tipo_codigo = '91' if '91' in str(match) else '31'
            tipo_nome = 'Auxílio-doença por Acidente de Trabalho' if tipo_codigo == '91' else 'Auxílio-doença Previdenciário'
            dib = match[1]
            dcb = match[2]
            beneficios.append(f"NB {nb} - {tipo_nome} (DIB: {dib}, DCB: {dcb})")

        return beneficios
