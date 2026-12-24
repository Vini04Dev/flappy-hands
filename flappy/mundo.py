"""Regras do jogo, sem tela nem câmera: física, canos, moedas, energia e pontos."""

import random
from dataclasses import dataclass, field
from math import dist

ALTURA = 700  # a largura depende da janela
CHAO = 610

PASSARO_X = 180
RAIO = 13
GRAVIDADE = 900
IMPULSO = -310

LARGURA_CANO = 80
DISTANCIA = 350  # de um cano ao próximo
ALTURA_RACHADO = 90

CAMADA = 100  # a primeira camada paga planar e investir
ENERGIA_MAXIMA = 2 * CAMADA  # com a segunda cheia, o punho solta o turbo
CUSTO_PLANAR = 25  # por segundo
QUEDA_PLANANDO = 45
CUSTO_INVESTIDA = 40
DURACAO_INVESTIDA = 0.32
FATOR_INVESTIDA = 2.3
ENERGIA_INICIAL = 50
ENERGIA_MOEDA = 40  # na segunda camada, vale a metade
QUANTAS_MOEDAS = (2, 3, 4)  # entre dois canos
SUBIDA = 0.5  # quanto o pássaro muda de altura com folga, para cada pixel que anda
BONUS_RACHADO = 2

CANOS_DO_TURBO = 3
FATOR_TURBO = 3.4
SALVO = 1.5  # segundos sem bater, depois de usar uma vida extra


@dataclass
class Comandos:
    """O que o jogador pediu neste quadro, pela mão ou pelo teclado."""

    bater: bool = False
    planar: bool = False
    investir: bool = False


@dataclass
class Cano:
    """Um par de canos: de 0 a `topo` e de `base` ao chão. O trecho rachado cede na investida."""

    x: float
    topo: float
    base: float
    rachado: tuple[float, float] | None = None
    quebrado: bool = False
    destruido: bool = False  # pelo turbo
    passou: bool = False

    def partes(self):
        """Trechos que ainda barram o caminho: (início, fim, rachado?)."""
        if self.destruido:
            return []
        if not self.rachado:
            return [(0, self.topo, False), (self.base, CHAO, False)]
        a, b = self.rachado
        em_cima = a < self.topo
        partes = [(0, a if em_cima else self.topo, False), (self.base if em_cima else b, CHAO, False)]
        return partes if self.quebrado else [*partes, (a, b, True)]


@dataclass
class Moeda:
    x: float
    y: float
    dinheiro: bool = False  # senão, é de energia


