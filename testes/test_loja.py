"""Compras e o que fica guardado entre as partidas."""

import tempfile
import unittest
from pathlib import Path

from flappy.loja import HABILIDADES, NIVEL_MAXIMO, PRECO_VIDA, VIDAS_MAXIMO, Progresso


class Loja(unittest.TestCase):
    def test_compra_desconta_e_sobe_de_nivel_ate_o_maximo(self):
        meu = Progresso(dinheiro=135)
        self.assertEqual([meu.comprar("ima") for _ in range(4)], [True, True, True, False])
        self.assertEqual((meu.dinheiro, meu.niveis["ima"], meu.preco("ima")), (0, NIVEL_MAXIMO, None))

    def test_sem_dinheiro_nao_compra(self):
        meu = Progresso(dinheiro=14)
        self.assertFalse(meu.comprar("tanque"))
        self.assertEqual(meu.dinheiro, 14)

    def test_segunda_do_ramo_depende_da_primeira(self):
        meu = Progresso(dinheiro=1000)
        self.assertFalse(meu.comprar("fortuna"))
        meu.comprar("ima")
        self.assertTrue(meu.comprar("fortuna"))

    def test_vidas_tem_limite(self):
        meu = Progresso(dinheiro=1000)
        self.assertEqual(sum(meu.comprar("vida") for _ in range(6)), VIDAS_MAXIMO)
        self.assertEqual(meu.dinheiro, 1000 - VIDAS_MAXIMO * PRECO_VIDA)

    def test_guarda_e_abre_igual(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "progresso.json"
            meu = Progresso(12, 34, 2, {h: 1 for h in HABILIDADES})
            meu.guardar(arquivo)
            self.assertEqual(Progresso.abrir(arquivo), meu)

    def test_arquivo_estragado_ou_exagerado_nao_quebra(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "progresso.json"
            self.assertEqual(Progresso.abrir(arquivo), Progresso())
            for texto in ("", "[]", '{"niveis": 3}', '{"dinheiro": "x"}', "null"):
                arquivo.write_text(texto, encoding="utf-8")
                self.assertEqual(Progresso.abrir(arquivo).dinheiro, 0)
            arquivo.write_text('{"vidas": 99, "niveis": {"ima": 50}}', encoding="utf-8")
            meu = Progresso.abrir(arquivo)
            self.assertEqual((meu.vidas, meu.niveis["ima"]), (VIDAS_MAXIMO, NIVEL_MAXIMO))


if __name__ == "__main__":
    unittest.main()
