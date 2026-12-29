"""Tudo que aparece na tela. As imagens ficam em `artes`; o resto é desenhado aqui, em pixel."""

import random
from itertools import pairwise
from pathlib import Path

import pygame

from .gestos import INDICADOR, LIGACOES, POLEGAR
from .loja import HABILIDADES, NIVEL_MAXIMO, VIDAS_MAXIMO
from .mundo import ALTURA, CAMADA, CHAO, CUSTO_INVESTIDA, LARGURA_CANO, PASSARO_X
from .pixel import BRANCO, ICONES, LARANJA, MARROM, desenhar_icone, escrever, placa

ARTES = Path(__file__).parent / "artes"

CONTORNO = (84, 56, 71)
VERDE, AMARELO, VERMELHO = (115, 191, 46), (250, 200, 40), (230, 70, 50)
PALHA, PALHA_ESCURA = (222, 216, 149), (196, 186, 118)
ALTURA_PAINEL = ALTURA - CHAO

LARGURA_LATERAL, ALTURA_LATERAL = 640, 800  # a câmera, ao lado do jogo
CINZA = (150, 140, 110)
AZUL = (90, 175, 220)
# A árvore da loja: o caminho de cada nó, da origem até ele, contado a partir do meio da tela.
ARVORE = {
    "ima": [(0, 392), (-60, 332), (-120, 332), (-120, 280)],
    "tanque": [(0, 392), (0, 260)],
    "planador": [(0, 392), (60, 332), (120, 332), (120, 280)],
    "fortuna": [(-120, 280), (-120, 220), (-170, 170), (-170, 150)],
    "turbo": [(0, 260), (0, 140)],
    "folga": [(120, 280), (120, 220), (170, 170), (170, 150)],
    "vida": [(0, 392), (150, 392)],
}
CORES_RAMO = {"ima": AMARELO, "fortuna": AMARELO, "tanque": VERDE, "turbo": VERDE, "planador": AZUL, "folga": AZUL}
CORES_RAMO["vida"] = VERMELHO
NOMES = {"pinca": "Voar", "aberta": "Planar", "punho": "Investir"}
TECLAS = {"pinca": "Espaço", "aberta": "Shift", "punho": "X"}
_ASAS = (0, 1, 2, 1)


