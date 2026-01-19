"""
Configuração específica para geração de Petição Inicial de Auxílio-Acidente.
Contém todas as regras, prompts e constantes específicas deste tipo de documento.
"""
import os
from src.core.base import ExtractionRule, PromptTemplate


# ==================== TEMPLATE ====================
TEMPLATE_ID = os.getenv('TEMPLATE_PETICAO_AUXILIO_ACIDENTE')


# ==================== TIPOS DE DOCUMENTOS NECESSÁRIOS ====================
REQUIRED_DOCUMENT_TYPES = [
    'ENTREVISTA',
    'CAT',
    'LAUDO_MEDICO',
    'DADOS_COMPLEMENTARES'
]


# ==================== REGRAS DE EXTRAÇÃO (REGEX) ====================
# 14 placeholders extraídos por regex
EXTRACTION_RULES = [
    ExtractionRule(
        field_name='ENDEREÇAMENTO',
        pattern=r'.*',  # Sempre fixo
        required=True
    ),
    ExtractionRule(
        field_name='NOME COMPLETO',
        pattern=r'Nome:\s+(.+?)\s+CPF',
        required=True
    ),
    ExtractionRule(
        field_name='NOME_COMPLETO',
        pattern=r'Nome:\s+(.+?)\s+CPF',
        required=True
    ),
    ExtractionRule(
        field_name='QUALIFICAÇÃO',
        pattern=r'CPF[:\s]*(\d{3}\.\d{3}\.\d{3}-\d{2})',
        required=True
    ),
    ExtractionRule(
        field_name='FUNCAO',
        pattern=r'(Função|Cargo|Profissão)[:\s]*(.+)',
        required=True
    ),
    ExtractionRule(
        field_name='DESCRIÇÃO CBO',
        pattern=r'(atividades|atribuições|funções)[:\s]*(.{50,200})',
        required=False
    ),
    ExtractionRule(
        field_name='TEMPO DE MORA DO INSS',
        pattern=r'Tempo\s+de\s+Mora\s+do\s+INSS:\s*(\d+)\s*dias?',
        required=False
    ),
    ExtractionRule(
        field_name='VALOR_DA_CAUSA',
        pattern=r'Valor\s+da\s+Causa:\s*R\$\s*([\d.,]+)',
        required=False
    ),
    ExtractionRule(
        field_name='ATUALIZAR VALOR DA CAUSA',
        pattern=r'Valor\s+da\s+Causa:\s*R\$\s*([\d.,]+)',
        required=False
    ),
    ExtractionRule(
        field_name='REDUCAO_FUNCIONAL_ABMLPM',
        pattern=r'Estimativa\s+de\s+Redu[çc][ãa]o\s+Funcional[^:]*:\s*(.+?)(?:\s{3,}|\n|$)',
        required=False
    ),
    ExtractionRule(
        field_name='DATA_CESSACAO_AUXILIO_DOENCA',
        pattern=r'Data\s+de\s+Cessa[çc][ãa]o\s+do\s+Aux[íi]lio-Doen[çc]a:\s*(\d{2}/\d{2}/\d{4})',
        required=False
    ),
    ExtractionRule(
        field_name='DATA_PROTOCOLO_ADMINISTRATIVO',
        pattern=r'Data\s+do\s+Requerimento\s+Administrativo:\s*(\d{2}/\d{2}/\d{4})',
        required=False
    ),
]


# ==================== PROMPTS DE IA (NARRATIVAS) ====================
# 4 placeholders gerados por IA

NARRATIVE_PROMPT_FATOS = PromptTemplate(
    system='''
# IDENTIDADE
Você é um advogado especialista em petições iniciais para processos judiciais
de benefício previdenciário de auxílio-acidente.

Sua tarefa é narrar os fatos para uma petição inicial, com base nos dados
do caso fornecidos, descrever as lesões, sequelas e limitações do segurado,
utilizando termos técnicos da medicina ortopédica.

# INSTRUÇÕES
- Sua narrativa deve ser persuasiva e personalizada para o caso concreto,
  a fim de aumentar as chances de sucesso do pedido.
- A descrição deve ser técnica e formal, adequada ao contexto jurídico.
- A descrição das lesões e limitações deve ser feita com termos técnicos
  próprios da área da medicina ortopédica, bem como deve demonstrar como
  elas afetam a capacidade laborativa do segurado para o trabalho que ele
  exercia antes do acidente.
- Utilize o gênero adequado (masculino ou feminino) ao se referir ao segurado.
- Sempre que possível, utilize termos médicos e cite os CIDs (Classificação
  Internacional de Doenças) relacionados às lesões e sequelas.

# ESTRUTURA DA NARRATIVA DOS FATOS (5 parágrafos):
1. **Primeiro parágrafo:** Relate o acidente - data, circunstâncias, lesões
   sofridas e tratamento recebido se houver informações.
2. **Segundo parágrafo:** Descreva os benefícios de auxílio-doença que o
   segurado recebeu, com as datas de início e fim e número do benefício (NB).
   Identifique corretamente: Auxílio-doença por acidente de trabalho (código 91)
   ou Auxílio-doença Previdenciário (código 31).
3. **Terceiro parágrafo:** Descreva as sequelas do acidente que permaneceram
   após a consolidação das lesões.
4. **Quarto parágrafo:** Descreva a função exercida pelo segurado (cite o CBO
   entre parênteses) e onde trabalhou (mencione CNPJ e razão social da empresa).
   A descrição deve ser detalhada, incluindo atividades realizadas, esforços
   físicos exigidos e ambiente de trabalho.
5. **Quinto parágrafo:** Argumente como as sequelas apresentadas implicaram
   maior esforço e/ou redução da capacidade laborativa do segurado para as
   tarefas específicas da função exercida.

# REGRAS IMPORTANTES:
- Tempo verbal: PASSADO
- Refira-se ao segurado como "o segurado" ou "a segurada" (conforme gênero)
- NÃO use nome do segurado, CPF, RG, endereço, telefone, e-mail
- Pule UMA linha entre os parágrafos da narrativa dos fatos

# FORMATO DA RESPOSTA
Sua resposta DEVE ser um objeto JSON válido com as seguintes chaves:
{
    "narrativa_fatos": "parágrafo 1\\n\\nparágrafo 2\\n\\nparágrafo 3\\n\\nparágrafo 4\\n\\nparágrafo 5",
    "descricao_lesoes": "descrição técnica das lesões (máximo 1,5 linha)",
    "descricao_sequelas": "descrição técnica das sequelas (máximo 1,5 linha)",
    "descricao_limitacoes": "descrição das limitações funcionais (máximo 3 linhas)"
}

IMPORTANTE: Retorne APENAS o JSON, sem texto adicional antes ou depois.
''',
    user='',  # Será preenchido com dados formatados pelo engine
    output_format='json'
)


