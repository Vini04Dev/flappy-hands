// Roda o jogo em Python dentro do navegador, com o Pyodide. O código é o mesmo da versão de computador.
import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';

const MODULOS = ['__init__', 'camera', 'cursor', 'desenho', 'gestos', 'jogo', 'loja', 'mundo', 'pixel', 'sons'];
const ARTES = [
  'background-day', 'base', 'pipe', 'restart', 'yellowbird-downflap', 'yellowbird-midflap', 'yellowbird-upflap',
  'maos/aberta', 'maos/apontar', 'maos/pinca', 'maos/punho'
];
const canvas = document.querySelector('canvas');
const capa = document.querySelector('.capa');
const botao = document.querySelector('.jogar');

async function baixar(python, origem, destino) {
  const resposta = await fetch(origem);
  if (!resposta.ok) throw new Error(`${origem}: ${resposta.status}`);
  python.FS.writeFile(destino, new Uint8Array(await resposta.arrayBuffer()));
}

async function preparar() {
  const python = await loadPyodide();
  python.FS.mkdirTree('/jogo/flappy/artes/maos');
  await Promise.all([
    python.loadPackage(['numpy', 'pygame-ce']),
    ...MODULOS.map(nome => baixar(python, `flappy/${nome}.py`, `/jogo/flappy/${nome}.py`)),
    ...ARTES.map(nome => baixar(python, `flappy/artes/${nome}.png`, `/jogo/flappy/artes/${nome}.png`)),
    ...['janela', 'inicio'].map(nome => baixar(python, `web/${nome}.py`, `/jogo/${nome}.py`))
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
  capa.hidden = true;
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
  const python = await preparar();
  botao.disabled = false;
  botao.textContent = 'Jogar';
  // O clique também libera o som, que o navegador bloqueia antes disso.
  botao.addEventListener('click', () => jogar(python), { once: true });
} catch (erro) {
  console.error(erro);
  botao.textContent = 'Não carregou. Atualize a página';
}
