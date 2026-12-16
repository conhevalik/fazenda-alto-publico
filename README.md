# Fazenda Alto | Agricultura 4.0 na prática

[![Testar a fazenda 3D](https://img.shields.io/badge/Testar_a_fazenda-3D-2d6548?style=for-the-badge)](https://conhevalik.github.io/fazenda-alto-publico/)

A demonstração abre no navegador sem instalação. Selecione **Talhão A** e baixe a umidade para **25%** para observar a irrigação. A versão online usa um controlador JavaScript para reproduzir o cenário. Para executar o firmware MicroPython com periféricos virtuais, use a versão Python descrita abaixo.

O Fazenda Alto é um projeto de portfólio que demonstra como uma fazenda simples pode se tornar uma referência em **Agricultura 4.0, agricultura de precisão e automação rural**. O objetivo é reduzir custos, usar água e insumos com mais eficiência e aumentar a produtividade do produtor rural.

A transformação parte de uma propriedade fictícia na região de Botucatu, SP. Primeiro, estabelecemos uma referência com a avaliação do solo por talhão. Depois, o projeto prevê combinar dados de solo e clima para orientar decisões localizadas e validar automações antes de levá-las ao campo. O simulador 3D é o ambiente de desenvolvimento e teste dessas soluções.

**Como vamos medir o impacto.** Os cenários simulados serão comparados com a situação inicial usando indicadores como consumo de água e insumos por hectare, custo operacional por hectare e produtividade por talhão. Esses ganhos são metas do projeto.

## API REST de estoque

A API em **Python e FastAPI** expõe `GET /estoque`: lista insumos, saldos, mínimos e alertas sem alterar o estoque. A animação mostra uma resposta real do modo demo, com dados fictícios.

![Demonstração: Swagger UI, GET /estoque e resposta HTTP 200 com alerta de reposição](docs/api-estoque-demo.gif)

**Para reproduzir no Linux/macOS**, na raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r gestao/requirements-api.txt
.venv/bin/python -m gestao.api --modo demo
```

Abra [Swagger UI](http://127.0.0.1:8002/docs) e use **GET /estoque → Try it out → Execute**. O modo demo não precisa de banco de dados ou credenciais. A animação pode ser vista sem instalar nada; o servidor Python roda localmente, não no GitHub Pages.

A API usa o mesmo contrato de leitura com dados de demonstração, **MySQL** ou **maquete**. Veja [como executar os outros modos e os testes](gestao/README.md#api-de-estoque-primeira-etapa) e o [código da rota](gestao/api.py).

## O que já pode ser testado

A maquete inclui três talhões, sede, galpão, estrada, reservatório e vegetação. É possível girar e aproximar a câmera e visitar cada área pelo menu lateral. A luz, as nuvens e a chuva mudam ao longo de um ciclo fictício de cinco dias. A primeira chuva começa por volta de 50 segundos após abrir a cena.

Com Python 3 instalado, execute na raiz do repositório:

```sh
python3 -m prototipos.irrigacao.servidor
```

Abra [o simulador local](http://127.0.0.1:8000/) em um navegador com WebGL 2. O código do Three.js incluído em `simulador/vendor` traz sua própria [licença MIT](simulador/vendor/LICENSE).

## Protótipo de irrigação validado em simulação

O [circuito no Wokwi](https://wokwi.com/projects/481787714825641985) usa ESP32 e MicroPython, com potenciômetros para umidade e nível, servos para as válvulas A e B, e um relé com LED para representar a bomba. O [tutorial em PDF](relatorios/tutorial-irrigacao-fazenda-alto.pdf) mostra a montagem por pino e os testes. Veja também os diagramas [do circuito completo](relatorios/diagrama-irrigacao-completo.png) e [do ESP32](relatorios/diagrama-irrigacao-esp32.png).

Na maquete, selecione **Talhão A** e reduza a umidade para **25%** com o reservatório acima de **20%**. O controlador abre a válvula e liga a bomba. Os aspersores aplicam água na cena, a umidade simulada sobe e o nível do reservatório baixa. A irrigação termina ao chegar a **40%**. O talhão C segue de sequeiro.

O servidor Python executa o [mesmo firmware](prototipos/irrigacao/main.py) com periféricos virtuais locais. A maquete e o Wokwi podem rodar separadamente. A validação cobriu a seleção dos dois talhões, o bloqueio por reservatório baixo, a parada travada e o rearme. Os limites e a resposta do solo são parâmetros de demonstração.

## Aplicativo da fazenda em Python

Com o servidor acima em execução, abra o [painel local](http://127.0.0.1:8000/painel).

| Área | O que testar |
| --- | --- |
| [Clima e talhões](http://127.0.0.1:8000/painel) | Veja previsão regional para Botucatu, umidade simulada dos talhões A e B, culturas e opções de rotação. |
| [Plantio](http://127.0.0.1:8000/painel#plantio) | Abasteça a semeadora e plante os 4 ha do talhão A. Confira as baixas de sementes e diesel. |
| [Estoque de insumos](http://127.0.0.1:8000/estoque) | Registre entrada, retirada e contagem física. Confira alertas e histórico. O SQLite preserva os dados ao reiniciar. |
| [Máquinas e colheita](http://127.0.0.1:8000/monitoramento.html) | Avance pelos eventos simulados e compare peso colhido, entregas e tempo de espera. |
| [Análises de solo](http://127.0.0.1:8000/solo) | Abra os relatórios e veja diagnóstico, melhorias, janelas de manejo e reavaliação por talhão. |
| [Exportação para Power BI](http://127.0.0.1:8000/painel/power-bi.csv) | Baixe o CSV da visão geral e importe em um relatório do Power BI. |

O GitHub Pages oferece a maquete 3D. Para acessar as telas, os simuladores Python e o SQLite, rode o servidor local. A previsão regional depende de internet. Dados de estoque, campo e máquinas são simulados. As decisões agronômicas exigem validação no campo.

```mermaid
flowchart LR
    I["Irrigação · firmware MicroPython"] --> P["Painel Python"]
    M["Plantio e máquinas · simulação Python"] --> P
    E["Estoque · SQLite"] --> P
    S["Solo · relatórios e plano por talhão"] --> P
    C["Clima regional · Open-Meteo"] --> P
    P --> X["HTML e CSV"]
```

Para executar o cenário de máquinas no terminal e rodar a suíte de testes:

```sh
python3 -m prototipos.maquinas --seed 42
python3 -m unittest discover -s tests -v
```

**Teste de referência.** Em uma base nova, registre a chegada de 10 kg de sementes no estoque e abasteça a semeadora. Confira 37 kg no depósito e 60 kg a bordo. O histórico e os saldos permanecem após reiniciar.

## Relatórios simulados de solo

Os relatórios são exercícios com dados fictícios. A avaliação visual usa a escala VESS. O laudo químico segue as unidades de referência do IAC.

| Relatório | Conteúdo |
| --- | --- |
| [Ficha de campo](relatorios/ficha-solo-fazenda-alto.png) | Notas VESS por camada e por ponto nos três talhões. |
| [Laudo laboratorial](relatorios/laudo-solo-simulado.png) | Fertilidade simulada na camada de 0 a 20 cm, com pH, nutrientes e saturação por bases. |
| [Plano de manejo](relatorios/relatorio-manejo-solo.png) | Diagnóstico, ações e verificação por talhão. A prioridade simulada é C, depois B, depois A. |
| [Plano da safra simulada 2026/27](relatorios/relatorio-safra-simulada-2026-2027.png) | Milho no talhão A, investigação da compactação no B e laudo de subsolo e recuperação no C. |

## Atualização de 15/12/2026: pH do solo na central de gestão

- **Painel de gestão:** a seção **pH do solo** consulta, por Python, as amostras simuladas do MySQL no modo `mysql`. Os números não ficam fixos no HTML. Uma alteração confirmada no banco aparece ao recarregar a página.
- **QGIS:** o exportador do projeto lê as amostras e gera CSV e GeoJSON. No QGIS, o código do talhão liga cada amostra ao seu polígono. Foram montados três talhões simulados em Botucatu (SP), com cores por faixa de pH, legenda e um mapa em PDF. O QGIS lê uma cópia exportada, não uma conexão ao MySQL: para refletir mudanças, exporte novamente e recarregue a camada.
- **Reproduzir:** siga o [guia do app e da exportação de solo](gestao/README.md). Com a central em modo MySQL, abra [a seção de pH](http://127.0.0.1:8001/#solo) no computador que roda o app. O GitHub Pages continua servindo só a demonstração 3D.

Os valores e limites dos talhões são fictícios e servem apenas para demonstração.

[Abrir o mapa de pH em PDF](relatorios/mapa-ph-solo-botucatu.pdf) • Mapa estático de demonstração; imagem de fundo com créditos no rodapé.
