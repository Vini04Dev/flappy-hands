"""O cursor dos menus e o clique com o indicador."""

import unittest

from test_gestos import com_abertura, mudar

from flappy.camera import Visao
from flappy.cursor import Apontador, Cursor, Suavizador
from flappy.gestos import QUADROS_SEM_MAO

TELA = (1140, 700)


def com_dedo(esticado, dx=0, dy=0):
    """Só o indicador levantado, de 1 (reto) a 0 (recolhido), com a mão deslocada em pixels."""
    pontos = mudar("punho")
    reto = mudar("apontar")
    for i in range(5, 9):
        pontos[i] = tuple(a + (b - a) * esticado for a, b in zip(pontos[i], reto[i], strict=True))
    return [(x + dx, y + dy) for x, y in pontos]


def encurtado(quanto):
    """O dedo reto, mas apontado um pouco para a câmera: aparece menor, sem dobrar."""
    pontos = com_dedo(1)
    base = pontos[5]
    for i in (6, 7, 8):
        pontos[i] = tuple(b + (p - b) * quanto for b, p in zip(base, pontos[i], strict=True))
    return pontos


class Clique(unittest.TestCase):
    def test_dobrar_o_dedo_clica_uma_vez_e_levantar_prepara_o_proximo(self):
        dedo = Apontador()
        for _ in range(2):
            self.assertEqual(dedo.ler(com_dedo(1)), set())
            self.assertEqual(sum(bool(dedo.ler(com_dedo(e))) for e in (0.4, 0.1, 0, 0, 0.1)), 1)

    def test_mover_a_mao_encurta_o_dedo_mas_nao_clica(self):
        dedo = Apontador()
        for i in range(60):
            self.assertEqual(dedo.ler(encurtado((1, 0.8, 0.55, 0.7)[i % 4])), set())

    def test_pulsar_a_pinca_nao_clica(self):
        """Quem perde no meio dos pulsos não pode apertar um botão sem querer."""
        dedo = Apontador()
        for i in range(60):
            self.assertEqual(dedo.ler(com_abertura(0.6 if i % 4 < 2 else 0.1)), set())

    def test_entrar_com_a_mao_fechada_ou_sumir_nao_clica(self):
        dedo = Apontador()
        self.assertFalse(any(dedo.ler(com_dedo(0)) for _ in range(5)))
        dedo.ler(com_dedo(1))
        for _ in range(QUADROS_SEM_MAO + 1):
            self.assertEqual(dedo.ler(None), set())
        self.assertIsNone(dedo.lugar)
        self.assertEqual(dedo.ler(com_dedo(0)), set())


class Movimento(unittest.TestCase):
    def andar(self, cursor, lugares, palma=80, **visao):
        """Leva a mão por esses pontos, a 30 quadros por segundo."""
        for lugar in lugares:
            self.agora = getattr(self, "agora", 0) + 1 / 30
            cursor.seguir(Visao(mao=lugar, palma=palma, quando=self.agora, **visao), TELA, self.agora, 1)
        return cursor.lugar

    def test_anda_igual_perto_ou_longe_e_em_qualquer_canto(self):
        chegadas = []
        for inicio, palma in ((100, 60), (400, 60), (100, 180)):
            chegadas.append(self.andar(Cursor(), [(inicio + palma * i / 10, 300) for i in range(11)], palma)[0])
        self.assertAlmostEqual(chegadas[0], chegadas[1], delta=1)
        self.assertAlmostEqual(chegadas[0], chegadas[2], delta=1)
        self.assertGreater(chegadas[0], TELA[0] / 2 + 200)

    def test_passar_da_borda_nao_deixa_o_cursor_preso(self):
        cursor = Cursor()
        self.assertEqual(self.andar(cursor, [(i * 60, 300) for i in range(11)])[0], TELA[0])
        self.assertLess(self.andar(cursor, [(540, 300), (500, 300)])[0], TELA[0] - 100)

    def test_dedo_dobrado_segura_o_cursor_e_o_clique_volta_ao_lugar_de_antes(self):
        cursor = Cursor()
        certo = self.andar(cursor, [(300, 300)] * 8)
        self.andar(cursor, [(310, 312)])  # a mão mexe quando o dedo desce
        self.assertEqual(cursor.antes_do_clique(self.agora), certo)
        self.assertEqual(self.andar(cursor, [(360, 380)], dedo_abaixado=True), certo)

    def test_sem_mao_some_e_volta_de_onde_parou(self):
        cursor = Cursor()
        antes = self.andar(cursor, [(300, 300), (330, 300)])
        cursor.seguir(Visao(), TELA, self.agora, 1)
        self.assertIsNone(cursor.lugar)
        self.assertEqual(self.andar(cursor, [(50, 50)]), antes)

    def test_mao_achada_em_outro_lugar_nao_arrasta_o_cursor(self):
        dedo, cursor = Apontador(), Cursor()
        longe = [(x + 200, y) for x, y in com_dedo(1)]
        lugares = []
        for pontos in (com_dedo(1), com_dedo(1), longe, longe):
            dedo.ler(pontos)
            lugares.append(self.andar(cursor, [dedo.lugar], dedo.palma, pulou=dedo.pulou))
        self.assertEqual(lugares[0], lugares[-1])

    def test_suavizador_tira_o_tremor_e_acompanha_o_movimento(self):
        parado = Suavizador()
        lugares = [parado.passar((100 + 2 * (-1) ** i, 50), i / 30)[0] for i in range(60)]
        self.assertLess(max(lugares[30:]) - min(lugares[30:]), 1.5)
        andando = Suavizador()
        for i in range(30):
            x = andando.passar((i * 30, 0), i / 30)[0]
        self.assertLess(29 * 30 - x, 30)  # menos de um quadro de atraso


if __name__ == "__main__":
    unittest.main()
