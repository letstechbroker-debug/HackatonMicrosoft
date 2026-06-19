#!/bin/bash
# Entrypoint script para verificar dependências antes de iniciar o app

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}[Startup] Verificando variáveis de ambiente críticas...${NC}"

# Validar variáveis obrigatórias
if [ -z "$DATABASE_URL" ]; then
    echo -e "${RED}[ERROR] DATABASE_URL não configurada${NC}"
    exit 1
fi

echo -e "${GREEN}[OK] DATABASE_URL configurada${NC}"

# Aguardar PostgreSQL estar pronto
echo -e "${YELLOW}[Startup] Aguardando PostgreSQL em ${DATABASE_URL}...${NC}"

MAX_RETRIES=30
RETRY_COUNT=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if pg_isready -h postgres -U boletins -d boletins_db > /dev/null 2>&1; then
        echo -e "${GREEN}[OK] PostgreSQL está pronto${NC}"
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    echo -e "${YELLOW}[Waiting] PostgreSQL não pronto... (${RETRY_COUNT}/${MAX_RETRIES})${NC}"
    sleep 1
done

if [ $RETRY_COUNT -eq $MAX_RETRIES ]; then
    echo -e "${RED}[ERROR] PostgreSQL não ficou pronto após ${MAX_RETRIES}s${NC}"
    exit 1
fi

echo -e "${YELLOW}[Startup] Todas as dependências OK. Iniciando aplicação...${NC}"

# Execute o comando passado
exec "$@"
