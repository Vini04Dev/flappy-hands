"""O laço do jogo: junta teclado, mouse, câmera, regras, desenho e som."""

import random
import time
from dataclasses import dataclass
from pathlib import Path

import pygame

from .camera import Camera
from .cursor import Cursor
from .desenho import AMARELO, BRANCO, PALHA, VERDE, VERMELHO, Desenho
from .janela import Janela
from .loja import Progresso
from .mundo import CHAO, Comandos, Mundo
from .sons import Sons

PASSO = 1 / 120  # a física anda sempre no mesmo ritmo, qualquer que seja o monitor
ESPERA_CLIQUE = 0.5  # ao trocar de tela, para um gesto não valer nas duas

EFEITOS = {
    "asas": (4, BRANCO),
    "energia": (8, VERDE),
    "dinheiro": (8, AMARELO),
    "investida": (10, BRANCO),
    "quebrou": (26, (196, 128, 66)),
    "turbo": (30, AMARELO),
    "vida": (30, VERMELHO),
    "fim": (16, PALHA),
}
CACOS = ((115, 191, 46), (156, 230, 89), (84, 128, 34), (84, 56, 71))


@dataclass
class Particula:
    x: float
    y: float
    vx: float
    vy: float
    lado: int
    cor: tuple
    vida: float


