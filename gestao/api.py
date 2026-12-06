"""API local de consulta de estoque: python -m gestao.api --modo demo."""
import argparse
import logging
from decimal import Decimal
from typing import Protocol

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

from .dominio import Insumo
from .maquete import RepositorioMaquete
from .repositorios import RepositorioDemo, RepositorioMySQL

log = logging.getLogger(__name__)


class FonteEstoque(Protocol):
    """A API precisa apenas ler; não depende de como o estoque é armazenado."""

    def estoque(self) -> list[Insumo]: ...


class InsumoJSON(BaseModel):
    codigo: str
    nome: str
    unidade: str
    saldo: Decimal
    minimo: Decimal
    repor: bool

    @classmethod
    def do_insumo(cls, insumo: Insumo) -> "InsumoJSON":
        return cls(codigo=insumo.codigo, nome=insumo.nome, unidade=insumo.unidade,
                   saldo=insumo.saldo, minimo=insumo.minimo, repor=insumo.baixo)


def criar_api(repo: FonteEstoque) -> FastAPI:
    api = FastAPI(title="Fazenda Alto | Estoque", version="0.1.0")

    @api.get("/estoque", response_model=list[InsumoJSON], summary="Consultar estoque")
    def consultar_estoque(response: Response) -> list[InsumoJSON]:
        response.headers["Cache-Control"] = "no-store"
        try:
            itens = repo.estoque()
        except Exception as erro:
            # Mantém o motivo técnico fora da resposta, sem registrar senhas ou URLs.
            log.warning("Fonte de estoque indisponível (%s)", type(erro).__name__)
            raise HTTPException(503, "Estoque indisponível. Tente novamente.",
                                headers={"Cache-Control": "no-store"}) from None
        return [InsumoJSON.do_insumo(item) for item in itens]

    return api


def main() -> None:
    import uvicorn

    cli = argparse.ArgumentParser(description="API local de estoque, somente leitura")
    cli.add_argument("--modo", choices=("demo", "mysql", "maquete"), default="demo")
    cli.add_argument("--porta", type=int, default=8002)
    args = cli.parse_args()
    repositorios = {"demo": RepositorioDemo, "mysql": RepositorioMySQL.do_ambiente,
                    "maquete": RepositorioMaquete}
    # Não expor à rede: esta API de estudo não tem autenticação.
    uvicorn.run(criar_api(repositorios[args.modo]()), host="127.0.0.1", port=args.porta)


if __name__ == "__main__":
    main()
