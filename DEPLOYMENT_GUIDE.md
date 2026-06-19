# 🚀 DOCKER SWARM DEPLOYMENT GUIDE

## 📋 Arquivos Criados

Todos os arquivos de infraestrutura foram criados:

```
bo-app/
├── Dockerfile                 ✅ Multi-stage build (40 linhas)
├── .dockerignore             ✅ Otimizar build context (28 linhas)
├── entrypoint.sh             ✅ Script de startup (48 linhas)
├── requirements.txt          ✅ Deps Python atualizadas
└── .env.example              ✅ Template de variáveis

Project root:
├── docker-compose.yml        ✅ Stack Swarm (3 serviços - 104 linhas)
├── init-db.sql               ✅ Schema PostgreSQL (80 linhas)
├── nginx.conf                ✅ Reverse proxy Nginx (162 linhas)
└── DEPLOYMENT_GUIDE.md       ← Este arquivo
```

---

## 🎯 Arquitetura Final

```
┌─────────────────────────────────────────────┐
│  https://hackaton.devbroker.pro/           │ (Cloudflare tunnel)
│  Port 443 (HTTPS)                          │
└──────────────┬──────────────────────────────┘
               │ HTTPS via Cloudflare
               ↓
        ┌──────────────────┐
        │ Docker Swarm     │
        │ Network: Microsoft│
        └──────────────────┘
               ↓
        ┌──────────────────┐
        │    Nginx         │ (port 3535)
        │  :3535           │ ← Reverse proxy
        └────────┬─────────┘
                 │ (internal Docker network)
                 ↓
        ┌──────────────────┐
        │  FastAPI App     │ (port 8000)
        │  boletim-app     │ ← Health check
        │  :8000           │    /health
        └────────┬─────────┘
                 │
                 ↓
        ┌──────────────────┐
        │  PostgreSQL      │ (port 5432)
        │  postgres        │ ← Dados persistentes
        │  :5432           │    (volume)
        └──────────────────┘
```

---

## 📝 STEP-BY-STEP DEPLOYMENT

### PASSO 1: Preparação do Host

Verifique que Docker Swarm está inicializado:

```bash
# Verificar status do Swarm
docker info | grep Swarm

# Se "Swarm: inactive", inicialize:
docker swarm init

# Se já é parte de um Swarm (manager), verifique:
docker swarm ca
```

Verifique que a rede "Microsoft" existe:

```bash
docker network ls | grep Microsoft

# Se não existe, crie:
docker network create -d overlay Microsoft
```

---

### PASSO 2: Preparar Variáveis de Ambiente

```bash
# Entre no diretório raiz do projeto
cd /home/admincoruja/Desenvolvimento/HackatonsMicrosoft/GitHub-Copilot-Hackaton

# Copie o template de .env
cp bo-app/.env.example bo-app/.env

# Edite com suas credenciais reais
nano bo-app/.env
# ou
vim bo-app/.env
```

**Valores críticos a atualizar:**

```env
# Database (mude a senha!)
DB_PASSWORD=MUDE_PARA_SENHA_FORTE

# Foundry (suas credenciais Azure)
FOUNDRY_PROJECT_ENDPOINT=https://seu-endpoint.azure.com
FOUNDRY_MODEL_DEPLOYMENT=gpt-4o-mini

# Secret key (gere uma nova)
SECRET_KEY=GERE_COM: python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

### PASSO 3: Construir a Imagem Docker

```bash
# Verifique Dockerfile antes de construir
cat bo-app/Dockerfile

# Construa a imagem (do diretório raiz)
docker build -f bo-app/Dockerfile -t boletim-app:latest ./bo-app

# Verifique a imagem foi criada
docker images | grep boletim-app
# Deve mostrar: boletim-app  latest  <image-id>  <size>
```

**Opcionalmente, teste localmente:**

```bash
# Teste com docker-compose (não Swarm)
docker-compose up --build

# Acesse http://localhost:8000
# Verifique:
# - GET http://localhost:8000/health → {"status": "ok"}
# - GET http://localhost:3535/health → {"status": "ok"}
# - Nginx está roteando corretamente

# Para interromper:
Ctrl+C
docker-compose down
```

---

### PASSO 4: Deploy no Docker Swarm

```bash
# Certifique-se de estar no diretório raiz
cd /home/admincoruja/Desenvolvimento/HackatonsMicrosoft/GitHub-Copilot-Hackaton

# Deploy da stack
docker stack deploy -c docker-compose.yml hackaton

