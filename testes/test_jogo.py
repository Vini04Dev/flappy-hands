"""O que cada gesto da mão faz em cada tela, com o jogo inteiro rodando sem janela nem som."""

import os
import tempfile
import unittest

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from flappy.camera import Visao
from flappy.jogo import Jogo
from flappy.mundo import Comandos


class CameraFalsa:
    estado = "pronta"

    def __init__(self):
        self.visao, self.novos = Visao(), set()

    def comandos(self):
        novos, self.novos = self.novos, set()
        return novos

    def fechar(self):
        pass


class Telas(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.camera = CameraFalsa()
        self.jogo = Jogo(self.camera, self.pasta.name)
        self.passar(1)

    def tearDown(self):
        pygame.quit()
        self.pasta.cleanup()

    def passar(self, segundos, **visao):
        self.camera.visao = Visao(**visao)
        for _ in range(int(segundos * 60)):
            self.jogo.atualizar(1 / 60, self.jogo.ler_entrada(1 / 60))
            self.jogo.desenhar()

    def apontar(self, botao):
        self.jogo.cursor.esconder()
        self.jogo.cursor._certo = self.jogo.desenho.botoes(self.jogo.estado)[botao].center
        self.passar(0.6, mao=(320, 240))

    def clicar(self, botao):
        self.apontar(botao)
        self.camera.novos = {"clicar"}
        self.jogo.ler_entrada(1 / 60)

    def test_nos_menus_so_o_clique_vale(self):
        for estado in ("inicio", "loja", "fim", "pausa"):
            self.jogo._mudar(estado)
            self.apontar("jogar" if estado != "pausa" else "continuar")
            for gesto in ("pinca", "aberta", "punho"):
                self.camera.novos = {"bater", "investir"}
                self.passar(0.5, gesto=gesto, mao=(320, 240))
                self.assertEqual(self.jogo.estado, estado)

    def test_o_clique_anda_por_todas_as_telas(self):
        for botao, estado in (("loja", "loja"), ("inicio", "inicio"), ("jogar", "voando")):
            self.clicar(botao)
            self.assertEqual(self.jogo.estado, estado)
        self.jogo.apertar("pausa")
        self.clicar("continuar")
        self.assertEqual(self.jogo.estado, "voando")

    def test_recomecar_na_pausa_guarda_o_que_a_partida_rendeu(self):
        self.jogo.comecar()
        self.jogo.mundo.dinheiro, self.jogo.mundo.pontos = 5, 7
        self.jogo.apertar("pausa")
        self.jogo.apertar("jogar")
        self.assertEqual((self.jogo.progresso.dinheiro, self.jogo.progresso.recorde), (5, 7))

    def test_em_monitor_rapido_nenhuma_batida_se_perde(self):
        for hz in (60, 120, 144, 165, 240, 360):
            self.jogo.comecar()
            batidas = 0
            for _ in range(20):
                self.jogo.mundo.y, self.jogo.mundo.vy = 300, 100
                self.jogo.atualizar(1 / hz, Comandos(bater=True))
                for _ in range(3):
                    self.jogo.atualizar(1 / hz, Comandos())
                batidas += self.jogo.mundo.vy < 0
            self.assertEqual(batidas, 20, f"{hz} Hz")

    def test_no_voo_o_clique_nao_faz_nada(self):
        self.jogo.comecar()
        self.camera.novos = {"clicar"}
        self.jogo.ler_entrada(1 / 60)
        self.assertEqual(self.jogo.estado, "voando")


if __name__ == "__main__":
    unittest.main()
