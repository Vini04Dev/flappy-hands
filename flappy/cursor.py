"""O cursor dos menus: a mão o move como um mouse, e dobrar o indicador é o clique."""

from collections import deque
from dataclasses import dataclass
from math import dist, exp, hypot, pi

from .gestos import BASE_INDICADOR, BASE_MEDIO, INDICADOR, PUNHO, QUADROS_SEM_MAO

# Movendo a mão, o indicador parece encurtar, mas segue reto. No clique ele encurta e dobra.
DEDO_RETO, DEDO_DOBRADO = 0.93, 0.82  # 1 é uma linha perfeita, da base à ponta
DEDO_CURTO = 0.72  # em relação ao que tinha levantado
DEDO_LEVANTADO = 0.5  # em palmas

SALTO = 0.5  # palmas num quadro só: nenhuma mão anda tanto, foi o detector que a achou em outro lugar

GANHO, GANHO_RAPIDO = 260, 90  # pixels do jogo por palma: devagar é preciso, rápido vai longe
ANTES_DO_CLIQUE = 0.12  # segundos: dobrar o dedo mexe a mão, então vale o lugar de pouco antes
VOLTA_MAXIMA = 120  # pixels: mais que isso não foi o dedo, a mão estava mesmo andando
ATRASO_CAMERA = 0.03  # o cursor se adianta esse tanto, para compensar o caminho da imagem


@dataclass
class Apontador:
    """Lê cada quadro da câmera: onde está a mão e se o indicador acabou de se dobrar."""

    lugar: tuple | None = None  # o miolo da mão, bem mais firme que a ponta do dedo
    palma: float = 1
    abaixado: bool = True  # só clica depois de ver o dedo levantado
    pulou: bool = False  # apareceu em outro lugar: o cursor não deve ir atrás
    _maior: float = 0
    _sumida: int = 0

    def ler(self, pontos):
        """Recebe os pontos (ou None) e devolve {"clicar"} no quadro em que o dedo se dobra."""
        if pontos is None:
            self._sumida += 1
            if self._sumida > QUADROS_SEM_MAO:
                self.lugar, self.abaixado = None, True
            return set()
        self._sumida = 0
        base, ponta = pontos[BASE_INDICADOR], pontos[INDICADOR]
        palma = max(1, dist(pontos[PUNHO], pontos[BASE_MEDIO]))
        self.palma = palma if self.lugar is None else self.palma + 0.15 * (palma - self.palma)
        firmes = (pontos[PUNHO], base, pontos[BASE_MEDIO])
        antes, self.lugar = self.lugar, (sum(x for x, _ in firmes) / 3, sum(y for _, y in firmes) / 3)
        self.pulou = antes is None or dist(antes, self.lugar) > SALTO * self.palma

        tamanho = dist(base, ponta) / palma
        caminho = sum(dist(pontos[i], pontos[i + 1]) for i in range(BASE_INDICADOR, INDICADOR))
        reto = dist(base, ponta) / max(1e-6, caminho)
        if self.abaixado:
            if reto > DEDO_RETO and tamanho > DEDO_LEVANTADO:
                self.abaixado, self._maior = False, tamanho
            return set()
        self._maior = max(self._maior * 0.995, tamanho)  # esquece aos poucos, se a mão mudar de ângulo
        if reto < DEDO_DOBRADO and tamanho < DEDO_CURTO * self._maior:
            self.abaixado = True
            return {"clicar"}
        return set()


class Suavizador:
    """Filtro One Euro: parado, tira o tremor; em movimento, quase não atrasa.

    Casiez, Roussel e Vogel, "1€ Filter", CHI 2012.
    """

    def __init__(self, corte=1.5, resposta=0.02):
        self.corte, self.resposta = corte, resposta
        self.esquecer()

    def esquecer(self):
        self.lugar, self.velocidade, self._quando = None, (0, 0), 0

    def passar(self, ponto, agora):
        """Recebe um ponto e o instante em segundos. Devolve o ponto filtrado."""
        if self.lugar is None:
            self.lugar, self._quando = ponto, agora
            return ponto
        dt, self._quando = max(1e-3, agora - self._quando), agora
        peso = _peso(4, dt)
        bruta = [(p - antes) / dt for p, antes in zip(ponto, self.lugar, strict=True)]
        self.velocidade = tuple(v + peso * (b - v) for v, b in zip(self.velocidade, bruta, strict=True))
        peso = _peso(self.corte + self.resposta * hypot(*self.velocidade), dt)
        self.lugar = tuple(antes + peso * (p - antes) for p, antes in zip(ponto, self.lugar, strict=True))
        return self.lugar


def _peso(corte, dt):
    return 1 / (1 + 1 / (2 * pi * corte * dt))


class Cursor:
    """Vale o quanto a mão andou, não onde ela está: serve em qualquer canto da imagem e distância."""

    def __init__(self):
        self.lugar = None  # onde aparece na tela, ou None sem mão
        self._certo = None  # onde está de verdade, no último quadro da câmera
        self._mao = self._visao = None
        self._adianta = (0, 0)
        self._rastro = deque(maxlen=12)

    def esconder(self):
        """Some, mas lembra o lugar: ao voltar, a mão retoma dali."""
        self.lugar = self._mao = self._visao = None
        self._rastro.clear()

    def seguir(self, visao, tamanho, agora, dt):
        """Anda com a mão. É chamado a cada quadro do jogo, que são vários por quadro da câmera."""
        if visao.mao is None:
            self.esconder()
            return
        if self._certo is None:
            self._certo = (tamanho[0] / 2, tamanho[1] / 2)
        if visao is not self._visao:
            self._visao = visao
            self._andar(visao, tamanho)
            self._rastro.append((agora, self._certo))
        ritmo = min(1, hypot(*self._adianta) / 250)  # parado, adiantar só traria o tremor de volta
        tempo = min(agora - visao.quando + ATRASO_CAMERA, 0.07) * ritmo
        alvo = _dentro([c + v * tempo for c, v in zip(self._certo, self._adianta, strict=True)], tamanho)
        parte = 1 if self.lugar is None else 1 - exp(-40 * dt)  # costura os quadros da câmera
        self.lugar = tuple(a + (b - a) * parte for a, b in zip(self.lugar or alvo, alvo, strict=True))

    def _andar(self, visao, tamanho):
        antes, self._mao = self._mao, visao.mao
        if antes is None or visao.pulou or visao.dedo_abaixado:
            self._adianta = (0, 0)  # com o dedo dobrado fica parado, como um mouse apertado
            return
        velocidade = hypot(*visao.velocidade) / visao.palma
        ganho = (GANHO + GANHO_RAPIDO * min(3, velocidade)) / visao.palma
        self._adianta = tuple(v * ganho for v in visao.velocidade)
        self._certo = _dentro(
            [c + (b - a) * ganho for c, a, b in zip(self._certo, antes, visao.mao, strict=True)], tamanho
        )

    def antes_do_clique(self, agora):
        """Onde o cursor estava logo antes de o dedo começar a se dobrar. Volta para lá."""
        antigos = [lugar for quando, lugar in self._rastro if quando <= agora - ANTES_DO_CLIQUE]
        if antigos and dist(antigos[-1], self._certo) < VOLTA_MAXIMA:
            self._certo = self.lugar = antigos[-1]
        return self.lugar


def _dentro(ponto, tamanho):
    return tuple(min(max(p, 0), limite) for p, limite in zip(ponto, tamanho, strict=True))
