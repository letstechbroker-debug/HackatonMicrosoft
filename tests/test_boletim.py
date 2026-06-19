"""Testes do sistema de Boletim de Ocorrência.

Usa pytest para validar:
- Classificação automática de tipos de ocorrência
- Geração de números de BO
- Validação de CPF
- Persistência e carregamento de dados
"""

import pytest
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

# Importa as funções e modelos a testar
from app.models import Ocorrencia, BoletimOcorrencia
from app.classificacao import classificar_tipo, gerar_numero_bo, montar_boletim
from app.repositorio import (
    carregar_boletins,
    buscar_por_numero,
    contar_boletins,
    salvar_boletim,
)


class TestClassificacao:
    """Testes do módulo de classificação de ocorrências."""

    def test_classificar_furto(self):
        """Deve classificar como Furto quando descrição contém palavras-chave."""
        descricao = "Roubaram meu celular enquanto dormia na rua"
        tipo = classificar_tipo(descricao)
        assert tipo == "Furto"

    def test_classificar_roubo(self):
        """Deve classificar como Roubo quando há violência."""
        descricao = "Fui assaltado na rua com arma. Levaram carteira e telefone"
        tipo = classificar_tipo(descricao)
        assert tipo == "Roubo"

    def test_classificar_acidente(self):
        """Deve classificar como Acidente de trânsito."""
        descricao = "Colisão entre dois carros na Avenida Paulista"
        tipo = classificar_tipo(descricao)
        assert tipo == "Acidente"

    def test_classificar_desaparecimento(self):
        """Deve classificar como Desaparecimento de pessoa."""
        descricao = "Criança desaparecida desde ontem na região da Lapa"
        tipo = classificar_tipo(descricao)
        assert tipo == "Desaparecimento"

    def test_classificar_padrao_default(self):
        """Deve retornar 'Outros' para descrição sem palavras-chave."""
        descricao = "Coisa estanha acontecendo no bairro"
        tipo = classificar_tipo(descricao)
        assert tipo == "Outros"

    def test_classificar_case_insensitive(self):
        """Classificação deve ser case-insensitive."""
        descricoes = [
            "FURTO de bicicleta",
            "Furto de bicicleta",
            "furto de bicicleta",
        ]
        for desc in descricoes:
            tipo = classificar_tipo(desc)
            assert tipo == "Furto"


class TestGeracaoNumeroBO:
    """Testes da geração de números de BO."""

    def test_gerar_numero_bo_primeiro(self):
        """Primeiro BO deve ser BO-YYYY-0001."""
        numero = gerar_numero_bo(0)
        assert numero.startswith("BO-")
        assert numero.endswith("-0001")

    def test_gerar_numero_bo_sequencial(self):
        """Números devem ser incrementados."""
        n1 = gerar_numero_bo(0)
        n2 = gerar_numero_bo(1)
        n3 = gerar_numero_bo(99)

        assert n1.endswith("-0001")
        assert n2.endswith("-0002")
        assert n3.endswith("-0100")

    def test_gerar_numero_bo_format(self):
        """Formato deve ser BO-YYYY-NNNN com 4 dígitos zero-padded."""
        numero = gerar_numero_bo(5)
        partes = numero.split("-")

        assert len(partes) == 3
        assert partes[0] == "BO"
        assert len(partes[1]) == 4 and partes[1].isdigit()  # Ano
        assert len(partes[2]) == 4 and partes[2].isdigit()  # Número


class TestValidacaoCPF:
    """Testes de validação de CPF."""

    def test_cpf_valido_11_digitos(self):
        """CPF com 11 dígitos deve ser aceito."""
        ocorrencia = Ocorrencia(
            solicitante="João Silva",
            cpf="12345678901",
            data_hora="19/06/2026 10:00",
            local="Rua A",
            descricao="Furto",
        )
        assert ocorrencia.cpf == "12345678901"

    def test_cpf_com_formatacao(self):
        """CPF formatado (XXX.XXX.XXX-XX) deve ser aceito."""
        ocorrencia = Ocorrencia(
            solicitante="Maria Santos",
            cpf="123.456.789-01",
            data_hora="19/06/2026 10:00",
            local="Rua B",
            descricao="Roubo",
        )
        # Após processamento, deve ter 11 dígitos
        assert len(ocorrencia.cpf) == 11
        assert ocorrencia.cpf == "12345678901"

    def test_cpf_invalido_poucos_digitos(self):
        """CPF com menos de 11 dígitos deve falhar."""
        with pytest.raises(ValueError):
            Ocorrencia(
                solicitante="Pedro Costa",
                cpf="1234567890",  # Apenas 10 dígitos
                data_hora="19/06/2026 10:00",
                local="Rua C",
                descricao="Acidente",
            )

    def test_cpf_invalido_muitos_digitos(self):
        """CPF com mais de 11 dígitos deve falhar."""
        with pytest.raises(ValueError):
            Ocorrencia(
                solicitante="Ana Paula",
                cpf="123456789012",  # 12 dígitos
                data_hora="19/06/2026 10:00",
                local="Rua D",
                descricao="Desaparecimento",
            )

    def test_cpf_apenas_letras(self):
        """CPF apenas com letras deve falhar."""
        with pytest.raises(ValueError):
            Ocorrencia(
                solicitante="Carlos",
                cpf="abcdefghijk",
                data_hora="19/06/2026 10:00",
                local="Rua E",
                descricao="Outros",
            )


