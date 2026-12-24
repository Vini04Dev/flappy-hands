"""Letras e placas em pixel, no mesmo estilo do botão RESTART (restart.png)."""

import pygame

MARROM, BRANCO = (85, 48, 6), (253, 254, 253)
LARANJA, SOMBRA = (230, 97, 29), (189, 79, 23)

# Cinco linhas por letra, como no botão. Só maiúsculas.
LETRAS = {
    "A": ".##. #..# #### #..# #..#",
    "B": "###. #..# ###. #..# ###.",
    "C": ".### #... #... #... .###",
    "D": "###. #..# #..# #..# ###.",
    "E": "### #.. ### #.. ###",
    "F": "### #.. ### #.. #..",
    "G": ".### #... #.## #..# .###",
    "H": "#..# #..# #### #..# #..#",
    "I": "# # # # #",
    "J": "..## ...# ...# #..# .##.",
    "K": "#..# #.#. ##.. #.#. #..#",
    "L": "#.. #.. #.. #.. ###",
    "M": "#...# ##.## #.#.# #...# #...#",
    "N": "#..# ##.# #.## #..# #..#",
    "O": ".##. #..# #..# #..# .##.",
    "P": "###. #..# ###. #... #...",
    "Q": ".##. #..# #..# #.#. .#.#",
    "R": "###. #..# ###. #.#. #..#",
    "S": ".### #... .##. ...# ###.",
    "T": "### .#. .#. .#. .#.",
    "U": "#..# #..# #..# #..# .##.",
    "V": "#...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #.#.# ##.## #...#",
    "X": "#.# #.# .#. #.# #.#",
    "Y": "#.# #.# .#. .#. .#.",
    "Z": "#### ...# .##. #... ####",
    "0": ".##. #..# #..# #..# .##.",
    "1": ".#. ##. .#. .#. ###",
    "2": "###. ...# .##. #... ####",
    "3": "###. ...# .##. ...# ###.",
    "4": "#..# #..# #### ...# ...#",
    "5": "#### #... ###. ...# ###.",
    "6": ".##. #... ###. #..# .##.",
    "7": "#### ...# ..#. .#.. .#..",
    "8": ".##. #..# .##. #..# .##.",
    "9": ".##. #..# .### ...# .##.",
    "?": "###. ...# .##. .... .#..",
    "!": "# # # . #",
    ":": ". # . # .",
    ".": ". . . . #",
    ",": ".. .. .. .# #.",
    "-": "... ... ### ... ...",
    " ": ".. .. .. .. ..",
}
# Letra acentuada: a letra base e os pixels do acento, contados a partir do topo dela.
ACENTOS = {
    "Á": ("A", [(2, -3), (1, -2)]),
    "É": ("E", [(2, -3), (1, -2)]),
    "Í": ("I", [(1, -3), (0, -2)]),
    "Ó": ("O", [(2, -3), (1, -2)]),
    "Ú": ("U", [(2, -3), (1, -2)]),
    "Â": ("A", [(1, -3), (2, -3), (0, -2), (3, -2)]),
    "Ê": ("E", [(1, -3), (0, -2), (2, -2)]),
    "Ã": ("A", [(1, -3), (3, -3), (0, -2), (2, -2)]),
    "Õ": ("O", [(1, -3), (3, -3), (0, -2), (2, -2)]),
    "Ç": ("C", [(2, 5), (1, 6)]),
}
# Ícones da loja. Cada letra é uma cor de CORES_ICONE.
CORES_ICONE = {
    "m": MARROM,
    "b": BRANCO,
    "a": (250, 200, 40),
    "l": LARANJA,
    "v": (115, 191, 46),
    "r": (230, 70, 50),
    "c": (90, 175, 220),
}
ICONES = {
    "ima": "mmmm..mmmm mbbm..mbbm mmmm..mmmm mrrm..mrrm mrrm..mrrm mrrmmmmrrm mrrrrrrrrm .mrrrrrrm. ..mmmmmm..",
    "tanque": "...mmmm... .mmmmmmmm. .mbbbbbbm. .mbbbvbbm. .mvvvvvvm. .mvvbvvvm. .mvvvbvvm. .mvvvvvvm. .mmmmmmmm.",
    "planador": "mm......mm mbmm..mmbm mbbbmmbbbm .mbbbbbbm. .mcbbbbcm. ..mcbbcm.. ...mccm... ....mm.... ..........",
    "fortuna": "....mmmmm. ...maaaaam ..mmmmmmm. .maaaaam.. ..mmmmmmm. ...maaaaam ..mmmmmmm. .maaaaam.. ..mmmmm...",
    "turbo": "....mmm... ...mram... ..mrrm.... .mrllmmm.. .mrlaallm. .mmmmalm.. ...mlam... ..mlam.... ..mmm.....",
    "folga": "mmmm..mmmm mvvm..mvvm mmmm..mmmm ..m....m.. .mlllllllm ..m....m.. mmmm..mmmm mvvm..mvvm mmmm..mmmm",
    "vida": ".mmm..mmm. mrrrmmrrrm mrbrrrrrrm mrrrrrrrrm .mrrrrrrm. ..mrrrrm.. ...mrrm... ....mm.... ..........",
    "moeda": "..mmmmmm.. .maaaaaam. maabaaaaam maabaaaaam maabaaaaam maabaaaaam maaaaaaaam .maaaaaam. ..mmmmmm..",
    "recorde": ".mmmmmmmm. mmaaaaaamm m.maaaam.m m.maaaam.m .mmaaaamm. ...maam... ....mm.... ...maam... ..mmmmmm..",
    "cadeado": "...mmmm... ..mm..mm.. ..m....m.. .mmmmmmmm. .maaaaaam. .maammaam. .maammaam. .maaaaaam. .mmmmmmmm.",
    "cursor": "..mm...... .mbbm..... .mbbm..... .mbbmmm... .mbbbbbmm. mmbbbbbbbm mbbbbbbbbm .mbbbbbbbm ..mmmmmmm.",
}
ALTO = 5
FOLGA = 4  # linhas livres acima e abaixo, para acentos, cedilha e sombra


