"""
Motor genérico de RAG (Retrieval Augmented Generation).
Migrado de src/services/rag_service.py para nova arquitetura.
"""
import os
from typing import List, Dict, Optional
from src.utils import logger
from src.core.integrations.google_drive import GoogleDriveAPI


class RAGEngine:
    """
    Motor genérico de RAG para busca de contexto relevante.
    Carrega dados de Google Sheets e permite busca por relevância.
    """

    def __init__(self, drive_api: GoogleDriveAPI):
        self.drive_api = drive_api
        self.escritorio_data: List[Dict] = []
        self.jurisprudencias_data: List[Dict] = []
        self.is_loaded = False
        logger.info("RAGEngine inicializado")

    def load_data(self, escritorio_sheet_id: str, jurisprudencias_sheet_id: str):
        """Carrega dados dos Google Sheets"""
        logger.log_section("CARREGANDO DADOS PARA RAG")

        try:
            # Carrega dados do escritório
            logger.info("Carregando dados do escritório...")
            escritorio_raw = self.drive_api.get_spreadsheet_data(escritorio_sheet_id)
            logger.info(f"[RAG DEBUG] Linhas brutas do Sheets: {len(escritorio_raw)}")

            self.escritorio_data = self._parse_escritorio_data(escritorio_raw)
            logger.info(f"[RAG] ✓ Carregados {len(self.escritorio_data)} registros do escritório")

            # Log dos colaboradores carregados
            colaboradores = [d for d in self.escritorio_data if d['tipo'] == 'colaborador']
            logger.info(f"[RAG] Colaboradores carregados: {len(colaboradores)}")
            for colab in colaboradores[:5]:  # Mostra primeiros 5
                logger.info(f"[RAG]   - {colab['dados']['nome']} | {colab['dados']['setor']} | {colab['dados']['cargo']}")
            if len(colaboradores) > 5:
                logger.info(f"[RAG]   ... e mais {len(colaboradores) - 5} colaboradores")

            # Carrega jurisprudências
            logger.info("Carregando jurisprudências...")
            jurisprudencias_raw = self.drive_api.get_spreadsheet_data(jurisprudencias_sheet_id)
            self.jurisprudencias_data = self._parse_jurisprudencias_data(jurisprudencias_raw)
            logger.info(f"[RAG] ✓ Carregadas {len(self.jurisprudencias_data)} jurisprudências")

            self.is_loaded = True
            logger.info("[RAG] ✓ RAG carregado com sucesso!")

        except Exception as e:
            logger.error(f"Erro ao carregar dados para RAG: {str(e)}", exc_info=True)
            raise

    def _parse_escritorio_data(self, raw_data: List[List[str]]) -> List[Dict]:
        """Parseia dados do escritório do CSV/Sheets"""
        parsed = []

        if not raw_data:
            return parsed

        # Identifica onde começam os colaboradores (linha com "colaborador" no início)
        empresa_info = {}
        colaboradores = []

        for row in raw_data:
            if not row:
                continue

            tipo = row[0].lower() if row else ""

            if tipo == "tipo":  # Header, pular
                continue
            elif tipo == "empresa":
                # Formato: tipo, campo, valor
                if len(row) >= 3:
                    campo = row[1]
                    valor = row[2]
                    empresa_info[campo] = valor
            elif tipo == "colaborador":
                # Pode ser header dos colaboradores ou dados
                if row[1].lower() == "nome":  # É header
                    continue
                # Formato: colaborador, nome, idade, email, setor, nivel, cargo, oab, data_admissao, telefone
                if len(row) >= 7:
                    colaborador = {
                        "nome": row[1] if len(row) > 1 else "",
                        "idade": row[2] if len(row) > 2 else "",
                        "email": row[3] if len(row) > 3 else "",
                        "setor": row[4] if len(row) > 4 else "",
                        "nivel": row[5] if len(row) > 5 else "",
                        "cargo": row[6] if len(row) > 6 else "",
                        "oab": row[7] if len(row) > 7 else "",
                        "data_admissao": row[8] if len(row) > 8 else "",
                        "telefone": row[9] if len(row) > 9 else ""
                    }
                    colaboradores.append(colaborador)

        # Cria documentos para RAG
        if empresa_info:
            doc_empresa = f"""Informações do Escritório:
Nome: {empresa_info.get('nome', '')}
Razão Social: {empresa_info.get('razao_social', '')}
CNPJ: {empresa_info.get('cnpj', '')}
Endereço: {empresa_info.get('endereco', '')}
Telefone: {empresa_info.get('telefone', '')}
WhatsApp: {empresa_info.get('whatsapp', '')}
Email: {empresa_info.get('email', '')}
Site: {empresa_info.get('site', '')}
Horário de Funcionamento: {empresa_info.get('horario_funcionamento', '')}
Especialidade Principal: {empresa_info.get('especialidade_principal', '')}
Ano de Fundação: {empresa_info.get('ano_fundacao', '')}
Descrição: {empresa_info.get('descricao', '')}"""
            parsed.append({"tipo": "empresa", "texto": doc_empresa, "dados": empresa_info})

        for colab in colaboradores:
            doc_colab = f"""Colaborador do Escritório:
Nome: {colab['nome']}
Cargo: {colab['cargo']}
Setor: {colab['setor']}
Nível: {colab['nivel']}
Email: {colab['email']}
Telefone: {colab['telefone']}
OAB: {colab['oab']}"""
            parsed.append({"tipo": "colaborador", "texto": doc_colab, "dados": colab})

        return parsed

    def _parse_jurisprudencias_data(self, raw_data: List[List[str]]) -> List[Dict]:
        """Parseia jurisprudências do CSV/Sheets"""
        parsed = []

        if not raw_data or len(raw_data) < 2:
            return parsed

        # Primeira linha é header
        headers = [h.lower().strip() for h in raw_data[0]]

        for row in raw_data[1:]:
            if not row or len(row) < len(headers):
                continue

            jurisprudencia = {}
            for i, header in enumerate(headers):
                jurisprudencia[header] = row[i] if i < len(row) else ""

            # Cria documento para RAG
            doc_juris = f"""Jurisprudência - {jurisprudencia.get('tipo_acao', '')}
Processo: {jurisprudencia.get('numero_processo', '')}
Tribunal: {jurisprudencia.get('tribunal', '')} - {jurisprudencia.get('vara', '')}
Área: {jurisprudencia.get('area', '')}
Resultado: {jurisprudencia.get('resultado', '')}
Data: {jurisprudencia.get('data_decisao', '')}
Advogado: {jurisprudencia.get('advogado_responsavel', '')}

Ementa: {jurisprudencia.get('ementa', '')}

Fundamentação: {jurisprudencia.get('fundamentacao', '')}"""

            parsed.append({"tipo": "jurisprudencia", "texto": doc_juris, "dados": jurisprudencia})

        return parsed

    def get_context(self, query: str, max_results: int = 5) -> str:
        """
        Busca contexto relevante para a query.
        Por enquanto usa busca simples por palavras-chave.
        Futuramente pode ser substituído por busca semântica com embeddings.
        """
        if not self.is_loaded:
            logger.warning("[RAG] ⚠️ RAG não carregado. Retornando contexto vazio.")
            return ""

        logger.info(f"[RAG BUSCA] Query: '{query}'")

        query_lower = query.lower()
        results = []

        # Busca em dados do escritório
        for doc in self.escritorio_data:
            score = self._calculate_relevance(query_lower, doc['texto'].lower())
            if score > 0:
                results.append((score, doc['texto'], doc.get('tipo', 'desconhecido')))

        # Busca em jurisprudências
        for doc in self.jurisprudencias_data:
            score = self._calculate_relevance(query_lower, doc['texto'].lower())
            if score > 0:
                results.append((score, doc['texto'], 'jurisprudencia'))

        # Ordena por relevância e pega os melhores
        results.sort(key=lambda x: x[0], reverse=True)
        top_results = results[:max_results]

        if not top_results:
            logger.info("[RAG BUSCA] ❌ Nenhum documento relevante encontrado")
            return ""

        # Log detalhado dos resultados
        logger.info(f"[RAG BUSCA] ✓ Encontrados {len(top_results)} documentos relevantes:")
        for i, (score, texto, tipo) in enumerate(top_results):
            preview = texto[:80].replace('\n', ' ')
            logger.info(f"[RAG]   {i+1}. [{tipo}] score={score} | {preview}...")

        context = "\n\n---\n\n".join([r[1] for r in top_results])
        return context

    def _calculate_relevance(self, query: str, text: str) -> int:
        """Calcula relevância simples por contagem de palavras-chave"""
        # Palavras da query
        query_words = set(query.split())

        # Remove palavras muito comuns
        stopwords = {'o', 'a', 'de', 'da', 'do', 'e', 'que', 'em', 'para', 'com', 'é', 'um', 'uma', 'os', 'as', 'no', 'na', 'qual', 'quem', 'que'}
        query_words = query_words - stopwords

        score = 0
        for word in query_words:
            if len(word) > 2 and word in text:
                score += 1

        return score

    def get_escritorio_info(self) -> str:
        """Retorna informações básicas do escritório"""
        for doc in self.escritorio_data:
            if doc['tipo'] == 'empresa':
                return doc['texto']
        return "Informações do escritório não disponíveis."

    def get_colaboradores(self) -> List[Dict]:
        """Retorna lista de colaboradores"""
        return [doc['dados'] for doc in self.escritorio_data if doc['tipo'] == 'colaborador']

    def get_jurisprudencias_por_tipo(self, tipo_acao: str) -> List[Dict]:
        """Retorna jurisprudências filtradas por tipo de ação"""
        tipo_lower = tipo_acao.lower()
        return [
            doc['dados'] for doc in self.jurisprudencias_data
            if tipo_lower in doc['dados'].get('tipo_acao', '').lower()
        ]
