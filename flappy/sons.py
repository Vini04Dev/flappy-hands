"""Sons curtos gerados na hora, sem arquivos de áudio."""

import numpy as np
import pygame

TAXA = 44100
# nome: (frequência inicial, final, duração em segundos, volume, chiado de 0 a 1)
RECEITAS = {
    "asas": (420, 640, 0.09, 0.18, 0.15),
    "energia": (620, 930, 0.12, 0.16, 0),
    "dinheiro": (990, 1320, 0.12, 0.16, 0),
    "vida": (300, 760, 0.4, 0.26, 0.1),
    "compra": (700, 1400, 0.25, 0.22, 0),
    "nega": (200, 150, 0.15, 0.2, 0.2),
    "ponto": (660, 880, 0.14, 0.18, 0),
    "investida": (300, 900, 0.22, 0.2, 0.5),
    "turbo": (180, 1200, 0.5, 0.3, 0.35),
    "destruiu": (260, 50, 0.35, 0.36, 0.85),
    "quebrou": (220, 70, 0.25, 0.32, 0.8),
    "fim": (420, 90, 0.45, 0.3, 0.25),
}


class Sons:
    """Toca pelo nome do evento. Sem saída de áudio, fica quieto."""

    def __init__(self):
        self.mudo = False
        try:
            pygame.mixer.init(TAXA, -16, 2, 512)
            self._sons = {nome: self._criar(*receita) for nome, receita in RECEITAS.items()}
        except pygame.error:
            self._sons = {}

    @staticmethod
    def _criar(de, ate, duracao, volume, chiado):
        n = int(TAXA * duracao)
        onda = np.sin(2 * np.pi * np.cumsum(np.linspace(de, ate, n)) / TAXA)
        ruido = np.random.default_rng(1).uniform(-1, 1, n)
        final = (onda * (1 - chiado) + ruido * chiado) * np.linspace(1, 0, n) ** 1.5 * volume
        mono = (final * 32767).astype(np.int16)
        return pygame.sndarray.make_sound(np.repeat(mono[:, None], 2, axis=1))

    def tocar(self, nome):
        if not self.mudo and nome in self._sons:
            self._sons[nome].play()
