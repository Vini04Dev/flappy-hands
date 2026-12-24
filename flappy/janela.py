"""A janela: preenche qualquer formato de tela, com o jogo de um lado e a câmera do outro."""

import os

import pygame
from pygame._sdl2.video import Renderer, Texture

from .mundo import ALTURA

LATERAL = (640, 800)  # tamanho em que a lateral é desenhada, antes de ampliar
MENOR_JOGO = 600  # abaixo disso as telas não cabem, então o jogo encolhe


class Janela:
    """`jogo` e `lateral` são as superfícies de desenho. `mostrar` amplia as duas até preencher a janela."""

    def __init__(self, com_lateral):
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")  # nítido com a tela em 125% ou 150%
        pygame.init()
        self.com_lateral = com_lateral
        self.janela = pygame.Window("Flappy Hands", (1280, 720), resizable=True)
        self.janela.minimum_size = (640, 400)
        self.janela.maximize()
        self.saida = Renderer(self.janela, vsync=True)
        self.lateral = pygame.Surface(LATERAL, pygame.SRCALPHA) if com_lateral else None
        self.cheia = False
        self.arrumar()

    def arrumar(self):
        """Refaz a divisão da janela. A altura do jogo é fixa; a largura é a que sobrar."""
        largura, altura = self.janela.size
        lado = min(altura * LATERAL[0] / LATERAL[1], largura * 0.42) if self.com_lateral else 0
        self.escala = min(altura / ALTURA, (largura - lado) / MENOR_JOGO)
        tamanho = (round((largura - lado) / self.escala), ALTURA)
        self.jogo = pygame.Surface(tamanho, pygame.SRCALPHA)
        alto = ALTURA * self.escala
        self.area_jogo = pygame.Rect(0, round((altura - alto) / 2), round(largura - lado), round(alto))
        alto = lado * LATERAL[1] / LATERAL[0]
        self.area_lateral = pygame.Rect(self.area_jogo.right, round((altura - alto) / 2), round(lado), round(alto))
        self._imagem_jogo = Texture(self.saida, tamanho, streaming=True)
        self.lateral_nova = True
        self._imagem_lateral = Texture(self.saida, LATERAL, streaming=True) if self.com_lateral else None

    def alternar_cheia(self):
        self.cheia = not self.cheia
        if self.cheia:
            self.janela.set_fullscreen(True)
        else:
            self.janela.set_windowed()

    def no_jogo(self, posicao):
        """Do mouse, em pixels da janela, para as medidas do jogo."""
        return ((posicao[0] - self.area_jogo.x) / self.escala, (posicao[1] - self.area_jogo.y) / self.escala)

    def mostrar(self):
        self.saida.draw_color = (222, 216, 149, 255)  # se sobrar um canto, é da cor da areia
        self.saida.clear()
        self._imagem_jogo.update(self.jogo)
        self._imagem_jogo.draw(dstrect=self.area_jogo)
        if self.com_lateral:
            if self.lateral_nova:
                self._imagem_lateral.update(self.lateral)
                self.lateral_nova = False
            self._imagem_lateral.draw(dstrect=self.area_lateral)
        self.saida.present()
