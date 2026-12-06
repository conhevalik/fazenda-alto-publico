"""Entidades e regras do app, sem HTTP, banco de dados ou maquete."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Insumo:
    codigo: str
    nome: str
    unidade: str
    saldo: Decimal
    minimo: Decimal

    @property
    def baixo(self):
        return self.saldo <= self.minimo


@dataclass(frozen=True)
class Talhao:
    codigo: str
    area_ha: Decimal
    cultura_atual: str
    solo_revisado: bool


@dataclass(frozen=True)
class Candidato:
    talhao: str
    cultura: str
    janela: bool | None
    agua: bool | None
    rotacao: bool | None


@dataclass(frozen=True)
class Avaliacao:
    candidato: Candidato
    estado: str
    motivos: tuple


class PlanejadorSafra:
    """Faz triagem explicável; não gera prescrição agronômica."""

    def avaliar(self, talhao, candidato):
        if candidato.talhao != talhao.codigo:
            raise ValueError("A opção não pertence ao talhão.")
        criterios = (
            ("Janela de plantio", candidato.janela),
            ("Disponibilidade de água", candidato.agua),
            ("Rotação e histórico", candidato.rotacao),
            ("Revisão do solo", None if not talhao.solo_revisado else True),
        )
        restricoes = tuple(nome for nome, valor in criterios if valor is False)
        pendencias = tuple(nome for nome, valor in criterios if valor is None)
        if restricoes:
            motivos = tuple("Restrição: " + n for n in restricoes)
            motivos += tuple("A confirmar: " + n for n in pendencias)
            return Avaliacao(candidato, "Com restrição", motivos)
        if pendencias:
            return Avaliacao(candidato, "Dados pendentes", pendencias)
        return Avaliacao(candidato, "Para revisão técnica",
                         ("Critérios do cenário preenchidos. Não é indicação de plantio.",))


def quantidade_de_movimento(texto):
    try:
        q = Decimal(texto.strip().replace(",", "."))
        if not q.is_finite() or not 0 < q <= 1_000_000 or q != q.quantize(Decimal("0.001")):
            raise ValueError
    except (InvalidOperation, ValueError, AttributeError):
        raise ValueError("Informe uma quantidade positiva com até três casas decimais.") from None
    return q