@dataclass
class Mundo:
    """Uma partida. `passo` anda o tempo e deixa em `eventos` o que aconteceu, para o som e os efeitos."""

    sorte: random.Random = field(default_factory=random.Random)
    largura: float = 760
    niveis: dict[str, int] = field(default_factory=dict)  # das habilidades compradas na loja
    vidas: int = 0
    y: float = 290
    vy: float = 0
    energia: float | None = None
    pontos: int = 0
    dinheiro: int = 0
    salvo: float = 0  # segundos que faltam sem bater
    investida: float = 0  # segundos que faltam
    turbo: int = 0  # canos que faltam destruir
    planando: bool = False
    vivo: bool = True
    andou: float = 0
    canos: list[Cano] = field(default_factory=list)
    moedas: list[Moeda] = field(default_factory=list)
    eventos: list[tuple[str, float, float]] = field(default_factory=list)
    _sacola: list[bool] = field(default_factory=list)

    def __post_init__(self):
        if self.energia is None:
            self.energia = ENERGIA_INICIAL + 30 * self.nivel("tanque")
        self._criar_cano(self.largura + 40)

    def nivel(self, habilidade):
        return self.niveis.get(habilidade, 0)

    @property
    def dificuldade(self):
        """De 0 a 1: chega ao máximo com 40 pontos."""
        return min(1, self.pontos / 40)

    @property
    def turbo_pronto(self):
        return self.energia >= ENERGIA_MAXIMA

    @property
    def velocidade(self):
        base = 190 + 90 * self.dificuldade
        if self.turbo:
            return base * FATOR_TURBO
        return base * (FATOR_INVESTIDA if self.investida > 0 else 1)

    def passo(self, dt, comandos):
        """Anda `dt` segundos."""
        self.eventos.clear()
        if not self.vivo:
            return
        self.salvo = max(0, self.salvo - dt)
        self._mover_passaro(dt, comandos)
        anda = self.velocidade * dt
        self.andou += anda
        for coisa in (*self.canos, *self.moedas):
            coisa.x -= anda
        self.canos = [c for c in self.canos if c.x > -LARGURA_CANO]
        self.moedas = [m for m in self.moedas if m.x > -30]
        while self.canos[-1].x < self.largura + 100:
            self._criar_cano(self.canos[-1].x + DISTANCIA)
        self._puxar_moedas(dt)
        self._pegar_moedas()
        self._bater_nos_canos()
        if self.y > CHAO - RAIO:
            self._cair()

    def _mover_passaro(self, dt, comandos):
        if comandos.investir and self.turbo_pronto and not self.turbo:
            self.energia -= CAMADA
            self.turbo, self.investida = CANOS_DO_TURBO + self.nivel("turbo"), 0
            self.eventos.append(("turbo", PASSARO_X, self.y))
        if self.turbo:
            self._voar_no_turbo(dt)
            return
        self.investida = max(0, self.investida - dt)
        if comandos.investir and not self.investida and self.energia >= CUSTO_INVESTIDA:
            self.energia -= CUSTO_INVESTIDA
            self.investida = DURACAO_INVESTIDA
            self.eventos.append(("investida", PASSARO_X, self.y))
        if self.investida:
            self.vy = 0
            self.planando = False
            return
        if comandos.bater:
            self.vy = IMPULSO
            self.eventos.append(("asas", PASSARO_X, self.y))
        self.vy += GRAVIDADE * dt
        self.planando = comandos.planar and self.vy > 0 and self.energia > 0
        if self.planando:
            self.vy = min(self.vy, QUEDA_PLANANDO)
            self.energia = max(0, self.energia - CUSTO_PLANAR * (1 - 0.25 * self.nivel("planador")) * dt)
        self.y += self.vy * dt
        if self.y < RAIO:  # o teto segura, sem matar
            self.y, self.vy = RAIO, 0

    def _voar_no_turbo(self, dt):
        """Vai em linha reta, corrigindo a altura para sair de frente para o vão depois do último cano."""
        self.vy, self.planando = 0, False
        na_frente = [c for c in self.canos if not c.passou]
        if len(na_frente) > self.turbo:
            seguinte = na_frente[self.turbo]
            falta = (seguinte.topo + seguinte.base) / 2 - self.y
            self.y += max(-420 * dt, min(420 * dt, falta))

    def _criar_cano(self, x):
        abertura = 205 - 35 * self.dificuldade + 10 * self.nivel("folga")
        minimo, maximo = 110 + abertura / 2, CHAO - 70 - abertura / 2
        meio = self.sorte.uniform(minimo, maximo)
        if self.canos:
            anterior = self.canos[-1]
            antes = (anterior.topo + anterior.base) / 2
            meio = min(max(meio, antes - 170), antes + 170)  # sempre dá tempo de chegar
        topo, base = meio - abertura / 2, meio + abertura / 2
        rachado = None
        if self.pontos >= 3 and self.sorte.random() < 0.3:
            # O caminho sem investida continua existindo, só que mais estreito.
            if self.sorte.random() < 0.5:
                topo += 25
                rachado = (topo - ALTURA_RACHADO, topo)
            else:
                base -= 25
                rachado = (base, base + ALTURA_RACHADO)
        self.canos.append(Cano(x, topo, base, rachado))
        if len(self.canos) > 1:
            self._espalhar_moedas(*self.canos[-2:])

    def _espalhar_moedas(self, anterior, seguinte):
        """Solta moedas entre dois canos, só em alturas aonde dá para chegar saindo de um vão e entrando no outro."""
        novas = []
        inicio, fim = anterior.x + LARGURA_CANO, seguinte.x
        for _ in range(self.sorte.choice(QUANTAS_MOEDAS)):
            for _ in range(20):  # se não achar um lugar livre, fica sem esta
                x = self.sorte.uniform(inicio + 40, fim - 40)
                sobra_antes, sobra_depois = SUBIDA * (x - inicio) - 40, SUBIDA * (fim - x) - 40
                alto = max(anterior.topo - sobra_antes, seguinte.topo - sobra_depois, 40)
                baixo = min(anterior.base + sobra_antes, seguinte.base + sobra_depois, CHAO - 40)
                if alto > baixo:
                    continue
                y = self.sorte.uniform(alto, baixo)
                if all(dist((x, y), (outra.x, outra.y)) > 70 for outra in novas):
                    novas.append(Moeda(x, y, self._proxima_e_dinheiro()))
                    break
        self.moedas += novas

    def _proxima_e_dinheiro(self):
        """A cada dez moedas, exatamente sete são de dinheiro, em ordem sorteada."""
        if not self._sacola:
            self._sacola = [True] * 7 + [False] * 3
            self.sorte.shuffle(self._sacola)
        return self._sacola.pop()

    def _puxar_moedas(self, dt):
        """O ímã: as moedas ao alcance voam até o pássaro."""
        alcance = 60 * self.nivel("ima")
        for moeda in self.moedas if alcance else ():
            longe = dist((moeda.x, moeda.y), (PASSARO_X, self.y))
            if 0 < longe < alcance + RAIO:
                parte = min(1, 700 * dt / longe)
                moeda.x += (PASSARO_X - moeda.x) * parte
                moeda.y += (self.y - moeda.y) * parte

    def _pegar_moedas(self):
        for moeda in self.moedas[:]:
            if (moeda.x - PASSARO_X) ** 2 + (moeda.y - self.y) ** 2 <= (RAIO + 14) ** 2:
                self.moedas.remove(moeda)
                if moeda.dinheiro:
                    self.dinheiro += 1 + self.nivel("fortuna")
                else:
                    ganho = ENERGIA_MOEDA if self.energia < CAMADA else ENERGIA_MOEDA / 2
                    self.energia = min(ENERGIA_MAXIMA, self.energia + ganho)
                self.eventos.append(("dinheiro" if moeda.dinheiro else "energia", moeda.x, moeda.y))

    def _bater_nos_canos(self):
        for cano in self.canos:
            if self.turbo and not cano.passou and not cano.destruido and cano.x < PASSARO_X + RAIO:
                cano.destruido = True
                self.pontos += BONUS_RACHADO
                self.eventos.append(("destruiu", cano.x + LARGURA_CANO / 2, self.y))
            for inicio, fim, rachado in cano.partes():
                perto_x = min(max(PASSARO_X, cano.x), cano.x + LARGURA_CANO)
                perto_y = min(max(self.y, inicio), fim)
                if (perto_x - PASSARO_X) ** 2 + (perto_y - self.y) ** 2 >= RAIO**2:
                    continue
                if rachado and self.investida:
                    cano.quebrado = True
                    self.pontos += BONUS_RACHADO
                    self.eventos.append(("quebrou", cano.x + LARGURA_CANO / 2, (inicio + fim) / 2))
                elif self.salvo:
                    self.salvo = max(self.salvo, 0.1)  # não volta a valer no meio de um cano
                else:
                    self._cair()
                    if not self.vivo:
                        return
            if not cano.passou and cano.x + LARGURA_CANO < PASSARO_X - RAIO:
                cano.passou = True
                self.pontos += 1
                self.eventos.append(("ponto", PASSARO_X, self.y))
                if self.turbo:
                    self.turbo -= 1
                    if not self.turbo:
                        self.vy = IMPULSO / 2  # sai do turbo com um pulinho, para retomar o voo

    def _cair(self):
        """Fim da partida, a menos que reste uma vida extra. No chão, quem está salvo só quica."""
        if self.salvo or self.vidas:
            if not self.salvo:
                self.vidas -= 1
                self.salvo = SALVO
                self.eventos.append(("vida", PASSARO_X, self.y))
            self.y, self.vy = min(self.y, CHAO - RAIO), IMPULSO
            return
        self.vivo = False
        self.eventos.append(("fim", PASSARO_X, self.y))
