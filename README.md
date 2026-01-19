# Assistente Jurídico Inteligente

**Chatbot personalizado para escritórios de advocacia com RAG e geração automatizada de documentos.**

Um assistente virtual que combina processamento de linguagem natural com conhecimento específico do escritório, capaz de responder perguntas sobre processos, jurisprudências e gerar petições completas automaticamente.

![Demonstração do Assistente Jurídico](ia_escritorio_peticao.gif)

---

## O Problema

Escritórios de advocacia gastam horas elaborando petições iniciais repetitivas, consultando jurisprudências manualmente e respondendo as mesmas perguntas sobre processos. O tempo do advogado é desperdiçado em tarefas operacionais.

## A Solução

Um chatbot conversacional que:

- **Conhece o escritório** — Responde sobre colaboradores, especialidades e processos usando dados atualizados.
- **Consulta jurisprudências** — Busca e cita decisões relevantes do banco de dados do escritório via RAG
- **Gera petições automaticamente** — Processa documentos do cliente, extrai dados e cria petições formatadas com cabeçalho e rodapé, salvando direto no Google Drive

---

## Como Funciona

1. O usuário envia uma mensagem ou link de pasta do Google Drive
2. O chatbot identifica a intenção e aciona a ferramenta apropriada
3. Para geração de petições: processa PDFs e Google Docs, extrai dados, gera narrativas com IA e preenche o template
4. O documento final é salvo na pasta do cliente, pronto para revisão

---

## Stack Técnica

| Camada | Tecnologia |
|--------|------------|
| Backend | Python, Flask |
| LLM | LangChain , ChatGPT , Gemini, Llama , Claude |
| RAG | Google Sheets como fonte de dados |
| Integrações | Google Drive API, Google Docs API |
| Infraestrutura | Docker |

---

## Funcionalidades

**Chatbot Conversacional**
- Respostas contextualizadas sobre o escritório
- Consulta de jurisprudências por similaridade
- Detecção de intenção e acionamento de ferramentas

**Geração de Petições**
- Processamento de múltiplos tipos de documentos (PDF, Google Docs)
- Extração de dados via regex
- Geração de narrativas jurídicas com IA
- Preenchimento de templates preservando formatação
- Inserção automática de imagens e prints

**Integrações**
- Google Drive para armazenamento
- Google Sheets para base de conhecimento
- Templates no Google Docs

---

## Autor

Desenvolvido como demonstração de integração entre IA conversacional, RAG e automação de processos de negócio.
