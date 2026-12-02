const elementos = Object.fromEntries(
  [...document.querySelectorAll('[id]')].map((elemento) => [elemento.id, elemento]),
);
const numero = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
const tipos = {
  inicio: 'Início',
  ordem: 'Ordem enviada',
  aceite: 'Ordem aceita',
  telemetria: 'Telemetria',
  espera: 'Espera pela carreta',
  descarga: 'Descarga',
  entrega: 'Entrega',
  conclusao: 'Conclusão',
  concluido: 'Conclusão',
  fim: 'Fim',
};
let etapas = [];
let indice = 0;
let temporizador = null;

function pausar() {
  clearInterval(temporizador);
  temporizador = null;
  elementos.reproduzir.textContent = 'Reproduzir';
}

function exibir(posicao, anunciar = true) {
  indice = posicao;
  const etapa = etapas[indice];
  const ultima = indice === etapas.length - 1;
  if (ultima) pausar();
  elementos.colhido.textContent = `${numero.format(etapa.colhido_kg)} kg`;
  elementos.armazenado.textContent = `${numero.format(etapa.armazenado_kg)} kg`;
  elementos.espera.textContent = `${numero.format(etapa.espera_min)} min`;
  elementos.viagens.textContent = numero.format(etapa.viagens);
  elementos.evento.dataset.tipo = etapa.tipo;
  elementos.tipo.textContent = tipos[etapa.tipo] ?? etapa.tipo;
  elementos.tempo.textContent = etapa.hora_h === null
    ? `Dia ${etapa.dia}`
    : `Dia ${etapa.dia} · ${numero.format(etapa.hora_h)} h da operação`;
  elementos.maquina.textContent = etapa.maquina;
  elementos.descricao.textContent = etapa.descricao;
  elementos.progresso.textContent = `Etapa ${indice + 1} de ${etapas.length}`;
  elementos.linha.value = indice;
  elementos.linha.setAttribute('aria-valuetext', elementos.progresso.textContent);
  elementos.anterior.disabled = indice === 0;
  elementos.proxima.disabled = ultima;
  if (anunciar) {
    elementos.anuncio.textContent = `${elementos.progresso.textContent}. ${etapa.descricao}`;
  }
}

function navegar(posicao) {
  pausar();
  exibir(posicao);
}

function alternarReproducao() {
  if (temporizador !== null) {
    pausar();
    return;
  }
  if (indice === etapas.length - 1) exibir(0);
  elementos.reproduzir.textContent = 'Pausar';
  temporizador = setInterval(() => exibir(indice + 1, false), 850);
}

async function carregar() {
  elementos.tentar.hidden = true;
  elementos.carregamento.textContent = 'Carregando os registros da simulação…';
  try {
    const resposta = await fetch('/api/colheita', { cache: 'no-store' });
    if (!resposta.ok) throw new Error('Servidor indisponível');
    const dados = await resposta.json();
    if (!Array.isArray(dados.etapas) || dados.etapas.length === 0) {
      throw new Error('Simulação sem eventos');
    }
    etapas = dados.etapas;
    elementos.cenario.textContent = `Talhão ${dados.talhao} · Cenário simulado ${dados.semente}`;
    elementos.linha.max = etapas.length - 1;
    elementos.reproduzir.disabled = etapas.length < 2;
    exibir(0, false);
    elementos.carregamento.hidden = true;
    elementos.painel.hidden = false;
  } catch {
    elementos.carregamento.textContent = 'Não foi possível carregar a colheita. Verifique se o servidor Python está funcionando.';
    elementos.tentar.hidden = false;
  }
}

elementos.anterior.addEventListener('click', () => navegar(indice - 1));
elementos.proxima.addEventListener('click', () => navegar(indice + 1));
elementos.linha.addEventListener('input', () => navegar(elementos.linha.valueAsNumber));
elementos.reproduzir.addEventListener('click', alternarReproducao);
elementos.tentar.addEventListener('click', carregar);
carregar();
