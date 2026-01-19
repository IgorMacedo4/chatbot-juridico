# Imagem base Python 3.11 slim (versão reduzida para menor tamanho)
FROM python:3.11-slim

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Variáveis de ambiente para otimização Python
# PYTHONDONTWRITEBYTECODE: Não gera arquivos .pyc (cache bytecode)
# PYTHONUNBUFFERED: Output direto no terminal (logs em tempo real)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Instala dependências do sistema necessárias
# build-essential: compiladores para algumas libs Python
# && rm -rf /var/lib/apt/lists/*: limpa cache apt para reduzir tamanho
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copia apenas requirements.txt primeiro (cache de camadas do Docker)
# Se requirements.txt não mudar, essa camada é reutilizada
COPY requirements.txt .

# Instala dependências Python
# --no-cache-dir: não salva cache do pip (reduz tamanho da imagem)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY . .

# Cria diretórios necessários se não existirem
RUN mkdir -p logs data src/infrastructure/tokens

# Expõe a porta 5000 (padrão do Flask)
EXPOSE 5000

# Define variável de ambiente para porta (pode ser sobrescrita)
ENV API_PORT=5000

# Comando para iniciar o servidor Flask
# python -u: força output unbuffered (logs aparecem imediatamente)
CMD ["python", "-u", "server.py"]