class Jogo:
    """Cinco telas: inicio, loja, voando, pausa e fim."""

    def __init__(self, camera=None, pasta=None):
        self.janela = Janela(com_lateral=bool(camera))
        self.desenho = Desenho()
        self.sons = Sons()
        self.camera = camera
        self.arquivo = Path(pasta or pygame.system.get_pref_path("Vini04Dev", "FlappyHands")) / "progresso.json"
        self.progresso = Progresso.abrir(self.arquivo)
        self.novo_recorde = False
        self.mundo = Mundo()
        self.estado = "inicio"
        self.tempo = self.no_estado = self.tremor = 0
        self.particulas = []
        self.foco = "jogar"
        self.cursor = Cursor()
        self._sobra = 0
        self._pedido = Comandos()
        self._na_lateral = None  # o que a lateral mostra agora

    @property
    def com_camera(self):
        return bool(self.camera) and self.camera.estado != "ausente"

    @property
    def largura(self):
        return self.janela.jogo.width

    # ---------- Entrada ----------

    def ler_entrada(self, dt):
        """Teclado, mouse e mão viram os mesmos comandos. Devolve None quando é para sair."""
        comandos = Comandos()
        self.desenho.tela = self.janela.jogo
        for evento in pygame.event.get():
            if evento.type in (pygame.QUIT, pygame.WINDOWCLOSE):
                return None
            if evento.type == pygame.WINDOWSIZECHANGED:
                self.janela.arrumar()
                self.desenho.tela = self.janela.jogo
                self.mundo.largura = self.largura
            elif evento.type == pygame.MOUSEMOTION:
                self._apontar(self.janela.no_jogo(evento.pos))
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if self.estado == "voando":
                    comandos.bater = True
                elif self._apontar(self.janela.no_jogo(evento.pos)):
                    self.apertar(self.foco)
            elif evento.type == pygame.KEYDOWN and not self._tecla(evento.key, comandos):
                return None
        comandos.planar = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
        if self.camera:
            self._ler_mao(dt, comandos)
        return comandos

    def _tecla(self, tecla, comandos):
        """Uma tecla apertada. Devolve False quando é para sair."""
        if tecla == pygame.K_ESCAPE:
            if self.estado == "inicio":
                return False
            self.apertar("pausa" if self.estado == "voando" else "inicio")
        elif tecla == pygame.K_F11:
            self.janela.alternar_cheia()
        elif tecla == pygame.K_m:
            self.sons.mudo = not self.sons.mudo
        elif self.estado == "voando":
            comandos.bater |= tecla == pygame.K_SPACE
            comandos.investir |= tecla == pygame.K_x
            if tecla == pygame.K_p:
                self.apertar("pausa")
        elif tecla == pygame.K_p and self.estado == "pausa":
            self.apertar("continuar")
        elif tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.apertar(self.foco)
        elif tecla == pygame.K_r:
            self.apertar("jogar")
        elif tecla == pygame.K_l and self.estado in ("inicio", "fim"):
            self.apertar("loja")
        else:
            self._andar_no_menu(tecla)
        return True

    def _andar_no_menu(self, tecla):
        """As setas levam ao botão mais próximo naquela direção."""
        direcao = {
            pygame.K_LEFT: (-1, 0),
            pygame.K_RIGHT: (1, 0),
            pygame.K_UP: (0, -1),
            pygame.K_DOWN: (0, 1),
        }.get(tecla)
        botoes = self.desenho.botoes(self.estado)
        if not direcao or not botoes:
            return
        if self.foco not in botoes:
            self.foco = next(iter(botoes))
            return
        de = botoes[self.foco].center
        opcoes = []
        for nome, area in botoes.items():
            dx, dy = area.centerx - de[0], area.centery - de[1]
            frente = dx * direcao[0] + dy * direcao[1]
            lado = abs(dx * direcao[1]) + abs(dy * direcao[0])
            if frente > 20 and lado < 2 * frente:
                opcoes.append((frente + 2 * lado, nome))
        if opcoes:
            self.foco = min(opcoes)[1]

    def _apontar(self, posicao):
        """Acende o botão embaixo do cursor. Devolve se há um."""
        for nome, area in self.desenho.botoes(self.estado).items():
            if area.collidepoint(posicao):
                self.foco = nome
                return True
        return False

    def _ler_mao(self, dt, comandos):
        novos, visao = self.camera.comandos(), self.camera.visao
        if self.estado == "voando":
            self.cursor.esconder()
            comandos.bater |= "bater" in novos
            comandos.investir |= "investir" in novos and self.no_estado > ESPERA_CLIQUE
            comandos.planar |= visao.gesto == "aberta"
            return
        # Fora do voo só vale o indicador: os outros gestos são ignorados
        agora = time.perf_counter()
        self.cursor.seguir(visao, self.janela.jogo.size, agora, dt)
        if self.cursor.lugar is None:
            return
        if "clicar" in novos and self.no_estado > ESPERA_CLIQUE:
            if self._apontar(self.cursor.antes_do_clique(agora)):
                self.apertar(self.foco)
        else:
            self._apontar(self.cursor.lugar)

    def apertar(self, botao):
        """O que cada botão faz."""
        if self.estado == "pausa" and botao != "continuar":  # largou a partida: o que ela rendeu fica
            self._guardar_partida()
        if botao == "jogar":
            self.comecar()
        elif botao == "continuar":
            self._mudar("voando")
        elif botao in ("inicio", "loja", "pausa"):
            if botao == "inicio":
                self.mundo, self.particulas = Mundo(largura=self.largura), []
            self._mudar(botao)
        elif self.estado == "loja" and botao:
            comprou = self.progresso.comprar(botao)
            self.sons.tocar("compra" if comprou else "nega")
            if comprou:
                self.progresso.guardar(self.arquivo)

    def comecar(self):
        self.mundo = Mundo(largura=self.largura, niveis=dict(self.progresso.niveis), vidas=self.progresso.vidas)
        self.mundo.vy = -200  # um empurrão, para dar tempo de trocar o gesto
        self.particulas = []
        self._mudar("voando")

    def _mudar(self, estado):
        self.estado, self.no_estado, self._sobra, self._pedido = estado, 0, 0, Comandos()
        self.foco = {"loja": "ima", "pausa": "continuar"}.get(estado, "jogar")

    # ---------- Tempo ----------

    def atualizar(self, dt, comandos):
        self.tempo += dt
        self.no_estado += dt
        if self.estado == "pausa":
            return
        if self.estado == "voando":
            self._sobra += dt
            # Acima de 120 Hz há quadros sem passo: o que foi pedido neles espera o próximo
            self._pedido.bater |= comandos.bater
            self._pedido.investir |= comandos.investir
            self._pedido.planar = comandos.planar
            while self._sobra >= PASSO and self.estado == "voando":
                self._sobra -= PASSO
                self.mundo.passo(PASSO, self._pedido)
                self._pedido.bater = self._pedido.investir = False  # valem para um passo só
                self._reagir()
        self.tremor = max(0, self.tremor - dt)
        for p in self.particulas:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vy += 700 * dt
            p.vida -= dt
        self.particulas = [p for p in self.particulas if p.vida > 0 and p.y < CHAO]

    def _reagir(self):
        """Som, efeitos e fim de jogo, conforme o que aconteceu no passo."""
        for nome, x, y in self.mundo.eventos:
            self.sons.tocar(nome)
            if nome == "destruiu":
                self.tremor = 0.25
                self._despedacar(x)
            elif nome == "vida":
                self.tremor = 0.25
                self.progresso.vidas = self.mundo.vidas
                self.progresso.guardar(self.arquivo)
            quantas, cor = EFEITOS.get(nome, (0, None))
            for _ in range(quantas):
                vx, vy, lado = random.uniform(-160, 80), random.uniform(-200, 60), random.choice((3, 4, 6))
                self.particulas.append(Particula(x, y, vx, vy, lado, cor, random.uniform(0.2, 0.6)))
            if nome == "fim":
                self._terminar()

    def _terminar(self):
        self._guardar_partida()
        self._mudar("fim")

    def _guardar_partida(self):
        self.novo_recorde = self.mundo.pontos > self.progresso.recorde
        self.progresso.recorde = max(self.progresso.recorde, self.mundo.pontos)
        self.progresso.dinheiro += self.mundo.dinheiro
        self.progresso.guardar(self.arquivo)

    def _despedacar(self, x):
        """O cano inteiro vira cacos."""
        for y in range(10, CHAO, 14):
            onde, vx, vy = x + random.uniform(-35, 35), random.uniform(-60, 420), random.uniform(-260, 120)
            self.particulas.append(Particula(onde, y, vx, vy, random.choice((6, 9, 12)), random.choice(CACOS), 0.9))

    # ---------- Tela ----------

    def desenhar(self):
        self.desenho.tela = self.janela.jogo
        self.desenho.mundo(self.mundo, 0 if self.estado in ("fim", "pausa") else self.tempo)
        self.desenho.particulas(self.particulas)
        if self.tremor:
            self.desenho.tremer(self.tremor * 30)
        self.desenho.energia(self.mundo, self.tempo)
        if self.estado == "inicio":
            self.desenho.inicio(self.progresso, self.com_camera, self.foco)
        elif self.estado == "loja":
            self.desenho.loja(self.progresso, self.foco)
        elif self.estado == "voando":
            self.desenho.placar(self.mundo)
        elif self.estado == "pausa":
            self.desenho.pausa(self.foco)
        else:
            self.desenho.fim(self.mundo, self.progresso, self.novo_recorde, self.foco)
        if self.cursor.lugar and self.estado != "voando":
            self.desenho.cursor(self.cursor.lugar, self.camera.visao.dedo_abaixado)
        if self.camera:
            self._desenhar_lateral()

    def _desenhar_lateral(self):
        """Só redesenha com imagem nova da câmera: repetir a mesma roubaria tempo da leitura da mão."""
        visao, resto = self.camera.visao, (self.camera.estado, self.mundo.turbo_pronto, self.estado != "voando")
        if self._na_lateral and self._na_lateral[0] is visao and self._na_lateral[1] == resto:
            return
        self._na_lateral = (visao, resto)
        self.desenho.lateral(self.janela.lateral, self.camera, *resto[1:])
        self.janela.lateral_nova = True

    def quadro(self, dt):
        """Um quadro inteiro. Devolve False quando é para sair."""
        comandos = self.ler_entrada(dt)
        if comandos is None:
            return False
        self.atualizar(dt, comandos)
        self.desenhar()
        self.janela.mostrar()
        return True

    def rodar(self):
        antes = time.perf_counter()
        relogio = pygame.time.Clock()
        continuar = True
        try:
            while continuar:
                relogio.tick(120)
                agora = time.perf_counter()
                dt, antes = min(0.05, agora - antes), agora
                continuar = self.quadro(dt)
        finally:
            if self.estado in ("voando", "pausa"):  # fechou no meio: o que já ganhou não se perde
                self._guardar_partida()
            if self.camera:
                self.camera.fechar()
            pygame.quit()


def principal():
    import argparse

    opcoes = argparse.ArgumentParser(prog="flappy", description="Flappy Bird controlado pela mão.")
    opcoes.add_argument("--camera", type=int, default=0, help="número da webcam (padrão: 0)")
    opcoes.add_argument("--teclado", action="store_true", help="joga sem ligar a câmera")
    escolhas = opcoes.parse_args()
    Jogo(None if escolhas.teclado else Camera(escolhas.camera)).rodar()