# Verifique o deploy
docker stack services hackaton
```

**Saída esperada:**

```
ID             NAME                  MODE        REPLICAS   IMAGE              PORTS
abc123...      hackaton_postgres     replicated  1/1        postgres:16-alpine
def456...      hackaton_boletim-app  replicated  1/1        boletim-app:latest
ghi789...      hackaton_nginx        replicated  1/1        nginx:latest       *:3535->3535/tcp
```

Todos devem mostrar `1/1` em REPLICAS.

---

### PASSO 5: Verificar Health Checks

```bash
# Aguarde 30-40 segundos para os serviços ficarem healthy

# Verifique status
docker service ls
docker service ps hackaton_boletim-app

# Logs da aplicação
docker service logs hackaton_boletim-app --follow

# Logs do PostgreSQL
docker service logs hackaton_postgres

# Logs do Nginx
docker service logs hackaton_nginx
```

Se algum serviço não estiver "Running", verifique logs para diagnóstico.

---

### PASSO 6: Validar Conectividade

**Teste dentro do Swarm:**

```bash
# Entre em um container para testar conectividade
docker exec -it $(docker ps -f name=boletim -q) bash

# Dentro do container:
curl http://localhost:8000/health
curl http://localhost:3535/health
curl http://boletim-app:8000/health  # Via DNS interno
```

**Teste Health Checks:**

```bash
# Verifique que todos os serviços estão "healthy"
docker service inspect hackaton_boletim-app | grep -A 10 "Health"
docker service inspect hackaton_postgres | grep -A 10 "Health"
docker service inspect hackaton_nginx | grep -A 10 "Health"
```

---

### PASSO 7: Configurar Cloudflare Tunnel

O seu túnel Cloudflare deve apontar para:

```
Protocol: HTTP
Host: hackaton (ou localhost, depende da configuração)
Port: 3535
```

Verifique que a rota está ativa:

```bash
# Via CLI Cloudflare (se tiver)
cloudflare tunnel run

# Via dashboard: https://dash.cloudflare.com/
# → Tunnel → hackaton → Public hostname
# → https://hackaton.devbroker.pro → http://hackaton:3535
```

---

### PASSO 8: Testar Acesso Público

```bash
# Teste o acesso via HTTPS
curl -i https://hackaton.devbroker.pro/

# Deve retornar HTTP 200 (ou redirecionar para /formulario.html)

# Teste health check público
curl -i https://hackaton.devbroker.pro/health

# Deve retornar:
# HTTP/1.1 200 OK
# {"status": "ok", "service": "boletim-app", "version": "1.0.0"}

# Teste API
curl -i https://hackaton.devbroker.pro/api/boletins

# Teste chat
curl -i -X POST https://hackaton.devbroker.pro/api/chat \
  -H "Content-Type: application/json" \
  -d '{"mensagem": "Teste", "conversation_id": null}'
```

---

## 🔍 TROUBLESHOOTING

### Serviço não fica "Running"

```bash
# Verifique logs
docker service logs hackaton_boletim-app --details

# Causas comuns:
# 1. Porta já em uso
docker lsof -i :3535
# 2. Imagem não encontrada
docker images | grep boletim
# 3. Variável de ambiente faltando
docker service inspect hackaton_boletim-app | grep FOUNDRY
```

### PostgreSQL não fica healthy

```bash
# Verifique credenciais no .env
grep DB_ bo-app/.env

# Verifique se volume está criado
docker volume ls | grep postgres_data

# Entre no container e teste
docker exec -it $(docker ps -f name=postgres -q) \
  psql -U boletins -d boletins_db -c "SELECT 1"
```

### Nginx retorna 502 Bad Gateway

```bash
# Verifique que FastAPI está rodando
docker service ps hackaton_boletim-app

# Verifique que FastAPI está escutando em porta correta
docker exec -it $(docker ps -f name=boletim -q) \
  netstat -tlnp | grep 8000

# Verifique logs do Nginx
docker service logs hackaton_nginx --follow
```

### Cloudflare não roteando

```bash
# Verifique que Nginx expõe porta 3535
docker service ls | grep nginx
# Deve mostrar: *:3535->3535/tcp

# Teste localmente (se em servidor cloud)
curl http://localhost:3535/health

# Verifique config do túnel Cloudflare:
# Host deve ser: "hackaton" ou IP do swarm manager
# Port deve ser: 3535
```

---

## 🔐 Segurança em Produção

### Recomendações

1. **Senhas do Banco**
   ```bash
   # Mude a padrão (boletins_password)
   # Use gerador de senhas
   openssl rand -base64 32
   ```

2. **Secret Keys**
   ```bash
   # Gere nova secret key
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. **Limites de Recursos**
   - ✅ Já configurados no docker-compose.yml
   - FastAPI: max 1GB RAM, 1 CPU
   - PostgreSQL: max 512MB RAM, 0.5 CPU
   - Nginx: max 256MB RAM, 0.5 CPU

