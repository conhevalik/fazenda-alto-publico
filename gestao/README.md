# Fazenda Alto | App de gestão

O app é a interface do cliente. A maquete é a bancada: simula operações e
fornece dados ao app quando ele está em **modo maquete**. A interface, as regras,
a integração e o acesso ao banco foram construídos em Python. SQL define as
tabelas; HTML/CSS só apresentam os dados. O simulador antigo não foi alterado.

## Rodar no Dell

A partir da pasta da Fazenda Alto:

```bash
python3 -m gestao --modo demo
```

Abra http://127.0.0.1:8001. A demonstração guarda alterações somente em memória.
Para o **modo maquete**, inicie em outro terminal o simulador com um banco
separado de teste, depois rode o app:

```bash
export FAZENDA_ALTO_ESTOQUE_DB="$(mktemp -d)/maquete.sqlite3"
python3 -m prototipos.irrigacao.servidor
# Em outro terminal, com gestao/requirements-api.txt já instalado:
.venv/bin/python -m gestao.api --modo maquete
# Em um terceiro terminal:
python3 -m gestao --modo maquete
```

Abra o painel da maquete em http://127.0.0.1:8000/painel e a central do app
em http://127.0.0.1:8001. Faça uma movimentação na maquete e recarregue a
central. Para testar o alerta em uma base nova, registre **Saída para uso**
de **210 L de Diesel** no [estoque da maquete](http://127.0.0.1:8000/estoque),
preencha um operador e motivo fictícios e clique em **Atualizar estoque**
na central. O saldo muda de **350 L (Regular)** para **140 L (Repor)**,
com mínimo de 150 L.

A central chama `GET /estoque` a cada atualização ou exportação do CSV.
O cliente HTTP em `gestao/cliente_estoque.py` interpreta o JSON e repassa
o alerta à tela sem recalculá-lo. Por trás da API, `RepositorioMaquete`
lê o CSV da maquete; a central consulta a colheita separadamente.
Se a API cair, os cartões não mostram zero: a central avisa que o estoque
está indisponível e preserva as outras seções. Nos modos demo e MySQL
da central, o estoque continua ligado ao repositório que recebe os movimentos.
Para portas alternativas, defina `FAZENDA_MAQUETE_PORT` com o mesmo valor
nos três processos e informe `--porta-api-estoque` na central se mudar a
porta da API. No cenário inicial, a colheita de referência entrega 32.072 kg
ao armazém. O app não movimenta esse estoque nem controla a maquete.
Os formulários de talhão e ciclo ficam disponíveis para ensaio em memória
e não alteram a maquete nem o MySQL. O registro dos ciclos é manual:
a telemetria de colheita da maquete não encerra um ciclo automaticamente.

## Banco persistente de demonstração

No Docker do Dell, a porta 3307 fica vinculada apenas a 127.0.0.1. Em um terminal
local, defina senhas próprias com entrada oculta. Não escreva segredos no Git.

```bash
read -rsp 'Senha do app: ' FAZENDA_DB_PASSWORD; echo
export FAZENDA_DB_PASSWORD
read -rsp 'Senha do MySQL root: ' FAZENDA_DB_ROOT_PASSWORD; echo
export FAZENDA_DB_ROOT_PASSWORD
docker compose -f gestao/compose.yaml up -d
python3 -m venv .venv
.venv/bin/pip install -r gestao/requirements.txt
.venv/bin/python -m gestao --modo mysql
```

Aguarde a primeira inicialização do banco. O Docker carrega o esquema e os
exemplos apenas na criação de um volume vazio. Use a mesma senha a cada
reinício deste banco. Neste modo, uma entrada ou saída grava o saldo e o
histórico na mesma transação. Saída sem saldo não modifica o banco.

### Se o volume MySQL já existia

Faça backup do banco local antes de migrar. Aplique o arquivo abaixo **uma
única vez** se o volume tiver somente o esquema anterior; novos volumes já
o recebem automaticamente. Não apague o volume para atualizar o esquema.

```bash
docker compose -f gestao/compose.yaml exec -T mysql sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -u root "$MYSQL_DATABASE"' \
  < gestao/sql/03-ciclos.sql
```

### Testar o primeiro tópico: talhões e ciclos

Na central, clique em **Talhões e ciclos**. Cadastre a **Gleba Norte** com
**4,25 ha**, ou use o **Talhão A** para comparar com o cenário da maquete.
Abra **Milho** em **10/10/2026**, encerre em **12/02/2027** e abra
**Feijão** em **13/02/2027**. O milho continua visível como encerrado;
o feijão aparece em andamento. Essas datas são apenas dados de teste.

O app impede dois ciclos abertos no mesmo talhão e datas sobrepostas.
Encerrar um ciclo não registra peso colhido. Para confirmar a persistência,
reinicie só o app em modo MySQL e confira os dois registros. Em demo ou
maquete o histórico é temporário. Os testes automatizados exercitam o
formulário HTTP, a cronologia, o reenvio e a abertura concorrente:

```bash
python3 -m unittest discover -s tests -v
```

## Mapa da solução

```mermaid
flowchart LR
  Tela["Central da fazenda"] --> HTTP["criar_app() · Python"]
  HTTP --> Regra["PlanejadorSafra.avaliar()"]
  HTTP --> Ciclos["ciclos.py · datas, área e histórico"]
  HTTP --> Demo["RepositorioDemo · memória"]
  HTTP --> Banco["RepositorioMySQL · SELECT e transações"]
  HTTP --> Cliente["ClienteEstoque · GET /estoque no modo maquete"]
  Cliente --> API["FastAPI · retorna JSON com saldo e alerta"]
  API --> Bancada["RepositorioMaquete · lê estoque da maquete"]
  Bancada --> Sim["Simulador local · estoque e colheita"]
  Banco --> SQL["MySQL · tabelas e views"]
  SQL --> BI["Power BI · origem a conectar"]
```

No cadastro, `interface.py` monta os formulários e `__main__.py` encaminha
cada ação ao repositório. `ciclos.py` contém `TalhaoCadastrado`,
`CicloSafra` e as regras compartilhadas pelos repositórios. No MySQL,
`abrir_ciclo()` e `encerrar_ciclo()` travam o talhão até gravar o histórico
e atualizar a cultura exibida na mesma transação. `historico_safras()`
busca os ciclos do mais recente para o mais antigo.

Exemplo de estoque: com o MySQL ativo, registrar 8 kg de sementes de cobertura passa pela
validação de quantidade, trava a linha do insumo, muda o saldo de 12 para
20 kg e grava o movimento. A tela e o CSV mostram 20 kg. O aviso ainda aparece
porque 20 kg é o mínimo configurado. Esse rastro demonstra POO, SQL e o
controle de estoque sem depender da maquete no modo MySQL.

## API de estoque: primeira etapa

Na pasta da Fazenda Alto, instale as dependências e rode a API de estudo:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r gestao/requirements-api.txt
.venv/bin/python -m gestao.api --modo demo
```

Abra [documentação interativa](http://127.0.0.1:8002/docs) e teste **GET /estoque**
com **Try it out → Execute**, ou abra diretamente http://127.0.0.1:8002/estoque.
Ela escuta só no Dell (localhost), na porta 8002, sem afetar o painel na 8001.
O modo demo usa estoque fictício próprio; ele não compartilha a memória do painel.
Para dados reais do banco de demonstração já configurado, rode
`.venv/bin/python -m gestao.api --modo mysql` no terminal com as mesmas variáveis
do app. Não passe senhas no comando ou no código. Para os dados simulados,
inicie a maquete conforme a seção acima e use `--modo maquete`.

```mermaid
flowchart LR
    Cliente["Navegador ou app"] -->|"GET /estoque"| API["gestao/api.py: consultar_estoque()"]
    API -->|"estoque()"| Repo["Repositório demo, MySQL ou maquete"]
    Repo -->|"Lista de Insumo"| API
    API -->|"JSON de InsumoJSON"| Cliente
```

`criar_api()` recebe a fonte de dados e monta a rota. Ela não repete SQL
nem valida novamente o estoque mínimo: essa regra já existe em `Insumo.baixo`.
Exemplo: um adubo com saldo de 25,125 kg e mínimo de 25,125 kg sai no JSON
com `"saldo": "25.125"` e `"repor": true`. Saldo e mínimo são texto decimal
no JSON para preservar a precisão. Se a fonte falhar, a API responde com
HTTP 503 sem revelar detalhes internos. Não existe rota para alterar saldos.

Testes: `.venv/bin/python -m unittest discover -s tests -v`.

## Power BI

As views `bi_estoque`, `bi_movimento_estoque` e `bi_candidatos_safra` estão
prontas para leitura. No Power Query, use um usuário dedicado somente leitura
para essas views. Não use root nem abra a porta do banco para a internet.
O [conector MySQL](https://learn.microsoft.com/pt-br/power-query/connectors/mysql-database)
precisa do Connector/NET no cliente Windows; o serviço pode exigir gateway
quando o MySQL é local. Use os CSVs do app para conferir os dados no Mint.

Para o primeiro relatório: cartões de insumos no mínimo, movimentos por
período e candidatos por talhão. Agregue volumes com filtro de **unidade**
(não some litros com quilos). A view de candidatos tem uma linha por
talhão/ciclo/cultura, por isso somar sua coluna de área repete a área de
talhões com mais de uma alternativa.

```dax
Insumos para repor =
COUNTROWS(FILTER('bi_estoque', 'bi_estoque'[abaixo_ou_no_minimo] = 1))
```

## Antes de disponibilizar a clientes

Protótipo em localhost, sem login. Faltam perfis e permissões, separação entre
fazendas, edição de cadastros, trilha de auditoria por operador e publicação
do relatório. O fluxo de safra pede janela,
disponibilidade hídrica, rotação e revisão do solo e indica quais evidências
faltam. Nunca substitui a validação de um responsável técnico.

## Análises de solo no QGIS (dados fictícios)

Na Central em modo MySQL, abra a seção **pH do solo** e selecione
**Todos**, **Talhão A**, **Talhão B** ou **Talhão C**, depois clique em **Filtrar**.
O filtro só afeta a tabela de pH: ele consulta o banco sem editar amostras e
não altera a exportação para o QGIS.

A tabela `analise_solo` guarda código da amostra, talhão, data, pH e coordenadas
WGS 84 (EPSG:4326). A migração só adiciona essa tabela. Em um volume Docker
já existente, aplique a migração manualmente: o Docker só executa os scripts
de inicialização quando cria o banco pela primeira vez.

Na raiz do projeto, com o MySQL da Fazenda iniciado e o conector Python instalado:

```bash
arq="$HOME/.config/fazenda-alto/mysql.env"
set -a
. "$arq"
set +a
mysql -h 127.0.0.1 -P 3307 -u fazenda_app -p fazenda_app < gestao/sql/04-analises-solo.sql
# Opcional: somente no banco de DEMONSTRAÇÃO.
mysql -h 127.0.0.1 -P 3307 -u fazenda_app -p fazenda_app < gestao/sql/05-analises-solo-demo.sql
.venv/bin/python -m gestao.exportar_solo "$HOME/Documentos/mapas"
```

Arraste `analises_solo_demo.geojson` para o QGIS, marque a camada e use
**Aproximar para a camada**. Para testar o CSV pelo importador de texto
delimitado, escolha vírgula, X = longitude, Y = latitude e SRC EPSG:4326.
Cada ponto representa uma amostra; os limites dos talhões não fazem parte
desta exportação. O campo `origem` identifica as amostras simuladas.
