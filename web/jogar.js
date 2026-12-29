// Roda o jogo em Python dentro do navegador, com o Pyodide. O código é o mesmo da versão de computador.
import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';

const MODULOS = ['__init__', 'camera', 'cursor', 'desenho', 'gestos', 'jogo', 'loja', 'mundo', 'pixel', 'sons'];
const ARTES = [
  'background-day', 'base', 'pipe', 'restart', 'yellowbird-downflap', 'yellowbird-midflap', 'yellowbird-upflap',
  'maos/aberta', 'maos/apontar', 'maos/pinca', 'maos/punho'
];
const canvas = document.querySelector('canvas');
const barra = document.querySelector('.barra');

// A barra anda conforme cada parte chega
let chegaram = 0;
const partes = 3 + MODULOS.length + ARTES.length + 2;
function contar(espera) {
  return espera.then(valor => {
    barra.style.setProperty('--pronto', ++chegaram / partes);
    return valor;
  });
}

async function baixar(python, origem, destino) {
  const resposta = await fetch(origem);
  if (!resposta.ok) throw new Error(`${origem}: ${resposta.status}`);
  python.FS.writeFile(destino, new Uint8Array(await resposta.arrayBuffer()));
}

async function preparar() {
  const python = await contar(loadPyodide());
  python.FS.mkdirTree('/jogo/flappy/artes/maos');
  await Promise.all([
    contar(python.loadPackage('numpy')),
    contar(python.loadPackage('pygame-ce')),
    ...MODULOS.map(nome => contar(baixar(python, `flappy/${nome}.py`, `/jogo/flappy/${nome}.py`))),
    ...ARTES.map(nome => contar(baixar(python, `flappy/artes/${nome}.png`, `/jogo/flappy/artes/${nome}.png`))),
    ...['janela', 'inicio'].map(nome => contar(baixar(python, `web/${nome}.py`, `/jogo/${nome}.py`)))
  ]);
  python.canvas.setCanvas2D(canvas);
  python.runPython('import sys; sys.path.insert(0, "/jogo")');
  return python;
}

function jogar(python) {
  const jogo = python.pyimport('inicio').jogo;
  let antes = performance.now();
  const quadro = agora => {
    jogo.quadro(Math.max(0, agora - antes) / 1000);
    antes = agora;
    requestAnimationFrame(quadro);
  };
  requestAnimationFrame(quadro);
  addEventListener('resize', () => jogo.redimensionar());
  document.addEventListener('visibilitychange', () => document.hidden && jogo.pausar());
  document.body.classList.add('jogando');
  canvas.focus();
}

// Botões de toque: valem como as teclas do teclado.
for (const tecla of document.querySelectorAll('[data-codigo]')) {
  const enviar = tipo => evento => {
    evento.preventDefault();
    const { codigo, tecla: key, numero } = tecla.dataset;
    canvas.dispatchEvent(new KeyboardEvent(tipo, { code: codigo, key, keyCode: +numero, bubbles: true }));
  };
  tecla.addEventListener('pointerdown', enviar('keydown'));
  for (const fim of ['pointerup', 'pointercancel', 'pointerleave']) tecla.addEventListener(fim, enviar('keyup'));
}

try {
  // O menu do jogo aparece direto no lugar da abertura
  jogar(await preparar());
} catch (erro) {
  console.error(erro);
  document.querySelector('.aviso').src = 'web/falhou.png';
}
