"""As regras da partida, sem abrir janela."""

import random
import unittest
from itertools import pairwise
from math import dist

from flappy import mundo as m
from flappy.mundo import Cano, Comandos, Moeda, Mundo

DT = 1 / 60
NADA = Comandos()


def novo(**campos):
    jogo = Mundo(random.Random(1))
    for nome, valor in campos.items():
        setattr(jogo, nome, valor)
    return jogo


def cano_na_frente(rachado=False):
    """Encostado no pássaro, que está na altura do trecho rachado (ou do cano inteiro)."""
    return Cano(m.PASSARO_X + m.RAIO + 1, 100, 245, (245, 335) if rachado else None)


class Voo(unittest.TestCase):
    def test_cai_sem_comando_e_termina_no_chao(self):
        jogo = novo()
        for _ in range(200):
            jogo.passo(DT, NADA)
        self.assertFalse(jogo.vivo)

    def test_bater_asas_sobe(self):
        jogo = novo()
        jogo.passo(DT, Comandos(bater=True))
        self.assertLess(jogo.vy, 0)
        self.assertLess(jogo.y, 290)

    def test_o_teto_segura_e_nao_deixa_passar_por_cima(self):
        jogo = novo(y=30)
        for _ in range(30):
            jogo.passo(DT, Comandos(bater=True))
        self.assertGreaterEqual(jogo.y, m.RAIO)
        self.assertTrue(jogo.vivo)
        jogo.canos = [Cano(m.PASSARO_X, 100, 300)]
        jogo.passo(DT, NADA)
        self.assertFalse(jogo.vivo)


class Energia(unittest.TestCase):
    def test_planar_desce_devagar_e_gasta(self):
        jogo = novo(vy=300)
        jogo.passo(DT, Comandos(planar=True))
        self.assertEqual(jogo.vy, m.QUEDA_PLANANDO)
        self.assertLess(jogo.energia, 50)

    def test_sem_energia_nao_plana_nem_investe(self):
        jogo = novo(vy=300, energia=0)
        jogo.passo(DT, Comandos(planar=True, investir=True))
        self.assertFalse(jogo.planando)
        self.assertEqual(jogo.investida, 0)

    def test_moeda_da_energia(self):
        jogo = novo(moedas=[Moeda(m.PASSARO_X, 290)])
        jogo.passo(DT, NADA)
        self.assertEqual(jogo.energia, 50 + m.ENERGIA_MOEDA)
        self.assertFalse([moeda for moeda in jogo.moedas if moeda.x < 300])


class Turbo(unittest.TestCase):
    def test_so_sai_com_as_duas_camadas_cheias(self):
        jogo = novo(energia=m.ENERGIA_MAXIMA - 1)
        jogo.passo(DT, Comandos(investir=True))
        self.assertEqual(jogo.turbo, 0)
        self.assertGreater(jogo.investida, 0)

    def test_quebra_os_canos_e_sai_de_frente_para_o_vao_seguinte(self):
        for semente in range(80):
            for pontos, largura, nivel in ((0, 760, 0), (20, 600, 1), (40, 1700, 3)):
                quantos = m.CANOS_DO_TURBO + nivel
                jogo = Mundo(random.Random(semente), largura, {"turbo": nivel}, pontos=pontos, energia=m.ENERGIA_MAXIMA)
                jogo.y = random.Random(semente).uniform(60, 560)
                jogo.passo(DT, Comandos(investir=True))
                self.assertGreaterEqual(jogo.energia, m.CAMADA)
                canos = []
                while jogo.turbo:
                    canos += [c for c in jogo.canos if c not in canos]
                    jogo.passo(DT, NADA)
                    self.assertTrue(jogo.vivo)
                self.assertEqual([c.destruido for c in canos[: quantos + 1]], [True] * quantos + [False])
                self.assertEqual(jogo.pontos, pontos + quantos * (1 + m.BONUS_RACHADO))
                seguinte = canos[quantos]
                self.assertTrue(seguinte.topo + m.RAIO < jogo.y < seguinte.base - m.RAIO)


