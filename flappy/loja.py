"""O que fica entre as partidas: dinheiro, recorde, habilidades e vidas extras."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

NIVEL_MAXIMO = 3
VIDAS_MAXIMO = 3
PRECO_VIDA = 25


@dataclass(frozen=True)
class Habilidade:
    nome: str
    descricao: str
    precos: tuple[int, int, int]
    precisa: str | None = None  # a habilidade de cima, no mesmo ramo


HABILIDADES = {
    "ima": Habilidade("Ímã", "Puxa as moedas de mais longe", (15, 40, 80)),
    "tanque": Habilidade("Tanque", "Começa com mais energia", (15, 40, 80)),
    "planador": Habilidade("Planador", "Planar gasta menos energia", (15, 40, 80)),
    "fortuna": Habilidade("Fortuna", "Cada moeda amarela vale mais", (50, 110, 200), "ima"),
    "turbo": Habilidade("Turbo", "O turbo quebra um cano a mais", (50, 110, 200), "tanque"),
    "folga": Habilidade("Folga", "Deixa o vão dos canos maior", (50, 110, 200), "planador"),
}


def _entre(valor, maximo):
    return min(maximo, max(0, int(valor)))


@dataclass
class Progresso:
    """Guardado em disco a cada compra e no fim de cada partida."""

    dinheiro: int = 0
    recorde: int = 0
    vidas: int = 0
    niveis: dict[str, int] = field(default_factory=dict)

    def preco(self, item):
        """Quanto custa o próximo nível, ou None se já está no máximo."""
        if item == "vida":
            return PRECO_VIDA if self.vidas < VIDAS_MAXIMO else None
        nivel = self.niveis.get(item, 0)
        return HABILIDADES[item].precos[nivel] if nivel < NIVEL_MAXIMO else None

    def liberada(self, item):
        """A segunda habilidade do ramo só abre depois da primeira."""
        precisa = None if item == "vida" else HABILIDADES[item].precisa
        return not precisa or self.niveis.get(precisa, 0) > 0

    def comprar(self, item):
        """Compra um nível, se der. Devolve se comprou."""
        preco = self.preco(item)
        if preco is None or preco > self.dinheiro or not self.liberada(item):
            return False
        self.dinheiro -= preco
        if item == "vida":
            self.vidas += 1
        else:
            self.niveis[item] = self.niveis.get(item, 0) + 1
        return True

    # ---------- Disco ----------

    @classmethod
    def abrir(cls, arquivo):
        """Lê o que foi guardado. Arquivo ausente ou estragado vira um progresso novo."""
        try:
            dados = json.loads(Path(arquivo).read_text(encoding="utf-8"))
            niveis = {h: _entre(dados.get("niveis", {}).get(h, 0), NIVEL_MAXIMO) for h in HABILIDADES}
            dinheiro, recorde = (_entre(dados.get(nome, 0), 10**9) for nome in ("dinheiro", "recorde"))
            return cls(dinheiro, recorde, _entre(dados.get("vidas", 0), VIDAS_MAXIMO), niveis)
        except (OSError, ValueError, TypeError, AttributeError):
            return cls()

    def guardar(self, arquivo):
        try:
            Path(arquivo).write_text(json.dumps(asdict(self)), encoding="utf-8")
        except OSError:
            pass  # sem permissão para gravar, vale só nesta sessão
