"""Testes da API de Chat e endpoints do agente.

Testa:
- Endpoints HTTP da aplicação FastAPI
- Respostas de chat
- Integração com agente (mock)
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Importa a aplicação FastAPI
from app.main import app
from app.models import Ocorrencia


client = TestClient(app)


class TestRotasHTML:
    """Testes das rotas HTML."""

    def test_get_formulario(self):
        """GET / deve retornar o formulário de registro."""
        response = client.get("/")
        assert response.status_code == 200
        assert "formulario" in response.text.lower() or "registrar" in response.text.lower()

    def test_get_historico(self):
        """GET /boletins deve retornar a lista de boletins."""
        response = client.get("/boletins")
        assert response.status_code == 200

    def test_get_chat(self):
        """GET /chat deve retornar a interface de chat."""
        response = client.get("/chat")
        assert response.status_code == 200
        assert "chat" in response.text.lower()


class TestAPIBoletins:
    """Testes dos endpoints da API de boletins."""

    def test_post_api_registrar_boletim(self):
        """POST /api/boletins deve registrar um novo boletim."""
        dados = {
            "solicitante": "João Silva",
            "cpf": "12345678901",
            "data_hora": "19/06/2026 10:00",
            "local": "Rua A, Centro",
            "descricao": "Furto de celular",
        }

        response = client.post("/api/boletins", json=dados)

        assert response.status_code == 200
        resultado = response.json()

        assert resultado["numero_bo"] is not None
        assert resultado["solicitante"] == "João Silva"
        assert resultado["cpf"] == "12345678901"
        assert resultado["tipo"] == "Furto"

    def test_post_api_registrar_boletim_valida_cpf(self):
        """POST /api/boletins deve validar CPF (11 dígitos)."""
        dados_invalidos = {
            "solicitante": "Maria",
            "cpf": "1234567890",  # Apenas 10 dígitos
            "data_hora": "19/06/2026 10:00",
            "local": "Rua B",
            "descricao": "Roubo",
        }

        response = client.post("/api/boletins", json=dados_invalidos)

        assert response.status_code == 422  # Unprocessable Entity

    def test_get_api_listar_boletins(self):
        """GET /api/boletins deve retornar lista de boletins."""
        # Registra um boletim primeiro
        dados = {
            "solicitante": "Pedro",
            "cpf": "11111111111",
            "data_hora": "19/06/2026 11:00",
            "local": "Rua C",
            "descricao": "Acidente",
        }
        client.post("/api/boletins", json=dados)

        # Lista boletins
        response = client.get("/api/boletins")

        assert response.status_code == 200
        boletins = response.json()
        assert isinstance(boletins, list)
        assert len(boletins) > 0

    def test_get_api_detalhar_boletim_existente(self):
        """GET /api/boletins/{numero_bo} deve retornar boletim específico."""
        # Registra um boletim
        dados = {
            "solicitante": "Ana",
            "cpf": "22222222222",
            "data_hora": "19/06/2026 12:00",
            "local": "Rua D",
            "descricao": "Desaparecimento",
        }
        response_registro = client.post("/api/boletins", json=dados)
        numero_bo = response_registro.json()["numero_bo"]

        # Consulta o boletim
        response = client.get(f"/api/boletins/{numero_bo}")

        assert response.status_code == 200
        boletim = response.json()
        assert boletim["numero_bo"] == numero_bo
        assert boletim["solicitante"] == "Ana"

    def test_get_api_detalhar_boletim_inexistente(self):
        """GET /api/boletins/{numero_bo} deve retornar 404 se não existir."""
        response = client.get("/api/boletins/BO-9999-9999")

        assert response.status_code == 404
        assert "não encontrado" in response.json()["detail"].lower() or \
               "not found" in response.json()["detail"].lower()


class TestAPIChat:
    """Testes da API de chat."""

    @patch("app.main.agente")
    def test_post_api_chat_com_agente(self, mock_agente):
        """POST /api/chat deve processar mensagem com agente."""
        # Mock do agente
        mock_agente.enviar_mensagem.return_value = {
            "status": "ok",
            "conversation_id": "conv-123",
            "resposta": "Olá, como posso ajudar?",
            "detalhes": None,
        }

        dados = {
            "mensagem": "Quero registrar uma ocorrência",
            "conversation_id": None,
        }

        response = client.post("/api/chat", json=dados)

        assert response.status_code == 200
        resultado = response.json()

        assert resultado["status"] == "ok"
        assert resultado["conversation_id"] is not None
        assert "ajudar" in resultado["resposta"].lower()

    @patch("app.main.agente", None)
    def test_post_api_chat_sem_agente(self):
        """POST /api/chat deve retornar erro se agente indisponível."""
        dados = {
            "mensagem": "Teste",
            "conversation_id": None,
        }

        response = client.post("/api/chat", json=dados)

        assert response.status_code == 200
        resultado = response.json()

        assert resultado["status"] == "erro"
        assert "não está disponível" in resultado["resposta"].lower()

    @patch("app.main.agente")
    def test_post_api_chat_mantém_conversation_id(self, mock_agente):
        """POST /api/chat deve manter conversation_id entre mensagens."""
        mock_agente.enviar_mensagem.return_value = {
            "status": "ok",
            "conversation_id": "conv-456",
            "resposta": "Entendido",
            "detalhes": None,
        }

        conversation_id = "conv-456"
        dados = {
            "mensagem": "Segunda mensagem",
            "conversation_id": conversation_id,
        }

        response = client.post("/api/chat", json=dados)
        resultado = response.json()

        assert resultado["conversation_id"] == conversation_id

    @patch("app.main.agente")
    def test_post_api_chat_mensagem_vazia(self, mock_agente):
        """POST /api/chat deve rejeitar mensagem vazia."""
        dados = {
            "mensagem": "   ",  # Apenas espaços
            "conversation_id": None,
        }

        response = client.post("/api/chat", json=dados)

        assert response.status_code == 200
        resultado = response.json()

        assert resultado["status"] == "erro"
        assert "vazia" in resultado["resposta"].lower() or \
               "empty" in resultado["resposta"].lower()

    @patch("app.main.agente")
    def test_post_api_chat_erro_processamento(self, mock_agente):
        """POST /api/chat deve tratar erros do agente."""
        mock_agente.enviar_mensagem.side_effect = Exception("Erro de conexão")

        dados = {
            "mensagem": "Teste de erro",
            "conversation_id": None,
        }

        response = client.post("/api/chat", json=dados)

        assert response.status_code == 200
        resultado = response.json()

        assert resultado["status"] == "erro"


class TestIntegracaoCompleta:
    """Testes de integração entre componentes."""

    def test_fluxo_registro_e_consulta(self):
        """Fluxo: registrar boletim -> consultar -> verificar dados."""
        # Registra boletim
        dados_registro = {
            "solicitante": "Carlos Silva",
            "cpf": "33333333333",
            "data_hora": "19/06/2026 15:00",
            "local": "Avenida Principal",
            "descricao": "Roubo de carteira",
        }

        response_registro = client.post("/api/boletins", json=dados_registro)
        assert response_registro.status_code == 200

        boletim_registrado = response_registro.json()
        numero_bo = boletim_registrado["numero_bo"]

        # Consulta o boletim registrado
        response_consulta = client.get(f"/api/boletins/{numero_bo}")
        assert response_consulta.status_code == 200

        boletim_consultado = response_consulta.json()

        # Verifica dados
        assert boletim_consultado["numero_bo"] == numero_bo
        assert boletim_consultado["solicitante"] == "Carlos Silva"
        assert boletim_consultado["cpf"] == "33333333333"
        assert boletim_consultado["tipo"] == "Roubo"

    def test_fluxo_multiplos_registros(self):
        """Fluxo: registrar vários boletins -> listar -> verificar."""
        boletins_inserir = [
            {
                "solicitante": f"Pessoa {i}",
                "cpf": f"{10000000000+i}",
                "data_hora": "19/06/2026 16:00",
                "local": f"Rua {i}",
                "descricao": f"Ocorrência {i}",
            }
            for i in range(3)
        ]

        # Registra todos
        numeros_bo_registrados = []
        for dados in boletins_inserir:
            response = client.post("/api/boletins", json=dados)
            assert response.status_code == 200
            numeros_bo_registrados.append(response.json()["numero_bo"])

        # Lista todos
        response_lista = client.get("/api/boletins")
        assert response_lista.status_code == 200

        boletins_listados = response_lista.json()

        # Verifica que todos foram saltos
        numeros_listados = [bo["numero_bo"] for bo in boletins_listados]
        for numero in numeros_bo_registrados:
            assert numero in numeros_listados


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