4. **HTTPS via Cloudflare**
   - ✅ Já configurado
   - Cloudflare maneja certificados SSL
   - Nginx usa HTTP internally (seguro)

5. **Backups**
   ```bash
   # Backup do volume PostgreSQL
   docker run --rm -v postgres_data:/data -v $(pwd):/backup \
     alpine tar czf /backup/postgres-backup.tar.gz /data
   ```

---

## 📊 Monitoramento Básico

### Comandos Úteis

```bash
# Ver status dos serviços
docker stack services hackaton

# Ver detalhes de um serviço
docker service inspect hackaton_boletim-app

# Ver logs em tempo real
docker service logs hackaton_boletim-app -f

# Estatísticas de CPU/memória
docker stats

# Ver eventos
docker events --filter type=service
```

### Alertas Simples (Script Cron)

```bash
#!/bin/bash
# check_health.sh

HEALTH=$(curl -s https://hackaton.devbroker.pro/health | grep -c "ok")

if [ $HEALTH -eq 0 ]; then
  echo "⚠️ Health check failed!" | mail -s "Hackaton Alert" admin@example.com
fi
```

```bash
# Adicione ao crontab (a cada 5 min)
crontab -e
# */5 * * * * /path/to/check_health.sh
```

---

## 📈 Escalabilidade (Futuro)

### Aumentar Replicas

```bash
# De 1 para 3 replicas
docker service scale hackaton_boletim-app=3

# Nginx automaticamente fará load balance
# Verifique:
docker service ps hackaton_boletim-app
# Deve mostrar 3 tasks rodando
```

### Adicionar PostgreSQL Replication (Futuro)

```bash
# Quando precisar HA para banco:
# 1. Adicionar replica(s) ao docker-compose
# 2. Configurar replication slots
# 3. Failover automático com patroni
```

---

## 🧹 Limpeza e Manutenção

### Remover Stack (Se Necessário)

```bash
# Remove todos os serviços (mantém volumes!)
docker stack rm hackaton

# Verifique que foi removido
docker stack ls

# Se quiser remover volumes também (CUIDADO - apaga dados!)
docker volume rm postgres_data
```

### Atualizar Aplicação

```bash
# 1. Rebuild a imagem
docker build -f bo-app/Dockerfile -t boletim-app:latest ./bo-app

# 2. Recarregue a stack
docker stack deploy -c docker-compose.yml hackaton

# Docker automaticamente fará rolling update
# Verifi que os tasks foram atualizados:
docker service ps hackaton_boletim-app
```

---

## ✅ Checklist Final

Antes de considerar o deployment pronto:

- [ ] Docker Swarm inicializado (`docker swarm ca`)
- [ ] Rede "Microsoft" existe (`docker network ls`)
- [ ] Arquivo `.env` configurado com senhas reais
- [ ] Imagem Docker buildada com sucesso
- [ ] `docker-compose.yml` válido (`docker-compose config`)
- [ ] Stack deployed (`docker stack ls | grep hackaton`)
- [ ] Todos os serviços em estado "Running"
- [ ] Health checks passando
- [ ] Acesso local funcionando (http://localhost:3535)
- [ ] Cloudflare tunnel apontando para :3535
- [ ] Acesso público funcionando (https://hackaton.devbroker.pro)
- [ ] API respondendo JSON
- [ ] Chat disponível em /chat

---

## 📞 Próximas Etapas

Após deploy bem-sucedido:

1. **Migração de Dados** (se houver dados no JSON)
   - Script para migrar de JSON → PostgreSQL
   - Rodar antes de ir para produção

2. **Logging Centralizado** (opcional)
   - ELK Stack (Elasticsearch + Logstash + Kibana)
   - Ou: Splunk, DataDog, etc.

3. **Monitoring & Alertas** (opcional)
   - Prometheus + Grafana
   - CloudWatch (se usar AWS)
   - Datadog

4. **CI/CD Pipeline** (futuro)
   - GitHub Actions para auto-deploy
   - Testes automáticos antes de push
   - Rolling updates automáticos

5. **Backup & DR** (produção)
   - Backup diário do PostgreSQL
   - Armazenamento remoto (S3, GCS, etc.)
   - Teste de restore regularmente

---

**Status:** ✅ **PRONTO PARA DEPLOYMENT**

*Todos os 6 skills de engenharia aplicados:*
1. ✅ Docker & Containerization
2. ✅ Docker Swarm Orchestration  
3. ✅ PostgreSQL Integration
4. ✅ Environment Management
5. ✅ Health Checks & Service Discovery
6. ✅ Reverse Proxy (Nginx)

*Próximo comando:*
```bash
cd /home/admincoruja/Desenvolvimento/HackatonsMicrosoft/GitHub-Copilot-Hackaton
docker stack deploy -c docker-compose.yml hackaton
```
