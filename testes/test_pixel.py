"""O alfabeto em pixel precisa cobrir tudo que o jogo escreve."""

import re
import unittest
from pathlib import Path

from flappy.loja import HABILIDADES
from flappy.pixel import ACENTOS, ICONES, LETRAS, pixels


class Alfabeto(unittest.TestCase):
    def test_letras_tem_cinco_linhas_da_mesma_largura(self):
        for letra, desenho in LETRAS.items():
            linhas = desenho.split()
            self.assertEqual(len(linhas), 5, letra)
            self.assertEqual(len({len(linha) for linha in linhas}), 1, letra)

    def test_icones_sao_retangulares_e_cobrem_a_loja(self):
        for nome, desenho in ICONES.items():
            self.assertEqual({len(linha) for linha in desenho.split()}, {10}, nome)
        self.assertLessEqual({*HABILIDADES, "vida"}, set(ICONES))

    def test_todas_as_frases_da_tela_podem_ser_escritas(self):
        codigo = (Path(__file__).parent.parent / "flappy" / "desenho.py").read_text(encoding="utf-8")
        frases = re.findall(r'"([^"{}]+)"', codigo.split("# ---------- Jogo")[1] + codigo.split("class Desenho")[0])
        frases += [texto for h in HABILIDADES.values() for texto in (h.nome, h.descricao)]
        for frase in frases:
            for letra in frase.upper():
                if letra.isalpha():
                    self.assertTrue(letra in LETRAS or letra in ACENTOS, f"{letra} em {frase!r}")
        self.assertTrue(pixels("Começar 0123456789!")[0])


if __name__ == "__main__":
    unittest.main()
