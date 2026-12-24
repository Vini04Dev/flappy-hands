"""Câmera e detecção da mão em segundo plano: se a detecção atrasa, o jogo não trava junto."""

import os
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .cursor import Apontador, Suavizador
from .gestos import Leitor

MODELO = Path(__file__).parent / "modelo" / "hand_landmarker.task"
LARGURA, ALTURA = 640, 480


@dataclass
class Visao:
    """O último quadro visto: imagem espelhada em RGB, pontos em pixels, o gesto e o cursor dos menus."""

    imagem: object = None
    pontos: list | None = None
    gesto: str | None = None
    mao: tuple | None = None  # o miolo da mão, que move o cursor
    palma: float = 1
    dedo_abaixado: bool = False
    pulou: bool = False  # a mão reapareceu em outro lugar
    velocidade: tuple = (0, 0)  # da mão, em pixels por segundo
    quando: float = 0
    fps: float = 0


class Camera:
    """Lê a webcam numa thread. Nenhuma imagem é gravada nem sai do computador."""

    def __init__(self, indice=0):
        self.estado = "ligando"  # ligando, pronta ou ausente
        self.visao = Visao()
        self._comandos = set()
        self._trava = threading.Lock()
        self._parar = threading.Event()
        self._thread = threading.Thread(target=self._rodar, args=(indice,), daemon=True)
        self._thread.start()

    def comandos(self):
        """Entrega e esvazia os comandos que chegaram desde a última chamada."""
        with self._trava:
            novos, self._comandos = self._comandos, set()
        return novos

    def fechar(self):
        self._parar.set()
        self._thread.join(timeout=3)

    def _rodar(self, indice):
        try:
            self._ler_camera(indice)
        except Exception as falha:  # noqa: BLE001 - sem câmera ou sem detector, o jogo segue no teclado
            print(f"Câmera indisponível: {falha}", file=sys.stderr)
        finally:
            self.visao = Visao()
            self.estado = "ausente"

    def _ler_camera(self, indice):
        # Sem isto, abrir a câmera pelo Media Foundation pode levar vários segundos.
        os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")
        import cv2
        import mediapipe as mp

        visao = mp.tasks.vision
        opcoes = visao.HandLandmarkerOptions(
            # Lido como bytes porque o detector não abre caminhos com acento no Windows.
            base_options=mp.tasks.BaseOptions(model_asset_buffer=MODELO.read_bytes()),
            running_mode=visao.RunningMode.VIDEO,
            num_hands=1,
            # Baixos para não largar a mão quando ela borra num movimento rápido, e achar logo de novo.
            min_hand_detection_confidence=0.3,
            min_hand_presence_confidence=0.3,
            min_tracking_confidence=0.3,
        )
        captura = _abrir(cv2, indice)
        try:
            apontador, suavizador, fps, antes = Apontador(), Suavizador(), 0, time.perf_counter()
            leitor, inicio, ultimo, falhas = Leitor(), time.monotonic(), -1, 0
            with visao.HandLandmarker.create_from_options(opcoes) as detector:
                while not self._parar.is_set():
                    leu, quadro = captura.read()
                    if not leu:
                        falhas += 1
                        if falhas > 30:
                            raise RuntimeError("a webcam parou de responder")
                        time.sleep(0.03)
                        continue
                    falhas = 0
                    agora = time.perf_counter()
                    fps, antes = fps + 0.1 * (1 / max(1e-3, agora - antes) - fps), agora
                    imagem = cv2.cvtColor(cv2.flip(quadro, 1), cv2.COLOR_BGR2RGB)
                    # O modo de vídeo exige um tempo sempre maior que o anterior.
                    ultimo = max(ultimo + 1, int((time.monotonic() - inicio) * 1000))
                    achado = detector.detect_for_video(
                        mp.Image(image_format=mp.ImageFormat.SRGB, data=imagem), ultimo
                    ).hand_landmarks
                    altura, largura = imagem.shape[:2]
                    pontos = [(p.x * largura, p.y * altura) for p in achado[0]] if achado else None
                    novos = leitor.ler(pontos) | apontador.ler(pontos)
                    if apontador.pulou:
                        suavizador.esquecer()
                    if apontador.lugar:
                        suavizador.passar(apontador.lugar, agora)
                    else:
                        suavizador.esquecer()
                    self.visao = Visao(
                        imagem,
                        pontos,
                        leitor.gesto,
                        suavizador.lugar,
                        apontador.palma,
                        apontador.abaixado,
                        apontador.pulou,
                        suavizador.velocidade,
                        time.perf_counter(),
                        fps,
                    )
                    with self._trava:
                        self._comandos |= novos
                    self.estado = "pronta"
        finally:
            captura.release()


def _abrir(cv2, indice):
    """Abre a webcam pelo primeiro caminho que entrega imagem.

    No Windows, o Media Foundation vem antes: na webcam em que medi, deu 30 quadros por segundo
    contra cerca de 20 a 28 do DirectShow.
    """
    for caminho in (cv2.CAP_MSMF, cv2.CAP_DSHOW) if sys.platform == "win32" else (cv2.CAP_ANY,):
        captura = cv2.VideoCapture(indice, caminho)
        captura.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA)
        captura.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA)
        captura.set(cv2.CAP_PROP_FPS, 30)
        if captura.isOpened() and any(captura.read()[0] for _ in range(5)):
            return captura
        captura.release()
    raise RuntimeError("nenhuma webcam respondeu")
