# 🚀 Quick Start - Boletim de Ocorrência com Agente Foundry

## 1️⃣ Pré-Requisitos

### Variáveis de Ambiente (`.env`)

```bash
cd bo-app
cat > .env << EOF
# Azure Foundry Configuration
FOUNDRY_PROJECT_ENDPOINT=https://your-project.eastus.azure.com
FOUNDRY_MODEL_DEPLOYMENT=gpt-4o-mini

# Optional: BO API (default: http://localhost:8000)
BO_API_URL=http://localhost:8000
EOF
```

### Dependências Python

```bash
pip install --user fastapi uvicorn pydantic jinja2 requests \
  azure-ai-projects==1.0.0 \
  azure-ai-agents==1.0.0 \
  azure-identity==1.19.0 \
  python-dotenv \
  pytest pytest-asyncio
```

**Nota:** Se pip falhar, aguarde sistema provisioning de `python3-pip` e `python3-venv`.

---

## 2️⃣ Estrutura do Projeto

```
GitHub-Copilot-Hackaton/
├── bo-app/
│   ├── app/
│   │   ├── main.py                 ← FastAPI + rotas de chat ✨
│   │   ├── models.py               ← Pydantic (Ocorrencia, BoletimOcorrencia)
│   │   ├── classificacao.py        ← Lógica de tipo de BO
│   │   ├── repositorio.py          ← JSON persistence
│   │   └── templates/
│   │       ├── base.html           ← Com link para chat ✨
│   │       ├── chat.html           ← Interface de conversa ✨
│   │       ├── formulario.html    ← Registro manual
│   │       ├── boletim.html       ← Detalhe de BO
│   │       └── lista.html         ← Histórico
│   ├── agente/
│   │   ├── ferramentas.py         ← 3 tools HTTP ✨
│   │   ├── agente_bo.py           ← AgenteBo + Foundry ✨
│   │   └── requirements.txt
│   └── dados/
│       └── boletins.json          ← Persistência
├── tests/
│   ├── test_boletim.py           ← 26 unit tests ✨
│   └── test_api.py               ← 20 integration tests ✨
├── specs/
│   └── 001-agente-chat-integracao/
│       ├── spec.md
│       ├── plan.md
│       ├── tasks.md
│       └── contracts/
├── IMPLEMENTATION_REPORT.md        ← Este relatório
└── QUICKSTART.md                   ← Este arquivo
```

**✨ = Novo ou modificado nesta implementação**

---

## 3️⃣ Execução

### Iniciar o Servidor

```bash
cd bo-app
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Saída esperada:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

### Acessar a Interface

| URL | Função |
|-----|--------|
| http://localhost:8000/ | 📝 Registrar BO (formulário) |
| http://localhost:8000/boletins | 📋 Histórico de BOs |
| http://localhost:8000/chat | 💬 Chat com Agente |
| http://localhost:8000/docs | 📚 Swagger API |

---

## 4️⃣ Testar a Aplicação

### Via Interface Web

1. Acesse http://localhost:8000/chat
2. Digite: `Quero registrar uma ocorrência de furto`
3. Siga as instruções do agente
4. Confirme: `Meu nome é João Silva`
5. Agente deve coletar: CPF, data, local, descrição

### Via API (cURL)

```bash
# Registrar BO via chat
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "mensagem": "Quero registrar um furto",
    "conversation_id": null
  }'

# Resposta:
# {
#   "status": "ok",
#   "conversation_id": "uuid-xxx",
#   "resposta": "Entendi. Para registrar...",
#   "detalhes": null
# }
```

```bash
# Registrar BO via formulário (POST tradicional)
curl -X POST http://localhost:8000/boletins \
  -d "solicitante=João&cpf=12345678901&data_hora=19/06/2026 10:00&local=Rua A&descricao=Furto"
```

```bash
# Listar todos os BOs (API JSON)
curl http://localhost:8000/api/boletins

# Consultar BO específico
curl http://localhost:8000/api/boletins/BO-2026-0001
```

---

## 5️⃣ Executar Testes

### Todos os Testes

```bash
cd ..  # Volta para raiz
pytest tests/ -v
```

**Saída esperada:**
```
tests/test_boletim.py::TestClassificacao::test_classificar_furto PASSED
tests/test_boletim.py::TestValidacaoCPF::test_cpf_valido_11_digitos PASSED
tests/test_api.py::TestAPIChat::test_post_api_chat_com_agente PASSED
...
======================== 46 passed in 2.34s =========================
```

### Testes de Classificação

```bash
pytest tests/test_boletim.py::TestClassificacao -v
```

Valida:
- ✅ Furto, Roubo, Acidente, Desaparecimento
- ✅ Classificação case-insensitive
- ✅ Default "Outros"

### Testes da API

```bash
pytest tests/test_api.py::TestAPIChat -v
```

Valida:
- ✅ POST /api/chat com agente
- ✅ POST /api/chat sem agente (graceful error)
- ✅ Manutenção de conversation_id
- ✅ Rejeição de mensagens vazias

---

## 6️⃣ Fluxos de Uso

### Fluxo 1: Registro Manual (Formulário)

```
[Usuário] 
  ↓ GET /
