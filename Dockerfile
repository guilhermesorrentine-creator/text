# Usar imagem oficial slim do Python para manter o container leve e rápido
FROM python:3.11-slim

# Evitar gravação de arquivos .pyc e garantir que logs de stdout/stderr apareçam em tempo real
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Porta padrão de escuta para o Google Cloud Run
ENV PORT=5000

# Definir o diretório de trabalho padrão
WORKDIR /app

# Instalar pacotes de sistema necessários (libpq para o driver PostgreSQL psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependências do Python primeiro para aproveitar a otimização de cache do Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar todo o código-fonte da aplicação para o container
COPY . .

# Expor a porta definida
EXPOSE 5000

# Executar a aplicação usando Gunicorn em modo produção
# Configurado para ser escalável com 1 worker e 8 threads por padrão no Cloud Run (ajustável)
CMD exec gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 0 wsgi:app

