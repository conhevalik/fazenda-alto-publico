"""Cadastro e regras do histórico de safra, independentes da interface e do banco."""
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class TalhaoCadastrado:
    codigo: str
    nome: str
    area_ha: Decimal


@dataclass(frozen=True)
class CicloSafra:
    id: int
    cultura: str
    plantio: date
    encerramento: date | None = None


def nome_valido(valor, campo):
    nome = valor.strip()
    if not nome or len(nome) > 100 or not nome.isprintable():
        raise ValueError(f"Informe {campo} com até 100 caracteres.")
    return nome


def area_valida(valor):
    try:
        if not re.fullmatch(r"[0-9]{1,6}([.,][0-9]{1,2})?", valor.strip()):
            raise ValueError
        area = Decimal(valor.strip().replace(",", "."))
        if area <= 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("Informe uma área positiva em hectares, com até duas casas decimais.") from None
    return area


def data_valida(valor):
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", valor):
            raise ValueError
        dia = date.fromisoformat(valor)
        if dia.year < 1000:
            raise ValueError
        return dia
    except ValueError:
        raise ValueError("Informe uma data válida.") from None


def validar_abertura(ultimo, plantio):
    if ultimo is None:
        return
    if ultimo.encerramento is None:
        raise ValueError("Encerre o ciclo atual antes de abrir outro neste talhão.")
    if plantio < ultimo.encerramento:
        raise ValueError("O novo plantio não pode anteceder o encerramento do último ciclo.")


def validar_encerramento(ultimo, ciclo_id, encerramento):
    if ultimo is None or str(ultimo.id) != ciclo_id or ultimo.encerramento is not None:
        raise ValueError("Esse ciclo não está mais aberto. Recarregue a tela e confira o histórico.")
    if encerramento < ultimo.plantio:
        raise ValueError("O encerramento não pode anteceder o plantio.")