class Moedas(unittest.TestCase):
    def setUp(self):
        self.jogo = Mundo(random.Random(3), pontos=20)
        for i in range(1, 600):
            self.jogo._criar_cano(800 + i * m.DISTANCIA)

    def test_sete_de_dinheiro_para_tres_de_energia(self):
        moedas = self.jogo.moedas[: len(self.jogo.moedas) // 10 * 10]
        self.assertEqual(sum(moeda.dinheiro for moeda in moedas) / len(moedas), 0.7)

    def test_ficam_longe_dos_canos_e_umas_das_outras(self):
        for a, b in pairwise(self.jogo.moedas):
            self.assertGreater(dist((a.x, a.y), (b.x, b.y)), 45)
        for moeda in self.jogo.moedas:
            self.assertTrue(40 <= moeda.y <= m.CHAO - 40)
            for cano in self.jogo.canos:
                self.assertFalse(cano.x - 24 < moeda.x < cano.x + m.LARGURA_CANO + 24)

    def test_toda_moeda_da_para_pegar_e_ainda_passar(self):
        """Na velocidade máxima, sempre existe um jeito de passar por um vão, pegar a moeda e passar pelo outro."""
        jogo = Mundo(random.Random(8), pontos=40)
        for i in range(1, 9):
            jogo._criar_cano(800 + i * m.DISTANCIA)
        self.assertEqual(moedas_impossiveis(jogo), [])


def moedas_impossiveis(jogo):
    """Busca em todos os voos, entre cada par de canos, e devolve as moedas que nenhum deles pega."""
    faltam = []
    for anterior, seguinte in pairwise(jogo.canos):
        voos = voos_que_passam(anterior, seguinte, jogo.velocidade)
        for moeda in jogo.moedas:
            if anterior.x < moeda.x < seguinte.x and not any(
                dist((x, y), (moeda.x, moeda.y)) < m.RAIO + 14 for x, estados in voos for y, _ in estados
            ):
                faltam.append(moeda)
    return faltam


def voos_que_passam(anterior, seguinte, velocidade):
    """Bate ou não as asas a cada instante, juntando voos quase iguais, e guarda só os que chegam ao fim."""
    dt = 1 / 30
    x = anterior.x - m.RAIO
    alto, baixo = round(anterior.topo / 4) * 4 + 32, round(anterior.base / 4) * 4 - 32
    estados = {(y, vy) for y in range(alto, baixo, 8) for vy in range(-240, 270, 60)}
    camadas = []
    while x < seguinte.x + m.LARGURA_CANO + m.RAIO:
        x += velocidade * dt
        topo, base = 0, m.CHAO
        for cano in (anterior, seguinte):
            if cano.x - m.RAIO < x < cano.x + m.LARGURA_CANO + m.RAIO:
                topo, base = cano.topo, cano.base
        saidas = {}
        for y, vy in estados:
            destinos = []
            for impulso in (vy, m.IMPULSO):
                depois = impulso + m.GRAVIDADE * dt
                onde = y + depois * dt
                if topo + m.RAIO < onde < base - m.RAIO:
                    destinos.append((round(onde / 4) * 4, round(depois / 30) * 30))
            saidas[y, vy] = destinos
        camadas.append((x, saidas))
        estados = {destino for destinos in saidas.values() for destino in destinos}
    voos = []
    for x, saidas in reversed(camadas):  # de trás para a frente, descarta quem bate depois
        voos.append((x, estados))
        estados = {de for de, destinos in saidas.items() if any(destino in estados for destino in destinos)}
    return voos


class Habilidades(unittest.TestCase):
    def test_moeda_amarela_da_dinheiro_e_fortuna_aumenta(self):
        jogo = novo(moedas=[Moeda(m.PASSARO_X, 290, True)], niveis={"fortuna": 2})
        jogo.passo(DT, NADA)
        self.assertEqual((jogo.dinheiro, jogo.energia), (3, m.ENERGIA_INICIAL))

    def test_ima_puxa_moeda_que_passaria_longe(self):
        for nivel, pegou in ((0, False), (2, True)):
            jogo = novo(moedas=[Moeda(m.PASSARO_X + 60, 210, True)], niveis={"ima": nivel}, y=290)
            for _ in range(30):
                jogo.y, jogo.vy = 290, 0
                jogo.passo(DT, NADA)
            self.assertEqual(jogo.dinheiro > 0, pegou)

    def test_tanque_planador_e_folga(self):
        com = {"tanque": 3, "planador": 3, "folga": 3}
        self.assertEqual(Mundo(niveis=com).energia, 140)
        gastos, vaos = [], []
        for niveis in ({}, com):
            jogo = Mundo(random.Random(1), niveis=niveis, vy=300, energia=50)
            vaos.append(jogo.canos[0].base - jogo.canos[0].topo)
            jogo.passo(DT, Comandos(planar=True))
            gastos.append(50 - jogo.energia)
        self.assertAlmostEqual(gastos[1], gastos[0] / 4)
        self.assertAlmostEqual(vaos[1] - vaos[0], 30)

    def test_vida_extra_salva_do_cano_e_do_chao_uma_vez(self):
        for y, canos in ((290, [cano_na_frente()]), (m.CHAO - m.RAIO - 1, None)):
            jogo = novo(vidas=1, y=y, vy=300)
            jogo.canos = canos or jogo.canos
            jogo.passo(DT, NADA)
            self.assertTrue(jogo.vivo)
            self.assertEqual(jogo.vidas, 0)
            while jogo.salvo:
                jogo.passo(DT, NADA)
                self.assertTrue(jogo.vivo)
            for _ in range(400):
                jogo.passo(DT, NADA)
            self.assertFalse(jogo.vivo)


class Canos(unittest.TestCase):
    def test_cano_inteiro_derruba_mesmo_na_investida(self):
        jogo = novo(canos=[cano_na_frente()])
        jogo.passo(DT, Comandos(investir=True))
        self.assertFalse(jogo.vivo)

    def test_rachado_derruba_sem_investida(self):
        jogo = novo(canos=[cano_na_frente(rachado=True)])
        jogo.passo(DT, NADA)
        self.assertFalse(jogo.vivo)

    def test_rachado_quebra_com_investida_e_da_bonus(self):
        jogo = novo(canos=[cano_na_frente(rachado=True)])
        jogo.passo(DT, Comandos(investir=True))
        self.assertTrue(jogo.vivo)
        self.assertEqual(jogo.pontos, m.BONUS_RACHADO)

    def test_a_investida_atravessa_o_cano_inteiro(self):
        for pontos in (0, 40):
            cano = cano_na_frente(rachado=True)
            jogo = novo(canos=[cano], pontos=pontos)
            jogo.passo(DT, Comandos(investir=True))
            while jogo.investida:
                jogo.passo(DT, NADA)
            self.assertTrue(cano.passou)

    def test_sempre_sobra_passagem_e_o_proximo_vao_e_alcancavel(self):
        for semente in range(40):
            jogo = Mundo(random.Random(semente), pontos=semente)
            for i in range(1, 60):
                jogo._criar_cano(650 + i * m.DISTANCIA)
            for antes, depois in zip(jogo.canos, jogo.canos[1:], strict=False):
                self.assertGreaterEqual(depois.base - depois.topo, 140)
                self.assertGreater(depois.topo, 0)
                self.assertLess(depois.base, m.CHAO)
                meios = [(c.topo + c.base) / 2 for c in (antes, depois)]
                self.assertLessEqual(abs(meios[0] - meios[1]), 196)


if __name__ == "__main__":
    unittest.main()
