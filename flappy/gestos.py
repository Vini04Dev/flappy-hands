"""Transforma os 21 pontos da mão em gestos.

Tudo é medido em palmas (do punho à base do dedo médio), então a mão pode estar
perto ou longe da câmera, inclinada, e ser a direita ou a esquerda.
"""

from dataclasses import dataclass
from math import dist

PUNHO, BASE_INDICADOR, BASE_MEDIO = 0, 5, 9
POLEGAR, INDICADOR = 4, 8
DEDOS = {"indicador": 8, "medio": 12, "anelar": 16, "minimo": 20}

PINCA_FECHA, PINCA_ABRE = 0.28, 0.42  # fechada e aberta com folga, medidas em palmas
# Pulsando rápido, os dedos nem chegam a esses limites: vale também o vaivém entre eles.
PINCA_PERTO = 0.45  # acima disso, aproximar os dedos ainda não é pinça
PULSO_ABRE, PULSO_FECHA = 0.08, 0.10
QUADROS_PUNHO = 3  # confirma o punho, para não confundir com a passagem para a pinça
QUADROS_PUNHO_PULSANDO = 7  # logo depois de uma pinça, exige mais certeza
ABERTA = 0.7  # para planar, o polegar fica pelo menos a essa distância do indicador
QUADROS_ABERTA = 3
QUADROS_SEM_MAO = 4  # num movimento rápido a mão some por um instante; não esquece o gesto

LIGACOES = (
    *((0, 1), (1, 2), (2, 3), (3, 4)),
    *((0, 5), (5, 6), (6, 7), (7, 8)),
    *((5, 9), (9, 10), (10, 11), (11, 12)),
    *((9, 13), (13, 14), (14, 15), (15, 16)),
    *((13, 17), (17, 18), (18, 19), (19, 20), (0, 17)),
)


def dedos_esticados(pontos):
    """Quais dedos estão esticados: a ponta fica mais longe do punho que a articulação do meio."""
    punho = pontos[PUNHO]
    return {nome: dist(pontos[ponta], punho) > dist(pontos[ponta - 2], punho) * 1.12 for nome, ponta in DEDOS.items()}


def mao_fechada(pontos):
    """Os quatro dedos dobrados e o indicador recolhido, que na pinça fica longe da própria base."""
    punho = pontos[PUNHO]
    dobrados = all(dist(pontos[ponta], punho) < dist(pontos[ponta - 2], punho) for ponta in DEDOS.values())
    return dobrados and dist(pontos[INDICADOR], pontos[BASE_INDICADOR]) < 0.42 * dist(punho, pontos[BASE_MEDIO])


def abertura_da_pinca(pontos):
    """Distância entre o polegar e o indicador, em palmas."""
    return dist(pontos[POLEGAR], pontos[INDICADOR]) / max(1e-6, dist(pontos[PUNHO], pontos[BASE_MEDIO]))


@dataclass
class Leitor:
    """Lê uma sequência de quadros. Pinça e punho valem só no quadro em que se fecham."""

    gesto: str | None = None  # pinca, aberta, punho ou nenhum
    _pincando: bool = False
    _extremo: float = 9  # o mais aberto (ou mais fechado) desde a última troca
    _fechada: int = 0
    _aberta: int = 0
    _desde_pinca: int = 99  # quadros
    _investiu: bool = False  # neste punho
    _sumida: int = 0

    def ler(self, pontos):
        """Recebe os pontos em pixels (ou None, sem mão) e devolve os comandos que nasceram agora."""
        if pontos is None:
            self._sumida += 1
            if self._sumida > QUADROS_SEM_MAO:
                self.gesto, self._pincando, self._extremo, self._fechada, self._aberta = None, False, 9, 0, 0
            return set()
        self._sumida = 0
        self._desde_pinca += 1
        if mao_fechada(pontos):
            self._fechada += 1
            confirmar = QUADROS_PUNHO_PULSANDO if self._desde_pinca - self._fechada < 12 else QUADROS_PUNHO
            if self._fechada < confirmar:
                return set()
            self.gesto, self._pincando, self._extremo = "punho", False, 9
            novo = not self._investiu
            self._investiu = True
            return {"investir"} if novo else set()
        self._fechada, self._investiu = 0, False
        esticados = dedos_esticados(pontos)
        abertura = abertura_da_pinca(pontos)
        # A pinça é só com o polegar e o indicador: com os outros três esticados, não vale.
        levantados = esticados["medio"] and esticados["anelar"] and esticados["minimo"]
        if levantados:
            self._pincando, self._extremo = False, 9
        elif self._pinca_fechou(abertura):
            self._desde_pinca = 0
            self.gesto = "pinca"
            return {"bater"}
        if self._pincando:
            self._desde_pinca = 0
            self.gesto = "pinca"
            return set()
        self._aberta = self._aberta + 1 if all(esticados.values()) and abertura > ABERTA else 0
        if self._aberta >= QUADROS_ABERTA:
            self.gesto = "aberta"
        else:
            self.gesto = None
        return set()

    def _pinca_fechou(self, abertura):
        """Segue o vaivém dos dedos. Devolve True no quadro em que eles se fecham."""
        if self._pincando:
            self._extremo = min(self._extremo, abertura)
            if abertura > PINCA_ABRE or abertura > self._extremo + PULSO_ABRE:
                self._pincando, self._extremo = False, abertura
            return False
        self._extremo = max(self._extremo, abertura)
        voltou = self._extremo - abertura
        if (abertura < PINCA_FECHA and voltou > PULSO_FECHA / 2) or (abertura < PINCA_PERTO and voltou > PULSO_FECHA):
            self._pincando, self._extremo = True, abertura
            return True
        return False