def pixels(frase):
    """Os pixels acesos da frase e a largura dela, em pixels de letra."""
    acesos, x = [], 0
    for letra in frase.upper():
        base, acento = ACENTOS.get(letra, (letra, []))
        linhas = LETRAS[base].split()
        acesos += [(x + i, y) for y, linha in enumerate(linhas) for i, p in enumerate(linha) if p == "#"]
        acesos += [(x + i, y) for i, y in acento]
        x += len(linhas[0]) + 1
    return acesos, x - 1


def escrever(frase, tamanho, cor=BRANCO, sombra=SOMBRA, contorno=None):
    """Uma imagem com a frase. `tamanho` é o lado de cada pixel da letra na tela."""
    acesos, largura = pixels(frase)
    pequena = pygame.Surface((largura + 2, ALTO + 2 * FOLGA + 1), pygame.SRCALPHA)
    if contorno:
        for x, y in acesos:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1, 2):
                    pequena.set_at((x + 1 + dx, y + FOLGA + dy), contorno)
    if sombra:
        for x, y in acesos:
            pequena.set_at((x + 1, y + FOLGA + 1), sombra)
    for x, y in acesos:
        pequena.set_at((x + 1, y + FOLGA), cor)
    return pygame.transform.scale_by(pequena, tamanho)


def desenhar_icone(nome, lado):
    linhas = ICONES[nome].split()
    pequena = pygame.Surface((len(linhas[0]), len(linhas)), pygame.SRCALPHA)
    for y, linha in enumerate(linhas):
        for x, letra in enumerate(linha):
            if letra != ".":
                pequena.set_at((x, y), CORES_ICONE[letra])
    return pygame.transform.scale_by(pequena, lado)


def placa(tela, area, cor=LARANJA, borda=6):
    """A moldura do botão: marrom por fora, mais grossa embaixo, branca por dentro."""
    pygame.draw.rect(tela, MARROM, (area.x, area.y, area.w, area.h))
    dentro = pygame.Rect(area.x + borda, area.y + borda, area.w - 2 * borda, area.h - 3 * borda)
    pygame.draw.rect(tela, BRANCO, dentro)
    dentro.inflate_ip(-2 * borda, -2 * borda)
    pygame.draw.rect(tela, cor, dentro)
    return dentro
