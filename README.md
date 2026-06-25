# Flappy Bird - Controle por Mao
# Discente: Sergio Vinicius Santos
# Docente: Diego Saqui

# Universidade Federal de Lavras

Flappy Bird controlado por gestos da mao usando webcam.

# Bibliotecas Necessarias

Instale as bibliotecas antes de executar o jogo:

pip install opencv-python mediapipe pygame

# Como Jogar

Voar: Aproxime o polegar do indicador (gesto de pinça)
Reiniciar: Mostre 2 dedos (indicador e medio) quando o jogo acabar
Se quiser jogar no teclado: Espaco para voar, R para reiniciar

# Como Executar

1. Abra o terminal
2. Navegue ate a pasta do jogo:

cd python-flappybird-master

3. Execute o jogo:

python flappy_hand_control.py

# Arquivos Necessarios

Certifique-se que estes arquivos estao na mesma pasta:
- yellowbird-upflap.png
- yellowbird-midflap.png
- yellowbird-downflap.png
- pipe.png
- base.png
- background-day.png
- restart.png
- hand_landmarker.task

# Como Funciona

- A webcam detecta sua mao em tempo real
- O esqueleto da mao e desenhado na tela da camera
- Polegar e indicador ficam verdes quando se aproximam
- O passaro voa quando os dedos se tocam
- Game over ativado por colisao com canos ou chao
- Reinicio com gesto de 2 dedos ou R

 # Personalizacao (opcional)

Ajuste a sensibilidade do gesto em DISTANCIA_LIMIAR no codigo:

DISTANCIA_LIMIAR = 0.05

diminua para menos sensivel, aumente para mais sensivel