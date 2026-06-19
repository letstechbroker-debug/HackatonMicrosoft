"""Ferramentas HTTP para o agente Foundry chamar a API do app de BO.

Este módulo expõe wrappers sobre endpoints da API `/api/boletins` para que
o agente possa registrar, listar e consultar boletins de ocorrência.
"""

import os
import json
import logging
from typing import Dict, Any

import requests

# Configuração de logging
logger = logging.getLogger(__name__)

# URL base da API do app (lê de variável de ambiente)
BO_API_URL = os.getenv("BO_API_URL", "http://localhost:8000")
API_TIMEOUT = 10  # segundos


class ToolResult:
    """Resultado padronizado de uma ferramenta."""

    def __init__(self, ok: bool, data: Any = None, erro: str = None):
        self.ok = ok
        self.data = data
        self.erro = erro

    def to_dict(self):
        return {
            "ok": self.ok,
            "data": self.data,
            "erro": self.erro,
        }


def registrar_boletim(
    solicitante: str, cpf: str, data_hora: str, local: str, descricao: str
) -> Dict[str, Any]:
    """Registra um novo boletim de ocorrência via API.

    Args:
        solicitante: Nome de quem está registrando
        cpf: CPF do solicitante (11 dígitos)
        data_hora: Data e hora do fato (ex.: "19/06/2026 18:00")
        local: Local da ocorrência
        descricao: Descrição livre do ocorrido

    Returns:
        Dict com status e dados do boletim criado ou mensagem de erro.
    """
    try:
        payload = {
            "solicitante": solicitante,
            "cpf": cpf,
            "data_hora": data_hora,
            "local": local,
            "descricao": descricao,
        }

        response = requests.post(
            f"{BO_API_URL}/api/boletins",
            json=payload,
            timeout=API_TIMEOUT,
        )

        if response.status_code == 200:
            boletim = response.json()
            logger.info(f"BO registrado: {boletim.get('numero_bo')}")
            return {
                "ok": True,
                "data": boletim,
                "erro": None,
            }
        else:
            erro_msg = f"Erro ao registrar BO: HTTP {response.status_code}"
            logger.error(erro_msg)
            return {
                "ok": False,
                "data": None,
                "erro": erro_msg,
            }

    except requests.RequestException as e:
        erro_msg = f"Falha de conexão ao registrar BO: {str(e)}"
        logger.error(erro_msg)
        return {
            "ok": False,
            "data": None,
            "erro": erro_msg,
        }
    except Exception as e:
        erro_msg = f"Erro inesperado ao registrar BO: {str(e)}"
        logger.error(erro_msg)
        return {
            "ok": False,
            "data": None,
            "erro": erro_msg,
        }


def listar_boletins() -> Dict[str, Any]:
    """Lista todos os boletins registrados.

    Returns:
        Dict com status e lista de boletins ou mensagem de erro.
    """
    try:
        response = requests.get(
            f"{BO_API_URL}/api/boletins",
            timeout=API_TIMEOUT,
        )

        if response.status_code == 200:
            boletins = response.json()
            logger.info(f"Listados {len(boletins)} boletins")
            return {
                "ok": True,
                "data": boletins,
                "erro": None,
            }
        else:
            erro_msg = f"Erro ao listar boletins: HTTP {response.status_code}"
            logger.error(erro_msg)
            return {
                "ok": False,
                "data": None,
                "erro": erro_msg,
            }

    except requests.RequestException as e:
        erro_msg = f"Falha de conexão ao listar boletins: {str(e)}"
        logger.error(erro_msg)
        return {
            "ok": False,
            "data": None,
            "erro": erro_msg,
        }
    except Exception as e:
        erro_msg = f"Erro inesperado ao listar boletins: {str(e)}"
        logger.error(erro_msg)
        return {
            "ok": False,
            "data": None,
            "erro": erro_msg,
        }


def consultar_boletim(numero_bo: str) -> Dict[str, Any]:
    """Consulta um boletim específico pelo número.

    Args:
        numero_bo: Número do boletim (ex.: "BO-2026-0001")

    Returns:
        Dict com status e dados do boletim ou mensagem de erro.
    """
    try:
        response = requests.get(
            f"{BO_API_URL}/api/boletins/{numero_bo}",
            timeout=API_TIMEOUT,
        )

        if response.status_code == 200:
            boletim = response.json()
            logger.info(f"BO consultado: {numero_bo}")
            return {
                "ok": True,
                "data": boletim,
                "erro": None,
            }
        elif response.status_code == 404:
            erro_msg = f"Boletim {numero_bo} não encontrado"
            logger.info(erro_msg)
            return {
                "ok": False,
                "data": None,
                "erro": erro_msg,
            }
        else:
            erro_msg = f"Erro ao consultar BO: HTTP {response.status_code}"
            logger.error(erro_msg)
            return {
                "ok": False,
                "data": None,
                "erro": erro_msg,
            }

    except requests.RequestException as e:
        erro_msg = f"Falha de conexão ao consultar BO: {str(e)}"
        logger.error(erro_msg)
        return {
            "ok": False,
            "data": None,
            "erro": erro_msg,
        }
    except Exception as e:
        erro_msg = f"Erro inesperado ao consultar BO: {str(e)}"
        logger.error(erro_msg)
        return {
            "ok": False,
            "data": None,
            "erro": erro_msg,
        }