class Desenho:
    """Carrega as artes uma vez. `tela` é a superfície do jogo e muda quando a janela muda de tamanho."""

    def __init__(self):
        self.tela = None
        self.fundo = pygame.transform.scale(self._abrir("background-day", 0), (ALTURA * 288 // 512, ALTURA))
        self.chao = pygame.transform.scale(self._abrir("base", 0), (336, ALTURA_PAINEL))
        self.passaro = [self._abrir(f"yellowbird-{p}flap") for p in ("up", "mid", "down")]
        self.cano = pygame.transform.scale(self._abrir("pipe"), (LARGURA_CANO, CHAO))
        self.cano_invertido = pygame.transform.flip(self.cano, False, True)
        self.rachado = self._rachar(self.cano)
        self.botao = pygame.transform.scale_by(self._abrir("restart"), 2)
        self.moedas = {
            dinheiro: [self._moeda(largura, dinheiro) for largura in (10, 8, 4, 8)] for dinheiro in (True, False)
        }
        self.icones = {(nome, lado): desenhar_icone(nome, lado) for nome in ICONES for lado in (2, 3, 4)}
        self.maos = {nome: pygame.transform.scale_by(self._abrir(f"maos/{nome}"), 2) for nome in ("apontar", *NOMES)}
        self._textos = {}

    @staticmethod
    def _abrir(nome, transparencia=pygame.SRCALPHA):
        """Sem transparência, a imagem é copiada direto, bem mais rápido: serve para o fundo e o chão."""
        imagem = pygame.image.load(ARTES / f"{nome}.png")
        pronta = pygame.Surface(imagem.size, transparencia, 32)
        pronta.blit(imagem, (0, 0))
        return pronta

    @property
    def meio(self):
        return self.tela.width // 2

    @staticmethod
    def _rachar(cano):
        """O corpo do mesmo cano, seco e trincado."""
        pedaco = cano.subsurface((0, 60, LARGURA_CANO, 90)).copy()
        pedaco.fill((235, 170, 95), special_flags=pygame.BLEND_RGB_MULT)
        pedaco.fill((60, 25, 10), special_flags=pygame.BLEND_RGB_ADD)
        for trinca in (
            [(14, 0), (26, 14), (18, 26), (36, 42), (28, 58), (42, 74), (36, 90)],
            [(36, 42), (52, 36), (66, 48)],
            [(62, 0), (54, 16), (52, 36)],
            [(42, 74), (58, 68), (68, 82)],
        ):
            pygame.draw.lines(pedaco, CONTORNO, False, trinca, 3)
        pygame.draw.rect(pedaco, CONTORNO, (4, 0, LARGURA_CANO - 8, 90), 3)
        return pedaco

    @staticmethod
    def _moeda(largura, dinheiro):
        """Uma volta da moeda, em pixels ampliados: amarela é dinheiro, verde com raio é energia."""
        pequena = pygame.Surface((12, 12), pygame.SRCALPHA)
        corpo = pygame.Rect(0, 0, largura, 10)
        corpo.center = (6, 6)
        pygame.draw.ellipse(pequena, CONTORNO, corpo.inflate(2, 2))
        pygame.draw.ellipse(pequena, AMARELO if dinheiro else VERDE, corpo)
        if largura > 5 and not dinheiro:
            for ponto in ((7, 3), (6, 4), (5, 5), (6, 5), (7, 5), (6, 6), (5, 7)):
                pequena.set_at(ponto, BRANCO)
        elif largura > 5:
            pygame.draw.line(pequena, (255, 240, 170), (corpo.x + 2, 4), (corpo.x + 2, 7))
        return pygame.transform.scale(pequena, (26, 26))

    def texto(self, frase, tamanho, centro, contorno=MARROM, **estilo):
        """Escreve centralizado. Guarda as frases prontas, porque quase nunca mudam."""
        chave = (frase, tamanho, contorno, *estilo.items())
        if chave not in self._textos:
            if len(self._textos) > 200:
                self._textos.clear()
            self._textos[chave] = escrever(
                frase, tamanho, contorno=contorno, sombra=estilo.get("sombra", contorno), cor=estilo.get("cor", BRANCO)
            )
        pronta = self._textos[chave]
        self.tela.blit(pronta, pronta.get_rect(center=centro))

    # ---------- Jogo ----------

    def mundo(self, mundo, tempo):
        """Fundo, canos, moedas, chão e pássaro."""
        for x in range(0, self.tela.width, self.fundo.width):
            self.tela.blit(self.fundo, (x, 0))
        for cano in mundo.canos:
            self._desenhar_cano(cano)
        for moeda in mundo.moedas:
            volta = self.moedas[moeda.dinheiro][int(tempo * 8 + moeda.y / 40) % 4]
            self.tela.blit(volta, volta.get_rect(center=(moeda.x, moeda.y)))
        inicio = -(mundo.andou % self.chao.width)
        while inicio < self.tela.width:
            self.tela.blit(self.chao, (inicio, CHAO))
            inicio += self.chao.width
        self._desenhar_passaro(mundo, tempo)

    def _desenhar_cano(self, cano):
        for inicio, fim, rachado in cano.partes():
            if rachado:
                self.tela.blit(self.rachado, (cano.x, inicio))
            elif inicio == 0:
                self.tela.blit(self.cano_invertido, (cano.x, fim - CHAO))
            else:
                self.tela.blit(self.cano, (cano.x, inicio), (0, 0, LARGURA_CANO, fim - inicio))

    def _desenhar_passaro(self, mundo, tempo):
        quadro = 1 if mundo.planando or not mundo.vivo else _ASAS[int(tempo * 12) % 4]
        angulo = 0 if mundo.planando or mundo.investida or mundo.turbo else max(-70, min(20, -mundo.vy * 0.09))
        if mundo.turbo:
            self._chama(mundo, tempo)
        elif mundo.investida:
            for i in (3, 2, 1):  # rastro
                sombra = self.passaro[quadro].copy()
                sombra.set_alpha(150 - 40 * i)
                self.tela.blit(sombra, sombra.get_rect(center=(PASSARO_X - 20 * i, mundo.y)))
        if mundo.salvo and int(tempo * 14) % 2:
            return  # pisca enquanto está salvo
        imagem = pygame.transform.rotate(self.passaro[quadro], angulo)
        self.tela.blit(imagem, imagem.get_rect(center=(PASSARO_X, mundo.y)))

    def _chama(self, mundo, tempo):
        """O rastro do turbo: faixas que tremem atrás do pássaro e um clarão em volta."""
        for i in range(14, 0, -1):
            alto = max(6, 42 - 3 * i) + 6 * (int(tempo * 30 + i) % 2)
            cor = VERMELHO if i > 9 else LARANJA if i > 4 else AMARELO
            pygame.draw.rect(self.tela, cor, (PASSARO_X - 12 * i, mundo.y - alto / 2, 12, alto))
        for lado, cor in ((54, AMARELO), (42, BRANCO)):
            pygame.draw.rect(self.tela, cor, (PASSARO_X - lado / 2, mundo.y - lado / 2 + 6, lado, lado - 12))
            pygame.draw.rect(self.tela, cor, (PASSARO_X - lado / 2 + 6, mundo.y - lado / 2, lado - 12, lado))

    def tremer(self, forca):
        """Balança só o cenário. O chão, a energia e a câmera ficam parados."""
        area = pygame.Rect(0, 0, self.tela.width, CHAO)
        copia = self.tela.subsurface(area).copy()
        self.tela.set_clip(area)
        self.tela.blit(copia, (random.uniform(-forca, forca), random.uniform(-forca, forca)))
        self.tela.set_clip(None)

    def particulas(self, particulas):
        for p in particulas:
            pygame.draw.rect(self.tela, p.cor, (p.x, p.y, p.lado, p.lado))

    def energia(self, mundo, tempo):
        """Duas camadas na mesma barra: a verde e, por cima, a do turbo. A marca é o mínimo para investir."""
        barra = pygame.Rect(self.meio - 200, CHAO + 52, 400, 24)
        if mundo.turbo_pronto:
            tamanho, cor = (5, AMARELO) if int(tempo * 6) % 2 else (5, BRANCO)
            self.texto("Full!", tamanho, (self.meio, CHAO + 33), cor=cor)
        else:
            self.texto("Energia", 3, (self.meio, CHAO + 37), contorno=None, cor=MARROM)
        pygame.draw.rect(self.tela, MARROM, barra.inflate(12, 12))
        pygame.draw.rect(self.tela, BRANCO, barra.inflate(6, 6))
        pygame.draw.rect(self.tela, MARROM, barra)
        tem = VERDE if mundo.energia >= CUSTO_INVESTIDA else VERMELHO
        for energia, cor, y, altura in (
            (min(CAMADA, mundo.energia), tem, barra.y, barra.height),
            (mundo.energia - CAMADA, LARANJA, barra.y, barra.height),
            (mundo.energia - CAMADA, AMARELO, barra.y, 9),
        ):
            largura = round(barra.width * max(0, energia) / CAMADA / 4) * 4
            pygame.draw.rect(self.tela, cor, (barra.x, y, largura, altura))
        marca = barra.x + barra.width * CUSTO_INVESTIDA // CAMADA
        pygame.draw.rect(self.tela, BRANCO, (marca, barra.y, 3, barra.height))

    # ---------- Ao lado do jogo ----------

    def lateral(self, tela, camera, turbo_pronto, no_menu):
        """A câmera grande e os gestos que valem na tela atual. O gesto que a mão está fazendo acende."""
        do_jogo, self.tela = self.tela, tela
        area = tela.get_rect()
        self.tela.fill(PALHA, area)
        for y in range(0, ALTURA_LATERAL, 40):  # quadriculado leve, só para não ficar chapado
            for x in range(area.x + (y // 40 % 2) * 40, area.right, 80):
                self.tela.fill((217, 210, 141), (x, y, 40, 40))
        self.tela.fill(MARROM, (area.x, 0, 6, ALTURA_LATERAL))
        visao = camera.visao
        self._desenhar_camera(camera, visao, pygame.Rect(area.x + 23, 20, 600, 468), no_menu)
        if no_menu:
            self._indicador(area.x + 23, 512, visao)
        else:
            self._gestos(area.x + 23, 512, visao.gesto, turbo_pronto)
        self.tela = do_jogo

    def _desenhar_camera(self, camera, visao, moldura, no_menu):
        quadro = placa(self.tela, moldura, MARROM)
        if visao.imagem is None:
            self.texto("Ligando a câmera" if camera.estado == "ligando" else "Sem câmera", 5, quadro.center)
            if camera.estado == "ausente":
                self.texto("Jogue pelo teclado", 3, (quadro.centerx, quadro.centery + 60))
            return
        altura, largura = visao.imagem.shape[:2]
        escala = max(quadro.w / largura, quadro.h / altura)  # preenche o quadro, sem esticar
        imagem = pygame.image.frombuffer(visao.imagem.tobytes(), (largura, altura), "RGB")
        imagem = pygame.transform.smoothscale(imagem, (round(largura * escala), round(altura * escala)))
        canto = imagem.get_rect(center=quadro.center)
        self.tela.set_clip(quadro)
        self.tela.blit(imagem, canto)
        if visao.pontos:
            self._esqueleto(
                [(canto.x + x * escala, canto.y + y * escala) for x, y in visao.pontos], visao.gesto, no_menu
            )
        self.tela.set_clip(None)
        if visao.fps:
            self.texto(f"{visao.fps:.0f} FPS", 2, (quadro.x + 36, quadro.y + 18))
        if not visao.pontos:
            self.texto("Mostre a mão", 5, (quadro.centerx, quadro.bottom - 45))

    def _esqueleto(self, pontos, gesto, no_menu):
        """Os 21 pontos em quadradinhos. Ficam verdes os da pinça e, nos menus, a ponta que move o cursor."""
        verdes = (INDICADOR,) if no_menu else (POLEGAR, INDICADOR) if gesto == "pinca" else ()
        for a, b in LIGACOES:
            pygame.draw.line(self.tela, BRANCO, pontos[a], pontos[b], 2)
        for i, (x, y) in enumerate(pontos):
            destaque = i in verdes
            lado = 10 if destaque else 6
            pygame.draw.rect(self.tela, MARROM, (x - lado / 2 - 2, y - lado / 2 - 2, lado + 4, lado + 4))
            pygame.draw.rect(self.tela, VERDE if destaque else LARANJA, (x - lado / 2, y - lado / 2, lado, lado))

    def _gestos(self, x, y, gesto, turbo_pronto):
        """No voo, um cartão por gesto."""
        for i, (nome, frase) in enumerate(NOMES.items()):
            turbo = nome == "punho" and turbo_pronto
            cor = LARANJA if nome == gesto else AMARELO if turbo else PALHA_ESCURA
            dentro = placa(self.tela, pygame.Rect(x + i * 204, y, 192, 268), cor)
            self._mao(nome, (dentro.centerx, dentro.y + 84))
            self.texto("Turbo!" if turbo else frase, 4, (dentro.centerx, dentro.y + 184))
            self.texto(TECLAS[nome], 3, (dentro.centerx, dentro.y + 218), contorno=None, cor=MARROM, sombra=None)

    def _indicador(self, x, y, visao):
        """Nos menus só vale o indicador: levantado move o cursor, abaixado clica."""
        dentro = placa(self.tela, pygame.Rect(x, y, 600, 268), PALHA_ESCURA)
        apertado = visao.mao is not None and visao.dedo_abaixado
        for lado, mao, frase, aceso in (
            (-1, "apontar", "Mover", visao.mao is not None and not apertado),
            (1, "punho", "Clicar", apertado),
        ):
            meio = dentro.centerx + lado * dentro.width // 4
            if aceso:
                pygame.draw.rect(
                    self.tela, LARANJA, (meio - dentro.width // 4, dentro.y, dentro.width // 2, dentro.height)
                )
            self._mao(mao, (meio, dentro.y + 84))
            self.texto(frase, 4, (meio, dentro.y + 184))
            dica = "Dedo levantado" if lado < 0 else "Abaixe o dedo"
            self.texto(dica, 3, (meio, dentro.y + 218), contorno=None, cor=MARROM, sombra=None)

    def _mao(self, nome, centro):
        imagem = self.maos[nome]
        self.tela.blit(imagem, imagem.get_rect(center=centro))

    # ---------- Telas ----------

    def botoes(self, estado):
        """Onde ficam os botões de cada tela, na ordem em que o teclado passa por eles."""
        if estado == "inicio":
            return {
                "jogar": pygame.Rect(self.meio - 144, 330, 288, 84),
                "loja": pygame.Rect(self.meio - 144, 430, 288, 72),
            }
        if estado == "fim":
            return {
                "jogar": self.botao.get_rect(center=(self.meio, 456)),
                "loja": pygame.Rect(self.meio - 154, 520, 148, 60),
                "inicio": pygame.Rect(self.meio + 6, 520, 148, 60),
            }
        if estado == "pausa":
            return {
                "continuar": pygame.Rect(self.meio - 144, 300, 288, 78),
                "inicio": pygame.Rect(self.meio - 144, 394, 288, 78),
            }
        if estado != "loja":
            return {}
        nos = {nome: pygame.Rect(0, 0, 92, 92) for nome in ARVORE}  # maiores que o desenho, para acertar fácil
        for nome, area in nos.items():
            area.center = (self.meio + ARVORE[nome][-1][0], ARVORE[nome][-1][1])
        return nos | {
            "inicio": pygame.Rect(self.meio - 154, 534, 148, 56),
            "jogar": pygame.Rect(self.meio + 6, 534, 148, 56),
        }

    def _botao(self, area, frase, tamanho, aceso):
        dentro = placa(self.tela, area, AMARELO if aceso else LARANJA)
        sombra = LARANJA if aceso else (189, 79, 23)
        self.texto(frase, tamanho, dentro.center, contorno=None, sombra=sombra, cor=MARROM if aceso else BRANCO)

    def inicio(self, progresso, com_camera, foco):
        self.texto("Flappy", 11, (self.meio, 82))
        self.texto("Hands", 11, (self.meio, 181))
        self._saldo(progresso, (self.meio, 262))
        botoes = self.botoes("inicio")
        self._botao(botoes["jogar"], "Jogar", 6, foco == "jogar")
        self._botao(botoes["loja"], "Loja", 5, foco == "loja")
        if com_camera:
            self.texto("Aponte com o indicador", 3, (self.meio, 532))
            self.texto("e abaixe o dedo para clicar", 3, (self.meio, 562))
        else:
            self.texto("Espaço voa  Shift plana  X investe", 3, (self.meio, 532))
            self.texto("Setas e Enter escolhem", 3, (self.meio, 562))

    def _saldo(self, progresso, centro):
        """Recorde, dinheiro e vidas numa linha."""
        partes = [("recorde", progresso.recorde), ("moeda", progresso.dinheiro), ("vida", progresso.vidas)]
        for i, (icone, valor) in enumerate(partes):
            x = centro[0] + (i - 1) * 150
            self._icone(icone, 3, (x - 34, centro[1]))
            self.texto(str(valor), 4, (x + 22, centro[1]))

    def _icone(self, nome, lado, centro):
        imagem = self.icones[nome, lado]
        self.tela.blit(imagem, imagem.get_rect(center=centro))

    def placar(self, mundo):
        self.texto(str(mundo.pontos), 9, (self.meio, 62))
        self._icone("moeda", 3, (34, 34))
        self.texto(str(mundo.dinheiro), 4, (86, 34))
        for i in range(mundo.vidas):
            self._icone("vida", 3, (34 + 40 * i, 76))

    def fim(self, mundo, progresso, novo_recorde, foco):
        self.texto("Game over", 8, (self.meio, 92))
        dentro = placa(self.tela, pygame.Rect(self.meio - 160, 150, 320, 210), PALHA)
        linhas = (("Pontos", mundo.pontos), ("Recorde", progresso.recorde), ("Ganhou", mundo.dinheiro))
        for i, (nome, valor) in enumerate((*linhas, ("Total", progresso.dinheiro))):
            y = dentro.y + 26 + 41 * i
            self.texto(nome, 4, (dentro.x + 90, y), contorno=None, cor=MARROM, sombra=PALHA_ESCURA)
            self.texto(str(valor), 4, (dentro.right - 66, y))
            if i > 1:
                self._icone("moeda", 2, (dentro.right - 22, y))
        if novo_recorde:
            self.texto("Novo recorde!", 4, (self.meio, 386), cor=AMARELO)
        botoes = self.botoes("fim")
        self.tela.blit(self.botao, botoes["jogar"])
        if foco == "jogar":
            pygame.draw.rect(self.tela, AMARELO, botoes["jogar"].inflate(8, 8), 6)
        self._botao(botoes["loja"], "Loja", 4, foco == "loja")
        self._botao(botoes["inicio"], "Início", 4, foco == "inicio")

    def loja(self, progresso, foco):
        """A árvore sai do pássaro em três ramos, e cada nó só abre depois do anterior."""
        placa(self.tela, pygame.Rect(self.meio - 236, 26, 472, 580), PALHA)
        self.texto("Loja", 5, (self.meio - 160, 66))
        self._icone("moeda", 3, (self.meio + 112, 65))
        self.texto(str(progresso.dinheiro), 4, (self.meio + 172, 66))
        for grossura in (16, 8):
            for nome, caminho in ARVORE.items():
                cor = MARROM if grossura == 16 else CORES_RAMO[nome] if self._tem(progresso, nome) else CINZA
                pontos = [(self.meio + x, y) for x, y in caminho]
                for a, b in pairwise(pontos):
                    pygame.draw.line(self.tela, cor, a, b, grossura)
                for x, y in pontos:
                    pygame.draw.rect(self.tela, cor, (x - grossura / 2, y - grossura / 2, grossura, grossura))
        raiz = (self.meio, ARVORE["tanque"][0][1])
        self._no(raiz, 46, BRANCO, False)
        self.tela.blit(self.passaro[1], self.passaro[1].get_rect(center=raiz))
        for nome, caminho in ARVORE.items():
            self._habilidade(progresso, nome, (self.meio + caminho[-1][0], caminho[-1][1]), foco == nome)
        self._explicar(progresso, foco)
        botoes = self.botoes("loja")
        self._botao(botoes["inicio"], "Início", 4, foco == "inicio")
        self._botao(botoes["jogar"], "Jogar", 4, foco == "jogar")

    @staticmethod
    def _tem(progresso, item):
        return progresso.vidas if item == "vida" else progresso.niveis.get(item, 0)

    def _no(self, centro, lado, cor, aceso):
        """Um nó redondo em pixels. Aceso, ganha um anel."""
        camadas = [(lado, MARROM), (lado - 8, cor)]
        if aceso:
            camadas = [(lado + 20, MARROM), (lado + 12, BRANCO), *camadas]
        for tamanho, pintura in camadas:
            for corte in (0, 4, 8):
                area = pygame.Rect(0, 0, tamanho - 2 * corte, tamanho - 2 * (8 - corte))
                area.center = centro
                pygame.draw.rect(self.tela, pintura, area)

    def _habilidade(self, progresso, item, centro, aceso):
        """O ícone e, embaixo, os níveis já comprados."""
        tem, liberada = self._tem(progresso, item), progresso.liberada(item)
        self._no(centro, 50, CORES_RAMO[item] if tem else PALHA_ESCURA if liberada else CINZA, aceso)
        self._icone(item if liberada else "cadeado", 3, (centro[0], centro[1] - 2))
        for i in range(VIDAS_MAXIMO if item == "vida" else NIVEL_MAXIMO):
            marca = pygame.Rect(centro[0] - 20 + 14 * i, centro[1] + 21, 12, 12)
            pygame.draw.rect(self.tela, MARROM, marca)
            pygame.draw.rect(self.tela, BRANCO if i < tem else CINZA, marca.inflate(-6, -6))

    def _explicar(self, progresso, foco):
        """O nome do nó apontado, o que ele faz e quanto custa."""
        if foco not in ARVORE:
            self.texto("Escolha uma habilidade", 3, (self.meio, 474), contorno=None, cor=MARROM, sombra=None)
            return
        nome, descricao = "Vida extra", "Salva de uma batida"
        if foco != "vida":
            nome, descricao = HABILIDADES[foco].nome, HABILIDADES[foco].descricao
        preco, cor = progresso.preco(foco), VERMELHO
        if not progresso.liberada(foco):
            aviso = f"Compre {HABILIDADES[HABILIDADES[foco].precisa].nome} antes"
        elif preco is None:
            aviso, cor = "Já está no máximo", MARROM
        elif preco > progresso.dinheiro:
            aviso = f"Custa {preco}, faltam {preco - progresso.dinheiro}"
        else:
            aviso, cor = f"Comprar por {preco}", MARROM
        self.texto(nome, 4, (self.meio, 446))
        self.texto(descricao, 3, (self.meio, 480), contorno=None, cor=MARROM, sombra=None)
        self.texto(aviso, 3, (self.meio, 510), contorno=None, cor=cor, sombra=None)

    def cursor(self, posicao, apertando):
        """A mãozinha que anda pelos menus."""
        mao = self.icones["cursor", 3 if apertando else 4]
        self.tela.blit(mao, (posicao[0] - mao.width * 0.25, posicao[1] - 4))

    def pausa(self, foco):
        self.texto("Pausado", 9, (self.meio, 230))
        botoes = self.botoes("pausa")
        self._botao(botoes["continuar"], "Continuar", 5, foco == "continuar")
        self._botao(botoes["inicio"], "Início", 5, foco == "inicio")