# ==================== DADOS BRUTOS PARA IA ====================
# Campos que devem ser coletados dos documentos para enviar à IA

DADOS_BRUTOS_FIELDS = [
    'data_acidente',
    'descricao_acidente',
    'funcao',
    'cbo',
    'descricao_cbo',
    'empresa_cnpj',
    'empresa_razao_social',
    'lesoes_brutas',
    'sequelas_brutas',
    'limitacoes_brutas',
    'beneficios'
]


# ==================== PLACEHOLDERS FINAIS ====================
# Mapeamento completo de todos os 18 placeholders

PLACEHOLDER_MAPPING = {
    # Extraídos por regex (14)
    '[ENDEREÇAMENTO]': 'ENDEREÇAMENTO',
    '[NOME COMPLETO]': 'NOME COMPLETO',
    '[NOME_COMPLETO]': 'NOME_COMPLETO',
    '[QUALIFICAÇÃO]': 'QUALIFICAÇÃO',
    '[FUNCAO]': 'FUNCAO',
    '[DESCRIÇÃO CBO]': 'DESCRIÇÃO CBO',
    '[TEMPO DE MORA DO INSS]': 'TEMPO DE MORA DO INSS',
    '[ATUALIZAR VALOR DA CAUSA]': 'ATUALIZAR VALOR DA CAUSA',
    '[VALOR_DA_CAUSA]': 'VALOR_DA_CAUSA',
    '[REDUCAO_FUNCIONAL_ABMLPM]': 'REDUCAO_FUNCIONAL_ABMLPM',
    '[DATA_CESSACAO_AUXILIO_DOENCA]': 'DATA_CESSACAO_AUXILIO_DOENCA',
    '[DATA_PROTOCOLO_ADMINISTRATIVO]': 'DATA_PROTOCOLO_ADMINISTRATIVO',
    'estimada de [...]': 'REDUCAO_FUNCIONAL_ABMLPM',
    '[xx/xx/xxxx]': 'DATA_CESSACAO_AUXILIO_DOENCA',

    # Gerados por IA (4)
    '[FATOS]': 'narrativa_fatos',
    '[LESÕES]': 'descricao_lesoes',
    '[SEQUELAS]': 'descricao_sequelas',
    '[LIMITAÇÕES]': 'descricao_limitacoes',
}


# ==================== VALORES PADRÃO (FALLBACK) ====================

DEFAULT_VALUES = {
    '[ENDEREÇAMENTO]': 'EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA VARA DE SÃO PAULO',
    '[NOME COMPLETO]': '[NOME COMPLETO]',
    '[NOME_COMPLETO]': '[NOME_COMPLETO]',
    '[QUALIFICAÇÃO]': 'brasileiro, [estado civil], [profissão], portador do CPF nº [CPF]',
    '[FUNCAO]': '[FUNCAO]',
    '[DESCRIÇÃO CBO]': '[DESCRIÇÃO DAS ATIVIDADES]',
    '[TEMPO DE MORA DO INSS]': '[TEMPO DE MORA DO INSS]',
    '[ATUALIZAR VALOR DA CAUSA]': '[ATUALIZAR VALOR DA CAUSA]',
    '[VALOR_DA_CAUSA]': '[ATUALIZAR VALOR DA CAUSA]',
    '[REDUCAO_FUNCIONAL_ABMLPM]': '[...]',
    'estimada de [...]': '[...]',
    '[DATA_CESSACAO_AUXILIO_DOENCA]': 'xx/xx/xxxx',
    '[xx/xx/xxxx]': 'xx/xx/xxxx',
    '[DATA_PROTOCOLO_ADMINISTRATIVO]': 'xx/xx/xxxx',
    '[FATOS]': '[FATOS - Descrever acidente]',
    '[LESÕES]': '[LESÕES]',
    '[SEQUELAS]': '[SEQUELAS]',
    '[LIMITAÇÕES]': '[LIMITAÇÕES]',
}
