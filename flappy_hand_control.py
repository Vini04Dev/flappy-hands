import pygame, random, cv2, mediapipe as mp  # importa as bibliotecas necessárias
from pygame.locals import *  # importa constantes do pygame

# ============================================================
# CONFIGURAÇÕES DO JOGO
# ============================================================
SCREEN_WIDTH = 400  # largura da tela do jogo
SCREEN_HEIGHT = 800  # altura da tela do jogo
SPEED = 10  # velocidade inicial do pássaro ao bater asas
GRAVITY = 1  # força da gravidade aplicada a cada frame
GAME_SPEED = 10  # velocidade de deslocamento dos canos e chão

GROUND_WIDTH = 2 * SCREEN_WIDTH  # largura do chão (duas telas para efeito infinito)
GROUND_HEIGHT = 100  # altura do chão

PIPE_WIDTH = 80  # largura dos canos
PIPE_HEIGHT = 500  # altura dos canos
PIPE_GAP = 200  # espaço entre o cano de cima e o de baixo

# ============================================================
# CONFIGURAÇÕES DA DETECÇÃO DE MÃOS
# ============================================================
DISTANCIA_LIMIAR = 0.05  # distância mínima entre polegar e indicador para ativar o flap

# ============================================================
# CONFIGURAÇÃO DO MEDIAPIPE
# ============================================================
BaseOptions = mp.tasks.BaseOptions  # classe base para configuração do modelo
HandLandmarker = mp.tasks.vision.HandLandmarker  # classe para detecção de mãos
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions  # opções de configuração
VisionRunningMode = mp.tasks.vision.RunningMode  # modo de execução

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),  # caminho do modelo
    running_mode=VisionRunningMode.IMAGE,  # processa cada frame como imagem
    num_hands=1  # detecta apenas uma mão
)

landmarker = HandLandmarker.create_from_options(options)  # cria o detector de mãos

# conexões da mão (esqueleto)
CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),  # polegar
    (0, 5), (5, 6), (6, 7), (7, 8),  # indicador
    (5, 9), (9, 10), (10, 11), (11, 12),  # médio
    (9, 13), (13, 14), (14, 15), (15, 16),  # anelar
    (13, 17), (17, 18), (18, 19), (19, 20),  # mínimo
    (0, 17)  # base da palma
]

# ============================================================
# FUNÇÃO PARA DETECTAR DEDOS LEVANTADOS
# ============================================================
def dedos_levantados(hand_landmarks):
    """retorna uma lista com true para cada dedo levantado"""
    dedos = []  # lista que armazena o estado de cada dedo
    
    # verifica os dedos: indicador (8), médio (12), anelar (16), mínimo (20)
    for ponta_dedo in [8, 12, 16, 20]:
        # se a ponta do dedo está acima da articulação, o dedo está levantado
        if hand_landmarks[ponta_dedo].y < hand_landmarks[ponta_dedo - 2].y:
            dedos.append(True)  # dedo levantado
        else:
            dedos.append(False)  # dedo abaixado
    
    # verifica o polegar (4) - usa a posição x (para mão direita)
    if hand_landmarks[4].x < hand_landmarks[3].x:
        dedos.insert(0, True)  # polegar levantado
    else:
        dedos.insert(0, False)  # polegar abaixado
    
    return dedos  # retorna lista com 5 valores