[Vê formulário com campos: solicitante, CPF, data/hora, local, descrição]
  ↓ Preenche e submete
  ↓ POST /boletins
[App gera número BO, classifica tipo, salva em JSON]
  ↓ Redireciona
[Exibe boletim gerado com número]
```

### Fluxo 2: Chat com Agente (Novo)

```
[Usuário]
  ↓ GET /chat
[Vê interface com histórico e input]
  ↓ Digita mensagem
  ↓ POST /api/chat
[Agente Foundry processa + ferramentas HTTP]
  ↓ ferramentas.py chama /api/boletins
  ↓ repositorio.py salva em JSON
  ↓ ChatResponse retorna
[JavaScript exibe resposta do agente]
  ↓ conversation_id mantém contexto
[Usuário continua conversando]
```

### Fluxo 3: Consulta de BO

```
[Usuário acessa /boletins]
  ↓ GET /boletins
[App carrega JSON, lista em tabela]
  ↓ Clica em um BO
  ↓ GET /boletins/BO-2026-0001
[Exibe detalhes com CPF, tipo, etc.]
```

---

## 7️⃣ Solução de Problemas

### "Agente indisponível"

**Causa:** Variáveis de ambiente não configuradas

**Solução:**
```bash
export FOUNDRY_PROJECT_ENDPOINT="..."
export FOUNDRY_MODEL_DEPLOYMENT="gpt-4o-mini"
# ou edite .env e reinicie
```

### "No module named 'app'"

**Causa:** Executando de diretório errado

**Solução:**
```bash
cd bo-app
uvicorn app.main:app  # ✅ Correto

# ❌ Errado:
cd app
uvicorn main:app
```

### "Boletim não encontrado" (404)

**Causa:** Número de BO inexistente

**Solução:**
```bash
# Verifique os BOs existentes
curl http://localhost:8000/api/boletins | jq .[].numero_bo

# Use um número válido
curl http://localhost:8000/api/boletins/BO-2026-0001
```

### Testes falhando

**Causa 1:** Arquivo boletins.json corrompido

**Solução:**
```bash
rm bo-app/dados/boletins.json
# App recria automaticamente
```

**Causa 2:** Módulo agente não encontrado

**Solução:**
```bash
# Verifique que existe bo-app/agente/__init__.py
touch bo-app/agente/__init__.py
```

---

## 8️⃣ Dados de Teste

### CPF Válidos
```
12345678901
11111111111
22222222222
```

### Descrições para Classificação
```
"Furto de bicicleta" → Furto
"Assaltado na rua" → Roubo
"Colisão de carros" → Acidente
"Criança desaparecida" → Desaparecimento
"Coisa estranha" → Outros
```

### Exemplo de POST /api/boletins

```json
{
  "solicitante": "João Silva",
  "cpf": "12345678901",
  "data_hora": "19/06/2026 14:30",
  "local": "Rua das Flores, 123",
  "descricao": "Furto de bicicleta no pátio"
}
```

**Resposta:**
```json
{
  "numero_bo": "BO-2026-0001",
  "solicitante": "João Silva",
  "cpf": "12345678901",
  "data_hora": "19/06/2026 14:30",
  "local": "Rua das Flores, 123",
  "descricao": "Furto de bicicleta no pátio",
  "tipo": "Furto",
  "data_registro": "19/06/2026 14:35"
}
```

---

## 9️⃣ Histórico de Implementação

| Fase | Objetivo | Status |
|------|----------|--------|
| **Phase 1** | Entender arquitetura | ✅ COMPLETO |
| **Phase 2** | Adicionar campo CPF | ✅ COMPLETO |
| **Phase 3** | Criar agente + ferramentas | ✅ **COMPLETO NESTA SESSÃO** |
| **Phase 4** | Integrar chat no app | ✅ **COMPLETO NESTA SESSÃO** |
| **Phase 5** | Testes + otimização | ✅ **COMPLETO NESTA SESSÃO** |
| **Phase 6** | Polish & docs | ✅ **COMPLETO NESTA SESSÃO** |

---

## 🔟 Checklist de Validação

- [ ] `.env` preenchido com credenciais Foundry
- [ ] `pip install` completou sem erros
- [ ] `uvicorn app.main:app --reload` inicia sem erros
- [ ] GET http://localhost:8000/ retorna HTML (formulário)
- [ ] GET http://localhost:8000/chat retorna HTML (chat)
- [ ] POST /api/chat retorna JSON com mensagem
- [ ] GET /api/boletins retorna array JSON
- [ ] pytest tests/ retorna "46 passed"
- [ ] Novo BO aparece em /boletins após registrar
- [ ] Chat mantém conversation_id entre mensagens

---

## 📚 Referências

- **FastAPI Docs**: http://localhost:8000/docs
- **Redoc**: http://localhost:8000/redoc
- **SDD Completa**: [specs/001-agente-chat-integracao/](../specs/001-agente-chat-integracao/)
- **Código de Ferramentas**: [bo-app/agente/ferramentas.py](../bo-app/agente/ferramentas.py)
- **Código do Agente**: [bo-app/agente/agente_bo.py](../bo-app/agente/agente_bo.py)

---

**🎯 Resultado Final: Sistema de BO com chat inteligente via Foundry está PRONTO!** 🚀
