"""Os gestos precisam valer em qualquer distância, ângulo e mão."""

import unittest
from math import cos, radians, sin

from poses import POSES

from flappy.gestos import QUADROS_PUNHO, QUADROS_SEM_MAO, Leitor


def mudar(pose, escala=300, giro=0, espelhar=False):
    a = radians(giro)
    pontos = []
    for x, y in POSES[pose]:
        x, y = (0.5 - x if espelhar else x - 0.5) * escala, (y - 0.5) * escala
        pontos.append((320 + x * cos(a) - y * sin(a), 240 + x * sin(a) + y * cos(a)))
    return pontos


def com_abertura(palmas):
    """A mão em pinça com o polegar a essa distância do indicador."""
    pontos = mudar("pinca")
    palma = 300 * 0.43
    pontos[4] = (pontos[8][0], pontos[8][1] + palmas * palma)
    return pontos


class Gestos(unittest.TestCase):
    def test_reconhece_perto_longe_inclinada_e_nas_duas_maos(self):
        for pose in ("aberta", "pinca", "punho"):
            for escala in (60, 150, 420):
                for giro in (-35, 0, 35, 90):
                    for espelhar in (False, True):
                        with self.subTest(pose=pose, escala=escala, giro=giro, espelhar=espelhar):
                            leitor = Leitor()
                            for _ in range(QUADROS_PUNHO):
                                leitor.ler(mudar(pose, escala, giro, espelhar))
                            self.assertEqual(leitor.gesto, pose)

    def test_pinca_bate_as_asas_uma_vez_por_fechada(self):
        leitor = Leitor()
        batidas = ["bater" in leitor.ler(mudar(p)) for p in ("aberta", "pinca", "pinca", "aberta", "pinca", "pinca")]
        self.assertEqual(batidas, [False, True, False, False, True, False])

    def test_punho_investe_uma_vez_depois_de_confirmar(self):
        leitor = Leitor()
        investidas = ["investir" in leitor.ler(mudar("punho")) for _ in range(5)]
        self.assertEqual(investidas, [False, False, True, False, False])

    def test_sem_mao_esquece_o_gesto(self):
        leitor = Leitor()
        leitor.ler(mudar("pinca"))
        self.assertEqual(leitor.ler(None), set())
        self.assertEqual(leitor.gesto, "pinca")  # sumiu só um instante
        self.assertEqual(leitor.ler(mudar("pinca")), set())
        for _ in range(QUADROS_SEM_MAO + 1):
            leitor.ler(None)
        self.assertIsNone(leitor.gesto)
        self.assertIn("bater", leitor.ler(mudar("pinca")))

    def test_pulsos_rapidos_que_mal_abrem_contam_todos(self):
        leitor = Leitor()
        aberturas = [0.9, 0.5, 0.2, 0.24, 0.33, 0.25, 0.18, 0.26, 0.35, 0.27, 0.2, 0.3, 0.38, 0.22]
        self.assertEqual(sum("bater" in leitor.ler(com_abertura(a)) for a in aberturas), 4)

    def test_dedos_parados_quase_juntos_nao_batem_sozinhos(self):
        leitor = Leitor()
        leitor.ler(com_abertura(0.2))
        tremor = [0.2 + 0.03 * (-1) ** i for i in range(60)]
        self.assertFalse(any("bater" in leitor.ler(com_abertura(a)) for a in tremor))

    def test_com_os_outros_dedos_levantados_nao_bate_nem_plana(self):
        mao = mudar("aberta")
        mao[:9] = mudar("pinca")[:9]
        leitor = Leitor()
        self.assertFalse(any("bater" in leitor.ler(mao) for _ in range(6)))
        self.assertIsNone(leitor.gesto)

    def test_pulsando_a_mao_quase_fechada_nao_investe(self):
        leitor = Leitor()
        for _ in range(5):
            leitor.ler(com_abertura(0.5))
            self.assertIn("bater", leitor.ler(com_abertura(0.2)))
            leitor.ler(com_abertura(0.5))
            for _ in range(4):  # quadros em que a pinça parece um punho
                self.assertEqual(leitor.ler(mudar("punho")), set())
        investidas = sum("investir" in leitor.ler(mudar("punho")) for _ in range(12))
        self.assertEqual(investidas, 1)


if __name__ == "__main__":
    unittest.main()
