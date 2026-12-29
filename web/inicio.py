"""Abre o jogo no navegador, sem câmera. Quem chama cada quadro é o `jogar.js`."""

import sys
from pathlib import Path

import janela
from js import localStorage

sys.modules["flappy.janela"] = janela  # a do computador depende de uma parte do SDL que não existe aqui

from flappy.jogo import Jogo  # noqa: E402

CHAVE = "flappy-hands"
PASTA = Path("/progresso")


class JogoWeb(Jogo):
    """O progresso fica no navegador, em `localStorage`."""

    def __init__(self):
        PASTA.mkdir(exist_ok=True)
        self._guardado = localStorage.getItem(CHAVE) or ""
        (PASTA / "progresso.json").write_text(self._guardado, encoding="utf-8")
        super().__init__(pasta=PASTA)

    def quadro(self, dt):
        super().quadro(min(0.05, dt))
        texto = self.arquivo.read_text(encoding="utf-8")
        if texto != self._guardado:
            self._guardado = texto
            localStorage.setItem(CHAVE, texto)

    def redimensionar(self):
        self.janela.arrumar()
        self.mundo.largura = self.largura

    def pausar(self):
        """A aba saiu da frente."""
        if self.estado == "voando":
            self.apertar("pausa")


jogo = JogoWeb()
