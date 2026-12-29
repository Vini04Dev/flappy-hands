# Flappy Hands

Flappy Bird played with your hand in front of the webcam. MediaPipe tracks 21 points of the hand, and each gesture controls the bird. The game fills any window size, with the camera beside it and the current gesture highlighted.

<img src="docs/gameplay.gif" width="560" alt="Gameplay in keyboard mode: the shop, then the bird collects coins and uses the turbo to destroy three pipes">

**[Play in the browser](https://vini04dev.github.io/flappy-hands/)** with mouse and keyboard, no camera needed.

## How to play

| Gesture | Action | Keyboard |
|---|---|---|
| Pinch with thumb and index finger, other three closed | Flap | Space |
| Open hand, thumb apart | Glide, spending energy | Shift |
| Fist | Dash, smashing cracked pipes for 2 bonus points | X |
| Fist, with the bar at **FULL!** | Turbo, destroying the next 3 pipes | X |
| Raised index finger, then lowered | Click, in the menus | Enter |

Green coins refill the energy bar, which has two layers: filling both unlocks the turbo. Yellow coins are money, kept between games and spent in the shop. The game gets faster and the gaps get smaller up to 40 points. `P` pauses, `M` mutes, `F11` goes full screen and `Esc` goes back.

### Shop

Yellow coins buy skills in a tree. In the menus, the hand moves the cursor like a mouse and lowering the index finger clicks. Every other gesture is ignored there, and clicking is ignored during the flight. The mouse and the arrow keys also work.

| Branch | First skill | Second skill |
|---|---|---|
| Coins | Magnet pulls coins from farther away | Yellow coins are worth more |
| Energy | Start with more energy | Turbo destroys one more pipe per level |
| Flight | Gliding costs less | Wider gaps |

Each skill has three levels, and extra lives save the bird from a crash.

The in-game text is in Brazilian Portuguese.

## Running

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Vini04Dev/flappy-hands.git
cd flappy-hands
pip install -r requirements.txt
python -m flappy
```

On Windows, you can double-click `jogar.bat` instead: it installs everything the first time and opens the game.

| Option | Purpose |
|---|---|
| `python -m flappy --teclado` | Keyboard only, without turning the camera on |
| `python -m flappy --camera 1` | Uses another webcam |
| `python -m unittest discover testes` | Runs the tests |

The video is processed on your computer. Nothing is recorded or sent anywhere.

## How it works

- **Works at any distance.** Finger distances are measured relative to the size of the palm, so the pinch behaves the same near or far from the camera, with either hand.
- **Quick pinches all count.** The reader follows the back-and-forth of the fingers instead of waiting for them to fully open. The fist has to last a few frames, so a pinch is not mistaken for it.
- **The hand as a mouse.** The cursor follows how far the hand moves, measured in palms, so it works anywhere in the image. A click needs the index finger to bend: when the hand just moves, the finger looks shorter but stays straight. A [One Euro filter](https://gery.casiez.net/1euro/) removes the jitter without adding lag.
- **The camera never freezes the game.** Capture and detection run in their own thread, while the physics advances in fixed steps.
- **The same code runs in the browser.** [Pyodide](https://pyodide.org) runs Python and pygame-ce in WebAssembly. Only the window is replaced, and progress goes to the browser's storage.
- **Rules are independent of the screen.** Physics, pipes and energy are tested without opening a window.

| File | Contents |
|---|---|
| `flappy/gestos.py` | Turns hand landmarks into gestures |
| `flappy/cursor.py` | Turns the hand into a mouse for the menus |
| `flappy/camera.py` | Webcam and hand detection |
| `flappy/mundo.py` | Game rules |
| `flappy/desenho.py`, `flappy/pixel.py`, `flappy/sons.py` | Drawing, pixel lettering and sound effects |
| `flappy/loja.py` | Skills, prices and saved progress |
| `flappy/janela.py` | Window that adapts to any screen |
| `flappy/jogo.py` | Main loop |
| `index.html`, `web/` | Browser version |

## Background and credits

It started in June 2026 as an assignment at the Federal University of Lavras (UFLA), taught by Professor Diego Saqui. In December the code was rewritten, with new mechanics, sound and tests.

- The first version was based on [python-flappybird](https://github.com/filhoweuler/python-flappybird), by Weuler Borges
- Original sprites from [FlapPyBird](https://github.com/sourabhv/FlapPyBird), some of them edited
- Gesture drawings based on [Noto Emoji](https://github.com/googlefonts/noto-emoji) (Apache 2.0), turned into pixel art
- Hand detection model by [Google MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)

Made by [Vinícius Santos](https://github.com/Vini04Dev).
