"""Os 21 pontos de cada gesto, de 0 a 1. São a mão de mentira dos testes."""

_ABERTA = {
    "punho": [(0.50, 0.95)],
    "polegar": [(0.37, 0.87), (0.26, 0.76), (0.18, 0.66), (0.11, 0.57)],
    "indicador": [(0.36, 0.55), (0.33, 0.38), (0.315, 0.27), (0.30, 0.16)],
    "medio": [(0.49, 0.52), (0.49, 0.33), (0.49, 0.21), (0.49, 0.09)],
    "anelar": [(0.61, 0.55), (0.635, 0.38), (0.65, 0.27), (0.665, 0.17)],
    "minimo": [(0.72, 0.62), (0.775, 0.49), (0.805, 0.41), (0.835, 0.33)],
}


def _dobrado(dedo):
    """O mesmo dedo com a ponta voltando para a palma."""
    x, y = _ABERTA[dedo][0]
    return [(x, y), (x, y - 0.11), (x + 0.005, y - 0.02), (x + 0.005, y + 0.09)]


def _pose(**trocas):
    dedos = {**_ABERTA, **trocas}
    return [ponto for dedo in dedos.values() for ponto in dedo]


_POLEGAR_DOBRADO = [(0.39, 0.86), (0.33, 0.77), (0.38, 0.70), (0.47, 0.68)]

POSES = {
    "aberta": _pose(),
    "pinca": _pose(
        polegar=[(0.37, 0.86), (0.27, 0.75), (0.20, 0.64), (0.165, 0.53)],
        indicador=[(0.36, 0.55), (0.29, 0.40), (0.21, 0.39), (0.165, 0.48)],
        **{d: _dobrado(d) for d in ("medio", "anelar", "minimo")},
    ),
    "punho": _pose(polegar=_POLEGAR_DOBRADO, **{d: _dobrado(d) for d in ("indicador", "medio", "anelar", "minimo")}),
    "apontar": _pose(
        polegar=_POLEGAR_DOBRADO, medio=_dobrado("medio"), anelar=_dobrado("anelar"), minimo=_dobrado("minimo")
    ),
}
