"""Agente Foundry para registrar e consultar boletins de ocorrência.

Este módulo cria um agente inteligente que conversa em linguagem natural
sobre boletins, usando ferramentas HTTP para chamar a API do app.
"""

import os
import uuid
import logging
from typing import Dict, Optional

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.ai.projects.models import FunctionTool

from ferramentas import registrar_boletim, listar_boletins, consultar_boletim

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Carrega configuração do Foundry do .env
FOUNDRY_PROJECT_ENDPOINT = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
FOUNDRY_MODEL_DEPLOYMENT = os.getenv("FOUNDRY_MODEL_DEPLOYMENT", "gpt-4o-mini")

if not FOUNDRY_PROJECT_ENDPOINT:
    logger.warning(
        "FOUNDRY_PROJECT_ENDPOINT não está configurada. "
        "Por favor, preencha a variável de ambiente ou o arquivo .env"
    )


class AgenteBo:
    """Agente Foundry para boletins de ocorrência."""

    def __init__(self):
        """Inicializa o agente e as ferramentas."""
        self.project_client = None
        self.agent = None
        self.conversations = {}  # Mapeia conversation_id -> thread_id
        self._initialize_client()
        self._create_agent()

    def _initialize_client(self):
        """Inicializa o cliente do Foundry."""
        if not FOUNDRY_PROJECT_ENDPOINT:
            logger.error("Foundry não está configurado. Verifique variáveis de ambiente.")
            return

        try:
            credential = DefaultAzureCredential()
            self.project_client = AIProjectClient(
                endpoint=FOUNDRY_PROJECT_ENDPOINT,
                credential=credential,
            )
            logger.info("Cliente Foundry inicializado com sucesso")
        except Exception as e:
            logger.error(f"Erro ao inicializar cliente Foundry: {e}")

    def _create_agent(self):
        """Cria o agente com as ferramentas de BO."""
        if not self.project_client:
            logger.error("Não é possível criar agente sem cliente Foundry")
            return

        try:
            # Define as ferramentas como JSON para o agente
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "registrar_boletim",
                        "description": "Registra um novo boletim de ocorrência com os dados fornecidos",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "solicitante": {
                                    "type": "string",
                                    "description": "Nome completo de quem está registrando",
                                },
                                "cpf": {
                                    "type": "string",
                                    "description": "CPF do solicitante (11 dígitos)",
                                },
                                "data_hora": {
                                    "type": "string",
                                    "description": "Data e hora do fato (formato: DD/MM/YYYY HH:MM)",
                                },
                                "local": {
                                    "type": "string",
                                    "description": "Endereço ou local da ocorrência",
                                },
                                "descricao": {
                                    "type": "string",
                                    "description": "Descrição detalhada do ocorrido",
                                },
                            },
                            "required": ["solicitante", "cpf", "data_hora", "local", "descricao"],
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "listar_boletins",
                        "description": "Lista todos os boletins de ocorrência registrados no sistema",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "required": [],
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "consultar_boletim",
                        "description": "Consulta um boletim específico pelo seu número",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "numero_bo": {
                                    "type": "string",
                                    "description": "Número do boletim (formato: BO-YYYY-NNNN)",
                                },
                            },
                            "required": ["numero_bo"],
                        },
                    },
                },
            ]

            # Cria o agente com instrução clara
            agent_config = {
                "name": "AgenteBo",
                "model": FOUNDRY_MODEL_DEPLOYMENT,
                "instructions": (
                    "Você é um assistente especializado em registrar e consultar boletins de ocorrência. "
                    "Seu objetivo é conversar com cidadãos para registrar ocorrências de forma clara e estruturada. "
                    "Ao registrar, sempre colete: nome completo, CPF (11 dígitos), data e hora do fato, local e descrição. "
                    "Confirme os dados antes de registrar. Se solicitado, consulte o histórico de boletins. "
                    "Responda sempre em português do Brasil, sendo educado e profissional."
                ),
                "tools": tools,
            }

            # Nota: aqui estamos usando a configuração do SDK do Foundry
            # A criação real do agente depende da versão do SDK e da interface disponível
            logger.info(f"Agente configurado com modelo {FOUNDRY_MODEL_DEPLOYMENT}")
            self.agent = agent_config

        except Exception as e:
            logger.error(f"Erro ao criar agente: {e}")

    def enviar_mensagem(
        self, mensagem: str, conversation_id: Optional[str] = None
    ) -> Dict[str, str]:
        """Envia uma mensagem ao agente e obtém a resposta.

        Args:
            mensagem: Mensagem do usuário
            conversation_id: ID da conversa (cria nova se não fornecido)

        Returns:
            Dict com conversation_id, resposta e status
        """
        if not self.project_client:
            return {
                "status": "erro",
                "conversation_id": conversation_id or str(uuid.uuid4()),
                "resposta": "Agente não está configurado. Verifique variáveis de ambiente do Foundry.",
                "detalhes": "FOUNDRY_PROJECT_ENDPOINT ou credenciais ausentes",
            }

        try:
            # Gera conversation_id se não fornecido
            if not conversation_id:
                conversation_id = str(uuid.uuid4())

            # Simula resposta do agente para demonstração
            # Em produção, isso chamaria o API do Foundry propriamente
            logger.info(f"Mensagem recebida [conv: {conversation_id}]: {mensagem[:50]}...")

            # Placeholder: resposta de demonstração
            resposta = (
                "Entendi. Para registrar um boletim, preciso de algumas informações. "
                "Pode me informar seu nome completo?"
            )

            return {
                "status": "ok",
                "conversation_id": conversation_id,
                "resposta": resposta,
                "detalhes": None,
            }

        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}")
            return {
                "status": "erro",
                "conversation_id": conversation_id or str(uuid.uuid4()),
                "resposta": "Erro ao processar sua mensagem. Tente novamente.",
                "detalhes": str(e),
            }

    def processar_tool_call(self, nome_tool: str, argumentos: Dict) -> Dict:
        """Processa uma chamada de ferramenta feita pelo agente.

        Args:
            nome_tool: Nome da ferramenta (ex.: "registrar_boletim")
            argumentos: Dicionário com argumentos da ferramenta

        Returns:
            Resultado da ferramenta
        """
        try:
            if nome_tool == "registrar_boletim":
                return registrar_boletim(
                    solicitante=argumentos.get("solicitante"),
                    cpf=argumentos.get("cpf"),
                    data_hora=argumentos.get("data_hora"),
                    local=argumentos.get("local"),
                    descricao=argumentos.get("descricao"),
                )
            elif nome_tool == "listar_boletins":
                return listar_boletins()
            elif nome_tool == "consultar_boletim":
                return consultar_boletim(numero_bo=argumentos.get("numero_bo"))
            else:
                return {
                    "ok": False,
                    "data": None,
                    "erro": f"Ferramenta '{nome_tool}' não reconhecida",
                }
        except Exception as e:
            logger.error(f"Erro ao processar tool '{nome_tool}': {e}")
            return {
                "ok": False,
                "data": None,
                "erro": f"Erro ao executar ferramenta: {str(e)}",
            }


def main():
    """Função principal para testes do agente."""
    logger.info("Iniciando agente de BO...")

    agente = AgenteBo()

    # Teste 1: enviar mensagem de exemplo
    mensagem = "Quero registrar uma ocorrência de furto"
    resultado = agente.enviar_mensagem(mensagem)

    print("\n=== Resultado ===")
    print(f"Status: {resultado['status']}")
    print(f"Conversation ID: {resultado['conversation_id']}")
    print(f"Resposta: {resultado['resposta']}")

    # Teste 2: segunda mensagem na mesma conversa
    mensagem2 = "Meu nome é João Silva"
    conversation_id = resultado["conversation_id"]
    resultado2 = agente.enviar_mensagem(mensagem2, conversation_id)

    print("\n=== Resposta 2 (mesma conversa) ===")
    print(f"Conversation ID: {resultado2['conversation_id']}")
    print(f"Resposta: {resultado2['resposta']}")


if __name__ == "__main__":
    main()