# ============================================================
# CLASSE DO PÁSSARO
# ============================================================
class Bird(pygame.sprite.Sprite):
    def __init__(self):
        pygame.sprite.Sprite.__init__(self)  # inicializa o sprite
        
        # carrega as três imagens do pássaro
        self.images = [
            pygame.image.load('yellowbird-upflap.png').convert_alpha(),
            pygame.image.load('yellowbird-midflap.png').convert_alpha(),
            pygame.image.load('yellowbird-downflap.png').convert_alpha()
        ]
        
        self.speed = SPEED  # velocidade atual
        self.current_image = 0  # índice da imagem atual
        self.image = pygame.image.load('yellowbird-upflap.png').convert_alpha()  # imagem inicial
        self.mask = pygame.mask.from_surface(self.image)  # máscara para colisão
        self.rect = self.image.get_rect()  # retângulo do pássaro
        self.rect[0] = SCREEN_WIDTH / 2  # posição x (centro)
        self.rect[1] = SCREEN_HEIGHT / 2  # posição y (meio)

    def update(self):
        # animação: alterna entre as três imagens
        self.current_image = (self.current_image + 1) % 3
        self.image = self.images[self.current_image]
        
        self.speed += GRAVITY  # aplica a gravidade
        self.rect[1] += self.speed  # atualiza a posição y
    
    def bump(self):
        self.speed = -SPEED  # faz o pássaro subir

    def reset(self):
        """reseta o pássaro para a posição inicial"""
        self.rect[0] = SCREEN_WIDTH / 2  # volta para o centro x
        self.rect[1] = SCREEN_HEIGHT / 2  # volta para o centro y
        self.speed = SPEED  # restaura a velocidade

# ============================================================
# CLASSE DOS CANOS
# ============================================================
class Pipe(pygame.sprite.Sprite):
    def __init__(self, inverted, xpos, ysize):
        pygame.sprite.Sprite.__init__(self)  # inicializa o sprite
        
        self.image = pygame.image.load('pipe.png').convert_alpha()  # carrega a imagem
        self.image = pygame.transform.scale(self.image, (PIPE_WIDTH, PIPE_HEIGHT))  # redimensiona
        
        self.rect = self.image.get_rect()  # retângulo do cano
        self.rect[0] = xpos  # posição x
        
        if inverted:  # se for o cano de cima
            self.image = pygame.transform.flip(self.image, False, True)  # vira a imagem
            self.rect[1] = - (self.rect[3] - ysize)  # posiciona no topo
        else:  # cano de baixo
            self.rect[1] = SCREEN_HEIGHT - ysize  # posiciona na parte de baixo
        
        self.mask = pygame.mask.from_surface(self.image)  # máscara para colisão

    def update(self):
        self.rect[0] -= GAME_SPEED  # move o cano para a esquerda

# ============================================================
# CLASSE DO CHÃO
# ============================================================
class Ground(pygame.sprite.Sprite):
    def __init__(self, xpos):
        pygame.sprite.Sprite.__init__(self)  # inicializa o sprite
        
        self.image = pygame.image.load('base.png').convert_alpha()  # carrega a imagem
        self.image = pygame.transform.scale(self.image, (GROUND_WIDTH, GROUND_HEIGHT))  # redimensiona
        
        self.mask = pygame.mask.from_surface(self.image)  # máscara para colisão
        self.rect = self.image.get_rect()  # retângulo do chão
        self.rect[0] = xpos  # posição x
        self.rect[1] = SCREEN_HEIGHT - GROUND_HEIGHT  # posição y (parte inferior)
    
    def update(self):
        self.rect[0] -= GAME_SPEED  # move o chão para a esquerda

# ============================================================
# CLASSE DO BOTÃO RESTART
# ============================================================
class Button:
    def __init__(self, x, y):
        self.image = pygame.image.load('restart.png').convert_alpha()  # carrega a imagem
        self.image = pygame.transform.scale(self.image, (180, 75))  # redimensiona
        self.rect = self.image.get_rect()  # retângulo do botão
        self.rect.center = (x, y)  # centraliza na posição
        self.visible = False  # começa invisível
    
    def draw(self, screen):
        if self.visible:  # se estiver visível
            screen.blit(self.image, self.rect)  # desenha na tela
    
    def show(self):
        self.visible = True  # torna visível
    
    def hide(self):
        self.visible = False  # esconde

# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================
def is_off_screen(sprite):
    return sprite.rect[0] < -(sprite.rect[2])  # verifica se saiu da tela pela esquerda

def get_random_pipes(xpos):
    size = random.randint(100, 300)  # altura aleatória
    pipe = Pipe(False, xpos, size)  # cria o cano de baixo
    pipe_inverted = Pipe(True, xpos, SCREEN_HEIGHT - size - PIPE_GAP)  # cria o cano de cima
    return (pipe, pipe_inverted)  # retorna os dois

def processar_mao(frame, modo_jogo):
    """
    processa a imagem da webcam e retorna informações da mão
    modo_jogo: true = jogo ativo, false = game over
    """
    # converte bgr para rgb
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)  # cria objeto mediapipe
    
    resultado = landmarker.detect(mp_image)  # detecta as mãos
    
    if not resultado.hand_landmarks:  # se não encontrou mão
        return frame, None, None, None  # retorna sem modificações
    
    hand_landmarks = resultado.hand_landmarks[0]  # pega a primeira mão
    altura, largura = frame.shape[:2]  # dimensões da imagem
    
    # converte coordenadas normalizadas para pixels
    pontos = []  # lista de pontos em pixels
    for landmark in hand_landmarks:
        x = int(landmark.x * largura)  # converte x
        y = int(landmark.y * altura)  # converte y
        pontos.append((x, y))  # adiciona à lista
    
    # desenha o esqueleto completo da mão
    for ponto_inicial, ponto_final in CONNECTIONS:
        cv2.line(frame, pontos[ponto_inicial], pontos[ponto_final], (255, 255, 255), 2)
    
    # calcula distância entre polegar e indicador
    thumb_tip = hand_landmarks[4]  # ponta do polegar
    index_tip = hand_landmarks[8]  # ponta do indicador
    
    # distância euclidiana
    distancia = ((thumb_tip.x - index_tip.x) ** 2 + 
                 (thumb_tip.y - index_tip.y) ** 2) ** 0.5
    
    # desenha os landmarks
    for i, (x, y) in enumerate(pontos):
        # se for polegar (4) ou indicador (8)
        if i == 4 or i == 8:
            # só fica verde se o jogo estiver ativo
            if distancia < DISTANCIA_LIMIAR and modo_jogo:
                cor = (0, 255, 0)  # verde
                raio = 8  # maior
            else:
                cor = (0, 0, 255)  # vermelho
                raio = 5  # normal
        else:  # outros dedos
            cor = (0, 0, 255)  # vermelho
            raio = 5  # normal
        
        cv2.circle(frame, (x, y), raio, cor, -1)  # desenha o ponto
    
    # detecta dedos levantados
    dedos = dedos_levantados(hand_landmarks)
    
    # mostra informações na tela da câmera
    if modo_jogo:  # se está jogando
        # mostra a distância
        cv2.putText(frame, f"Distancia: {distancia:.3f}", (10, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # mostra quais dedos estão levantados
        nomes_dedos = ["P", "I", "M", "A", "L"]
        texto_dedos = ""
        for i, levantado in enumerate(dedos):
            if levantado:
                texto_dedos += f"{nomes_dedos[i]} "
        cv2.putText(frame, f"Dedos: {texto_dedos}", (10, 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        
        # mostra flap se detectado
        if distancia < DISTANCIA_LIMIAR:
            cv2.putText(frame, "FLAP!", (largura - 100, 50), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
    else:  # se está em game over
        # mostra instrução para restart
        cv2.putText(frame, "GAME OVER", (largura//2 - 100, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
        cv2.putText(frame, "Mostre 2 dedos (I + M) para reiniciar", (10, altura - 20), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    
    return frame, distancia, dedos, hand_landmarks  # retorna as informações

# ============================================================
# FUNÇÃO PARA REINICIAR O JOGO
# ============================================================
def reset_game(bird, pipe_group, ground_group):
    """reseta todas as variáveis do jogo"""
    bird.reset()  # reseta o pássaro
    
    pipe_group.empty()  # remove todos os canos
    # cria novos canos
    for i in range(2):
        pipes = get_random_pipes(SCREEN_WIDTH * i + 800)
        pipe_group.add(pipes[0])  # cano de baixo
        pipe_group.add(pipes[1])  # cano de cima
    
    ground_group.empty()  # remove todos os chãos
    # cria novos chãos
    for i in range(2):
        ground = Ground(GROUND_WIDTH * i)
        ground_group.add(ground)

# ============================================================
# INICIALIZAÇÃO
# ============================================================

pygame.init()  # inicializa o pygame
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))  # cria a janela
pygame.display.set_caption("Flappy Bird - Controle por Mão")  # título da janela

BACKGROUND = pygame.image.load('background-day.png').convert_alpha()  # carrega o fundo
BACKGROUND = pygame.transform.scale(BACKGROUND, (SCREEN_WIDTH, SCREEN_HEIGHT))  # redimensiona

# ============================================================
# INICIALIZA A CÂMERA
# ============================================================
camera = cv2.VideoCapture(0)  # abre a webcam
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)  # largura da captura
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)  # altura da captura

# ============================================================
# CRIA GRUPOS DE SPRITES
# ============================================================

bird_group = pygame.sprite.Group()  # grupo do pássaro
bird = Bird()  # cria o pássaro
bird_group.add(bird)  # adiciona ao grupo

ground_group = pygame.sprite.Group()  # grupo do chão
for i in range(2):  # cria dois chãos
    ground = Ground(GROUND_WIDTH * i)
    ground_group.add(ground)

pipe_group = pygame.sprite.Group()  # grupo dos canos
for i in range(2):  # cria dois pares de canos
    pipes = get_random_pipes(SCREEN_WIDTH * i + 800)
    pipe_group.add(pipes[0])  # cano de baixo
    pipe_group.add(pipes[1])  # cano de cima

restart_button = Button(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)  # botão de restart no centro

# ============================================================
# VARIÁVEIS DE CONTROLE
# ============================================================
clock = pygame.time.Clock()  # relógio para controlar fps
flap_anterior = False  # evita múltiplos flaps
jogo_ativo = True  # controla se o jogo está rodando
game_over = False  # indica se o jogo acabou
restart_gesto_anterior = False  # evita múltiplos restarts
modo_jogo = True  # true = jogando, false = game over

# ============================================================
# LOOP PRINCIPAL DO JOGO
# ============================================================
while True:  # loop infinito
    clock.tick(30)  # limita a 30 fps
    
    # ============================================================
    # EVENTOS DO PYGAME
    # ============================================================
    for event in pygame.event.get():  # percorre todos os eventos
        if event.type == QUIT:  # se clicou no x
            pygame.quit()  # finaliza o pygame
            camera.release()  # libera a câmera
            cv2.destroyAllWindows()  # fecha as janelas
            exit()  # sai do programa
        
        if event.type == KEYDOWN:  # se pressionou uma tecla
            if event.key == K_SPACE and jogo_ativo and not game_over:  # espaço
                bird.bump()  # faz o pássaro voar
            if event.key == K_r and game_over:  # r e game over
                reset_game(bird, pipe_group, ground_group)  # reinicia
                game_over = False  # sai do game over
                restart_button.hide()  # esconde o botão
                jogo_ativo = True  # ativa o jogo
                modo_jogo = True  # volta para o modo jogo
    
    # ============================================================
    # CAPTURA E PROCESSA A IMAGEM DA WEBCAM
    # ============================================================
    sucesso, frame = camera.read()  # captura um frame
    if sucesso:  # se conseguiu
        # processa a imagem passando o modo_jogo
        frame, distancia, dedos, hand_landmarks = processar_mao(frame, modo_jogo)
        cv2.imshow('Camera - Flappy Bird', frame)  # mostra a imagem
        cv2.waitKey(1)  # atualiza a janela
    
    # ============================================================
    # LÓGICA DO JOGO (SÓ EXECUTA SE O JOGO ESTIVER ATIVO)
    # ============================================================
    if jogo_ativo and not game_over:
        # controle por gesto de pinça
        if sucesso and hand_landmarks is not None:
            gesto_flap = distancia < DISTANCIA_LIMIAR if distancia is not None else False
            
            if gesto_flap and not flap_anterior:  # se é flap e não era antes
                bird.bump()  # faz o pássaro voar
            
            flap_anterior = gesto_flap  # atualiza o estado anterior
        
        # atualização dos sprites
        if is_off_screen(ground_group.sprites()[0]):  # se o chão saiu
            ground_group.remove(ground_group.sprites()[0])  # remove
            new_ground = Ground(GROUND_WIDTH - 20)  # cria novo
            ground_group.add(new_ground)  # adiciona
        
        if is_off_screen(pipe_group.sprites()[0]):  # se o cano saiu
            pipe_group.remove(pipe_group.sprites()[0])  # remove cano de cima
            pipe_group.remove(pipe_group.sprites()[0])  # remove cano de baixo
            pipes = get_random_pipes(SCREEN_WIDTH * 2)  # gera novos
            pipe_group.add(pipes[0])  # adiciona cano de baixo
            pipe_group.add(pipes[1])  # adiciona cano de cima
        
        bird_group.update()  # atualiza o pássaro
        ground_group.update()  # atualiza o chão
        pipe_group.update()  # atualiza os canos
        
        # verifica colisões
        if (pygame.sprite.groupcollide(bird_group, ground_group, False, False, pygame.sprite.collide_mask) or
            pygame.sprite.groupcollide(bird_group, pipe_group, False, False, pygame.sprite.collide_mask)):
            game_over = True  # ativa game over
            jogo_ativo = False  # desativa o jogo
            modo_jogo = False  # muda para modo game over
            restart_button.show()  # mostra o botão
    
    # ============================================================
    # LÓGICA DE RESTART (SÓ EXECUTA NO GAME OVER)
    # ============================================================
    if game_over:
        # verifica se mostrou 2 dedos (indicador e médio)
        if sucesso and hand_landmarks is not None and dedos is not None:
            # dedos[1] = indicador, dedos[2] = médio
            # só indicador e médio levantados
            gesto_restart = dedos[1] and dedos[2] and not dedos[0] and not dedos[3] and not dedos[4]
            
            if gesto_restart and not restart_gesto_anterior:  # se fez o gesto
                reset_game(bird, pipe_group, ground_group)  # reinicia
                game_over = False  # sai do game over
                restart_button.hide()  # esconde o botão
                jogo_ativo = True  # ativa o jogo
                modo_jogo = True  # volta para o modo jogo
                flap_anterior = False  # reseta o controle de flap
            
            restart_gesto_anterior = gesto_restart  # atualiza o estado
    
    # ============================================================
    # DESENHO
    # ============================================================
    screen.blit(BACKGROUND, (0, 0))  # desenha o fundo
    
    if not game_over:  # se não acabou
        bird_group.draw(screen)  # desenha o pássaro
        pipe_group.draw(screen)  # desenha os canos
        ground_group.draw(screen)  # desenha o chão
    else:  # se acabou
        bird_group.draw(screen)  # desenha o pássaro
        pipe_group.draw(screen)  # desenha os canos
        ground_group.draw(screen)  # desenha o chão
        restart_button.draw(screen)  # desenha o botão
    
    pygame.display.update()  # atualiza a tela

# ============================================================
# ENCERRAMENTO
# ============================================================
camera.release()  # libera a câmera
cv2.destroyAllWindows()  # fecha as janelas
pygame.quit()  # finaliza o pygame