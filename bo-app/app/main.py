"""Aplicação web do sistema de Boletim de Ocorrência (BO).

Expõe duas interfaces:
- Rotas HTML: formulário para registrar e visualizar boletins (uso humano).
- Rotas /api: endpoints JSON usados por integrações, como o agente Foundry.
"""

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from pydantic import BaseModel

from app.classificacao import montar_boletim
from app.models import BoletimOcorrencia, Ocorrencia
from app.repositorio import (
    buscar_por_numero,
    carregar_boletins,
    contar_boletins,
    salvar_boletim,
)

# Importa o agente Foundry (será instanciado quando disponível)
try:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agente"))
    from agente_bo import AgenteBo
    agente = AgenteBo()
except Exception as e:
    # Se o agente não estiver disponível, define como None
    agente = None
    print(f"Aviso: Agente Foundry não está disponível: {e}")

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Sistema de Boletim de Ocorrência")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# -------------------- Modelos para o chat --------------------


class ChatRequest(BaseModel):
    """Requisição de chat do usuário."""

    mensagem: str
    conversation_id: str = None


class ChatResponse(BaseModel):
    """Resposta do agente no chat."""

    status: str
    conversation_id: str
    resposta: str
    detalhes: str = None


# -------------------- Rotas HTML (interface do cidadão) --------------------


@app.get("/", response_class=HTMLResponse)
def exibir_formulario(request: Request):
    """Exibe o formulário de registro de ocorrência."""
    return templates.TemplateResponse("formulario.html", {"request": request})


@app.post("/boletins", response_class=HTMLResponse)
def registrar_boletim(
    request: Request,
    solicitante: str = Form(...),
    cpf: str = Form(...),
    data_hora: str = Form(...),
    local: str = Form(...),
    descricao: str = Form(...),
):
    """Recebe os dados do formulário, gera e salva o boletim."""
    ocorrencia = Ocorrencia(
        solicitante=solicitante,
        cpf=cpf,
        data_hora=data_hora,
        local=local,
        descricao=descricao,
    )
    boletim = montar_boletim(ocorrencia, contar_boletins())
    salvar_boletim(boletim)
    return templates.TemplateResponse(
        "boletim.html", {"request": request, "boletim": boletim.model_dump()}
    )


@app.get("/boletins", response_class=HTMLResponse)
def listar_boletins(request: Request):
    """Exibe o histórico de boletins registrados."""
    boletins = carregar_boletins()
    return templates.TemplateResponse(
        "lista.html", {"request": request, "boletins": boletins}
    )


@app.get("/boletins/{numero_bo}", response_class=HTMLResponse)
def detalhar_boletim(request: Request, numero_bo: str):
    """Exibe os detalhes de um boletim específico."""
    boletim = buscar_por_numero(numero_bo)
    if boletim is None:
        raise HTTPException(status_code=404, detail="Boletim não encontrado")
    return templates.TemplateResponse(
        "boletim.html", {"request": request, "boletim": boletim}
    )


# -------------------- Rotas /api (integrações e agente) --------------------


@app.post("/api/boletins", response_model=BoletimOcorrencia)
def api_registrar_boletim(ocorrencia: Ocorrencia):
    """Registra um boletim a partir de um JSON e retorna o boletim gerado."""
    boletim = montar_boletim(ocorrencia, contar_boletins())
    salvar_boletim(boletim)
    return boletim


@app.get("/api/boletins")
def api_listar_boletins():
    """Retorna o histórico de boletins em JSON."""
    return carregar_boletins()


@app.get("/api/boletins/{numero_bo}")
def api_detalhar_boletim(numero_bo: str):
    """Retorna um boletim específico em JSON."""
    boletim = buscar_por_numero(numero_bo)
    if boletim is None:
        raise HTTPException(status_code=404, detail="Boletim não encontrado")
    return boletim


# -------------------- Rotas de Chat (Agente Foundry) --------------------


@app.get("/chat", response_class=HTMLResponse)
def exibir_chat(request: Request):
    """Exibe a interface de chat com o agente."""
    agente_disponivel = agente is not None
    return templates.TemplateResponse(
        "chat.html", {"request": request, "agente_disponivel": agente_disponivel}
    )


@app.post("/api/chat", response_model=ChatResponse)
def api_chat(chat_req: ChatRequest):
    """Processa mensagem de chat e retorna resposta do agente."""
    if not agente:
        return ChatResponse(
            status="erro",
            conversation_id=chat_req.conversation_id or "sem-agente",
            resposta="Agente Foundry não está disponível. Verifique a configuração.",
            detalhes="Variáveis de ambiente do Foundry não preenchidas ou credenciais ausentes.",
        )

    if not chat_req.mensagem or not chat_req.mensagem.strip():
        return ChatResponse(
            status="erro",
            conversation_id=chat_req.conversation_id or "invalida",
            resposta="Por favor, envie uma mensagem não vazia.",
        )

    try:
        resultado = agente.enviar_mensagem(
            chat_req.mensagem, chat_req.conversation_id
        )
        return ChatResponse(**resultado)
    except Exception as e:
        return ChatResponse(
            status="erro",
            conversation_id=chat_req.conversation_id or "erro-processamento",
            resposta="Erro ao processar sua mensagem. Tente novamente.",
            detalhes=str(e),
        )


# -------------------- Health Check --------------------


@app.get("/health")
def health_check():
    """Health check endpoint para Docker/Swarm.
    
    Verifica:
    - Status básico da aplicação
    - Conectividade com banco de dados (quando PostgreSQL for implementado)
    """
    return {
        "status": "ok",
        "service": "boletim-app",
        "version": "1.0.0"
    }
