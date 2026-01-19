from dataclasses import dataclass
from typing import List, Dict
import re


@dataclass
class ValidationRule:
    patterns: List[str]
    min_matches: int = 1
    description: str = ""


@dataclass
class DocumentType:
    name: str
    search_terms: List[str]
    validation_rules: List[ValidationRule]
    priority: int = 0

    def calculate_validation_score(self, text: str) -> int:
        score = 0
        for rule in self.validation_rules:
            matches = 0
            for pattern in rule.patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    matches += 1
            if matches >= rule.min_matches:
                score += matches
        return score


DOCUMENT_TYPES = {
    'CNIS': DocumentType(
        name='CNIS / Extrato Previdenciário',
        search_terms=['CNIS', 'Extrato Previdenciário', 'Cadastro Nacional de Informações Sociais'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'Dataprev',
                    r'Documento assinado digitalmente',
                    r'Cadastro Nacional de Informações Sociais',
                    r'Extrato Previdenciário',
                    r'CNPJ RAIZ',
                    r'Fonte da informação'
                ],
                min_matches=2,
                description='Deve conter pelo menos 2 termos'
            ),
            ValidationRule(
                patterns=[
                    r'Cadastro Nacional de Informações Sociais|Extrato Previdenciário',
                    r'Documento assinado digitalmente pela Dataprev',
                    r'CNPJ RAIZ:\s*\d{2}\.\d{3}\.\d{3}'
                ],
                min_matches=1
            )
        ],
        priority=1
    ),

    'CTPS': DocumentType(
        name='Carteira de Trabalho Digital',
        search_terms=['Carteira de Trabalho', 'CTPS', 'Carteira de Trabalho Digital'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'Carteira de Trabalho Digital',
                    r'Data de emissão:\s*\d{2}/\d{2}/\d{4}'
                ],
                min_matches=2
            )
        ],
        priority=2
    ),

    'EXTRATO_VINCULOS': DocumentType(
        name='Extrato de Outros Vínculos',
        search_terms=['Outros Vínculos', 'Extrato de Outros Vínculos', 'Ministério do Trabalho'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'Extrato de Outros Vínculos',
                    r'Ministério do Trabalho e Emprego'
                ],
                min_matches=2
            )
        ],
        priority=3
    ),

    'ENTREVISTA': DocumentType(
        name='Entrevista com o Cliente',
        search_terms=['Entrevista', 'Cliente', 'Anamnese', 'Relato'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'ENTREVISTA COM O CLIENTE',
                    r'Nome Completo:',
                    r'Data do Acidente:',
                    r'Período de Afastamento no INSS:',
                    r'Foi acidente de trabalho:'
                ],
                min_matches=3,
                description='Deve conter pelo menos 3 termos'
            ),
            ValidationRule(
                patterns=[
                    r'Data do Acidente:\s*\d{2}/\d{2}/\d{4}',
                    r'Período de Afastamento no INSS:\s*\d{2}/\d{2}/\d{4}\s*a\s*\d{2}/\d{2}/\d{4}'
                ],
                min_matches=1
            )
        ],
        priority=4
    ),

    'CONTRATO_HONORARIOS': DocumentType(
        name='Contrato de Honorários Advocatícios',
        search_terms=['Contrato', 'Honorários', 'Honorarios'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'CONTRATO DE HONOR[ÁA]RIOS ADVOCAT[ÍI]CIOS',
                    r'CONTRATADA',
                    r'CONTRATANTE',
                    r'%|30%'
                ],
                min_matches=4
            ),
            ValidationRule(
                patterns=[
                    r'CONTRATANTE\s*[-–—]',
                    r'30%\s*\('
                ],
                min_matches=1
            )
        ],
        priority=5
    ),

    'PROCURACAO': DocumentType(
        name='Procuração',
        search_terms=['Procuração', 'Procuracao'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'PROCURA[ÇC][ÃA]O',
                    r'OUTORGANTE:',
                    r'OUTORGADOS:',
                    r'Ad\s*Judicia|Et\s*Extra'
                ],
                min_matches=4
            )
        ],
        priority=6
    ),

    'DECLARACAO_HIPOSSUFICIENCIA': DocumentType(
        name='Declaração de Hipossuficiência',
        search_terms=['Declaração', 'Hipossuf', 'Gratuidade'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'declaro,?\s*para todos os fins de direito',
                    r'gratuidade da justi[çc]a',
                    r'artigos?\s*98(\s*e\s*99)?|art\.\s*98'
                ],
                min_matches=3
            )
        ],
        priority=7
    ),

    'DECLARACAO_AUTENTICIDADE': DocumentType(
        name='Declaração de Autenticidade',
        search_terms=['Autenticidade', 'Declaração de Autenticidade'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'DECLARA[ÇC][ÃA]O DE AUTENTICIDADE',
                    r'sob as penas da lei',
                    r'c[oó]pias?\s+aut[eê]nticas|fi[eé]is'
                ],
                min_matches=3
            )
        ],
        priority=8
    ),

    'CAT': DocumentType(
        name='CAT - Comunicação de Acidente de Trabalho',
        search_terms=['CAT'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'COMUNICA[ÇC][ÃA]O DE ACIDENTE DE TRABALHO'
                ],
                min_matches=1
            )
        ],
        priority=9
    ),

    'LAUDO_MEDICO': DocumentType(
        name='Laudo Médico',
        search_terms=['Laudo Medico', 'Laudo Médico'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'LAUDO M[ÉE]DICO',
                    r'Diagn[óo]stico:'
                ],
                min_matches=2
            )
        ],
        priority=10
    ),

    'CARTA_CESSACAO': DocumentType(
        name='Carta de Cessação',
        search_terms=['Cessação', 'Cessacao'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'CARTA DE CESSA[ÇC][ÃA]O',
                    r'Benef[íi]cio:\s*Aux[íi]lio-?doen[çc]a'
                ],
                min_matches=2
            )
        ],
        priority=11
    ),

    'DECISAO_INSS': DocumentType(
        name='Decisão INSS Indeferimento',
        search_terms=['Decisao', 'Decisão'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'DECIS[ÃA]O ADMINISTRATIVA',
                    r'\bINDEFERID[OA]\b',
                    r'N[úu]mero do Protocolo:\s*\d+'
                ],
                min_matches=3
            )
        ],
        priority=12
    ),

    'MEMORIA_CALCULO': DocumentType(
        name='Memória de Cálculo',
        search_terms=['Memória', 'Memoria', 'Cálculo', 'Calculo'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'MEM[ÓO]RIA DE C[ÁA]LCULO',
                    r'Renda Mensal Inicial\s*\(RMI\)',
                    r'Valor da causa'
                ],
                min_matches=3
            )
        ],
        priority=13
    ),

    'DADOS_COMPLEMENTARES': DocumentType(
        name='Dados Complementares',
        search_terms=['Dados Complementares', 'DADOS COMPLEMENTARES'],
        validation_rules=[
            ValidationRule(
                patterns=[
                    r'DADOS\s+COMPLEMENTARES',
                    r'Tempo\s+de\s+Mora\s+do\s+INSS',
                    r'Valor\s+da\s+Causa',
                    r'Data\s+do\s+Requerimento\s+Administrativo'
                ],
                min_matches=2,
                description='Deve conter pelo menos 2 termos'
            )
        ],
        priority=14
    )
}