class TestMontarBoletim:
    """Testes da montagem completa do boletim."""

    def test_montar_boletim_estrutura(self):
        """Boletim montado deve ter todos os campos necessários."""
        ocorrencia = Ocorrencia(
            solicitante="João Silva",
            cpf="12345678901",
            data_hora="19/06/2026 10:00",
            local="Avenida Paulista",
            descricao="Furto de celular na rua",
        )

        boletim = montar_boletim(ocorrencia, 0)

        assert boletim.numero_bo is not None
        assert boletim.solicitante == "João Silva"
        assert boletim.cpf == "12345678901"
        assert boletim.data_hora == "19/06/2026 10:00"
        assert boletim.local == "Avenida Paulista"
        assert boletim.descricao == "Furto de celular na rua"
        assert boletim.tipo == "Furto"
        assert boletim.data_registro is not None

    def test_montar_boletim_tipo_classificado(self):
        """Tipo deve ser classificado automaticamente."""
        ocorrencia = Ocorrencia(
            solicitante="Maria",
            cpf="11111111111",
            data_hora="19/06/2026 15:30",
            local="Centro da cidade",
            descricao="Colisão entre três veículos no trânsito",
        )

        boletim = montar_boletim(ocorrencia, 0)

        assert boletim.tipo == "Acidente"

    def test_montar_boletim_numero_incremental(self):
        """Números de BO devem ser diferentes para múltiplos boletins."""
        occ1 = Ocorrencia(
            solicitante="A", cpf="11111111111", data_hora="19/06/2026 10:00",
            local="L1", descricao="D1"
        )
        occ2 = Ocorrencia(
            solicitante="B", cpf="22222222222", data_hora="19/06/2026 11:00",
            local="L2", descricao="D2"
        )

        bo1 = montar_boletim(occ1, 0)
        bo2 = montar_boletim(occ2, 1)

        assert bo1.numero_bo != bo2.numero_bo
        assert bo1.numero_bo.endswith("-0001")
        assert bo2.numero_bo.endswith("-0002")


class TestRepositorio:
    """Testes do módulo de persistência."""

    @patch("app.repositorio.BOLETINS_FILE")
    def test_carregar_boletins_arquivo_vazio(self, mock_file):
        """Deve retornar lista vazia se arquivo não existe."""
        mock_file.exists.return_value = False

        boletins = carregar_boletins()

        assert boletins == []

    @patch("app.repositorio.BOLETINS_FILE")
    def test_carregar_boletins_arquivo_corrompido(self, mock_file):
        """Deve retornar lista vazia se JSON está corrompido."""
        mock_file.exists.return_value = True
        mock_file.read_text.return_value = "{json inválido"

        boletins = carregar_boletins()

        assert boletins == []

    @patch("app.repositorio.BOLETINS_FILE")
    def test_carregar_boletins_compatibilidade_legada(self, mock_file):
        """Boletins legados sem CPF devem ter CPF = 'N/A'."""
        boletim_legado = {
            "numero_bo": "BO-2026-0001",
            "solicitante": "Pessoa Antiga",
            "data_hora": "01/01/2026 09:00",
            "local": "Local",
            "tipo": "Furto",
            "descricao": "Descrição",
            "data_registro": "01/01/2026 09:15",
        }

        mock_file.exists.return_value = True
        mock_file.read_text.return_value = json.dumps([boletim_legado])

        boletins = carregar_boletins()

        assert len(boletins) == 1
        assert boletins[0].get("cpf") == "N/A"


class TestIntegracaoFormulario:
    """Testes de integração com o formulário."""

    def test_fluxo_completo_registro(self):
        """Fluxo: receber dados -> validar -> montar -> salvar."""
        # Simula dados do formulário
        dados_formulario = {
            "solicitante": "João Silva",
            "cpf": "12345678901",
            "data_hora": "19/06/2026 14:30",
            "local": "Rua das Flores, 123",
            "descricao": "Furto de bicicleta no pátio da casa",
        }

        # Cria ocorrência
        ocorrencia = Ocorrencia(**dados_formulario)

        # Monta boletim
        boletim = montar_boletim(ocorrencia, 0)

        # Valida estrutura
        assert boletim.numero_bo is not None
        assert boletim.solicitante == dados_formulario["solicitante"]
        assert boletim.cpf == dados_formulario["cpf"]
        assert boletim.tipo == "Furto"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
