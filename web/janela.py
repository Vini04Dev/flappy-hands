"""A janela do jogo no navegador: um canvas na altura do jogo, que o CSS amplia até preencher a página."""

import pygame
from js import window as pagina  # só existe dentro do navegador

from flappy.mundo import ALTURA

MENOR_JOGO = 600  # abaixo disso as telas não cabem


class Janela:
    """Mesmos nomes da janela do computador, para o jogo não notar a diferença."""

    def __init__(self, com_lateral=False):
        pygame.init()
        self.arrumar()

    def arrumar(self):
        largura = max(MENOR_JOGO, round(ALTURA * pagina.innerWidth / pagina.innerHeight))
        self.jogo = pygame.display.set_mode((largura, ALTURA))

    def alternar_cheia(self):
        """O F11 já é do navegador."""

    def no_jogo(self, posicao):
        return posicao

    def mostrar(self):
        pygame.display.flip()
