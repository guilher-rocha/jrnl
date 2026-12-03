# Atividade 04 – Manutenção em Projeto Existente

**Disciplina:** Tópicos – Agentes de Codificação · **Professor:** Andrei Formiga

**Grupo:** ERNANDES TAVARES COSTA LEITAO, GUILHERME ROCHA CRUZ, LUCAS FREIRE DE LIMA,
SCARLATTI BERVELY LIVIA SOUSA MEDEIROS DE MOURA

## 1. O que é este código

É o código do [jrnl](https://github.com/jrnl-org/jrnl) 4.6 (diário pessoal para a linha de
comando, escrito em Python) no commit `90de494` ("Update changelog [ci skip]"), com a
melhoria planejada na Atividade 03: **exportação para HTML** (`jrnl --format html`).
Tudo o que não está na tabela da seção 2 é o código original, sem alterações.

> **Nada deste código deve ser enviado ao projeto original** (orientação do professor).
> O `CLAUDE.md` do jrnl diz "ALWAYS prefer contributing to the `main` branch with a PR";
> essa regra é do projeto original e **não foi seguida**. Publique somente no fork do
> grupo (seção 4) e **não abra Pull Request para `jrnl-org/jrnl`**.

## 2. O que foi adicionado

| Arquivo | Situação | O que contém |
| --- | --- | --- |
| `jrnl/plugins/html_exporter.py` | novo | a classe `HTMLExporter` (o exportador) |
| `jrnl/plugins/__init__.py` | alterado | registra o exportador (2 linhas) |
| `tests/unit/test_export.py` | alterado | 21 testes unitários em `TestHTML` |
| `tests/unit/test_controller.py` | alterado | `html` entra no teste parametrizado dos exportadores |
| `tests/bdd/features/format.feature` | alterado | 6 cenários BDD (15 execuções) no final do arquivo |
| `tests/data/configs/html_export.yaml` | novo | configuração de teste (cópia de `basic_onefile.yaml`) |
| `tests/data/journals/html_export.journal` | novo | diário de teste com HTML dentro das entradas e dois anos |
| `docs/formats.md` | alterado | seção "HTML" com exemplo de saída |
| `CLAUDE.md` | alterado | "HTML" na lista de exportadores (1 linha) |
| `ATIVIDADE-04.md` | novo | este documento |

## 3. Como funciona

```sh
jrnl --format html                                 # página completa na saída padrão
jrnl --format html --file diario.html              # grava em um arquivo (sempre UTF-8)
jrnl --format html --file pasta/                   # uma página por entrada
jrnl -contains "praia" --format html --file praia.html   # os filtros continuam valendo
```

A saída é uma página HTML completa e autocontida (CSS embutido, sem scripts, sem recursos
externos, tema claro/escuro conforme o navegador):

- entradas agrupadas por ano (`<h1>`) e mês (`<h2>`); cada entrada é um `<article>` com data
  (`<time>`), título e corpo; linhas em branco separam parágrafos e as quebras de linha do
  texto viram `<br>`;
- tags destacadas, entradas favoritas com uma estrela e, no fim da página, a lista de tags
  com o número de entradas de cada uma (mais usadas primeiro);
- **todo texto é escapado** (título, corpo, nomes de tags, nome do diário): um `<script>` ou
  um `<b>` escrito numa entrada aparece como texto. Como segunda camada, a página traz uma
  `Content-Security-Policy` que proíbe scripts e qualquer recurso externo;
- com `--file <pasta>`, cada entrada vira uma página própria, com o nome
  `AAAA-MM-DD_titulo.html` (mesma regra de nomes dos outros formatos).

Como está no código:

- `HTMLExporter` herda de `TextExporter`, como os demais exportadores. Ao ser incluído em
  `jrnl/plugins/__init__.py`, o formato aparece sozinho em `--format`, em `--export` e no
  `--help`, e `--file` (arquivo ou pasta) funciona sem código extra.
- Reaproveita o que o jrnl já tem: `Entry.tag_regex` (a mesma regra de tags do resto do
  programa, respeitando `tagsymbols`), `get_tags_count` e os nomes de arquivo de
  `TextExporter`.
- O cabeçalho de mês recomeça a cada ano. (O exportador Markdown original não repete o mês
  quando ele é igual ao do ano anterior, por exemplo janeiro de 2020 e janeiro de 2021; isso
  **não** foi alterado no projeto original.)
- Fora do escopo, como planejado: interpretar Markdown dentro das entradas, temas
  configuráveis e importação de HTML.

## 4. Como obter o código e publicar no fork do grupo

O código chega de duas formas (os dois arquivos acompanham a entrega):

- `jrnl-html-export.zip`: a árvore completa do projeto já com as alterações (sem `.git`);
- `jrnl-html-export.patch`: somente as alterações, para aplicar sobre o commit base.

Para usar o patch e publicar no **fork do grupo**:

```sh
# 1. No GitHub, crie o fork (botão "Fork") na conta do grupo.
# 2. Clone o FORK (não o projeto original) e volte ao commit base:
git clone https://github.com/<conta-do-grupo>/jrnl.git
cd jrnl
git checkout 90de494
git checkout -b atividade-04-html

# 3. Aplique o patch, confira e envie para o fork:
git apply /caminho/para/jrnl-html-export.patch
git status
git add -A
git commit -m "Adiciona exportador HTML (Atividade 04)"
git push -u origin atividade-04-html
```

O GitHub oferece o botão "Compare & pull request" depois do push. **Não clique**: o
projeto original não deve receber nada.

## 5. Como instalar e executar

Requer Python 3.11 ou mais novo e [Poetry](https://python-poetry.org/):

```sh
pipx install poetry
poetry install
poetry shell        # ativa o ambiente virtual
jrnl --format html  # exporta o seu diário (a exportação só lê o diário)
```

O `jrnl` usa a sua configuração real (`~/.config/jrnl/jrnl.yaml`). Para experimentar sem
tocar nela, use os dados de teste com uma configuração à parte (**esta receita não foi
executada no ambiente do agente**, que não tinha todas as dependências; ela repete o que os
testes BDD fazem):

```sh
mkdir -p /tmp/jrnl-teste && cd /tmp/jrnl-teste
mkdir -p features && cp -r /caminho/do/projeto/tests/data/journals features/journals
cp /caminho/do/projeto/tests/data/configs/html_export.yaml jrnl.yaml
echo "version: 4.6" >> jrnl.yaml
jrnl --config-file jrnl.yaml --format html --file saida.html
```

Depois abra `saida.html` no navegador.

## 6. Como testar

```sh
poetry run poe test    # lint (ruff, black) + toda a suíte, como no CI

# só o que é do HTML:
poetry run pytest tests/unit/test_export.py -k HTML -n0
poetry run pytest tests/unit/test_controller.py -k builtin_plugins -n0
poetry run pytest tests/bdd/test_features.py -k HTML -n0
```

- **Unitários** (`tests/unit/test_export.py`, classe `TestHTML`): página completa e
  autocontida, elementos bem aninhados, agrupamento por ano/mês (inclusive mês repetido em
  anos diferentes), data/título/corpo, parágrafos e quebras de linha, escape de HTML, tags
  (respeitando `tagsymbols`), estrela, lista de tags com contagens, diário vazio,
  exportação para arquivo e para pasta, e marcação gerada pelo jrnl em ASCII puro. Usam
  diários em memória, sem tocar em configuração ou diários reais.
- **BDD** (`tests/bdd/features/format.feature`, no final): `jrnl --format html` nos quatro
  tipos de diário (arquivo, criptografado, pasta e DayOne), com filtro (`-until`), em
  arquivo único, em pasta, e o diário `html_export.journal` para escape, ano/mês e estrela.
  Os cenários não usam os sinais `<` e `>` nos textos dos passos (o pytest-bdd pode
  interpretá-los como parâmetros), então verificam o HTML por trechos de texto e expressões
  regulares.

## 7. O que foi verificado e o que não foi

| Verificação | Resultado | Quem |
| --- | --- | --- |
| `ruff check .` e `black --check .` (repositório inteiro) | passam | agente |
| Testes unitários (`tests/unit`) | 204 passam e 39 falham. Os **mesmos 39 falham no commit base**, por limitações do ambiente do agente (dependências simuladas e testes só de Windows); nenhum resultado mudou | agente |
| Testes novos (21 em `TestHTML` + 1 em `test_controller.py`) | os 22 passam | agente |
| Cenários BDD (6 cenários, 15 execuções) | **não foram executados de verdade**. Os passos foram conferidos contra as definições existentes (cada um casa com uma só) e as verificações foram simuladas com o exportador real sobre os quatro tipos de diário; 7 quebras propositais do exportador foram detectadas pelos cenários | agente |
| Navegador (Chromium) | texto escapado aparece como texto; um `<script>` e uma imagem externa injetados à força foram bloqueados pela política de segurança; temas claro e escuro; sem rolagem horizontal em tela de 390 px (este teste achou palavras longas que estouravam a largura, já corrigido). Conferência manual, não automatizada | agente |
| Documentação (`mkdocs build`) | sem avisos | agente |
| `poetry run poe test` completo (pytest-bdd, xdist), outros sistemas operacionais e versões do Python | **não executado** | **a fazer pelo grupo** |

O ambiente do agente não tinha acesso à rede para instalar pacotes. Ficaram sem instalar
`pytest-bdd`, `pytest-xdist`, `parse-type`, `parsedatetime`, `rich`, `ruamel.yaml`,
`tzlocal`, `keyring` e `pyxdg`; nos testes unitários eles foram substituídos por objetos
simulados (e um `parsedatetime` mínimo). Por isso, **antes de entregar, rodem
`poetry run poe test` na máquina de vocês** e confirmem que a suíte inteira passa.

## 8. Limitações e pontos de atenção

- `jrnl --format html` sem nenhuma entrada encontrada não imprime nada (o controlador do
  jrnl já retorna antes de chamar qualquer exportador); com `--file` o comportamento é o
  dos outros formatos.
- As quebras de linha do corpo são mantidas (`<br>`). Se o texto foi escrito já quebrado em
  80 colunas, essas quebras aparecem na página.
- O nome do mês segue o idioma do sistema (`strftime("%B")`), como no exportador Markdown.
- Em diários DayOne, a lista de tags do final vem das tags gravadas pelo DayOne; o destaque
  no texto segue a regra de tags do jrnl. Em casos raros os dois podem diferir.
- Para salvar a página, prefiram `--file` a `>`: o `--file` sempre grava em UTF-8, que é o
  que a página declara; o redirecionamento do terminal pode usar outra codificação
  (principalmente no Windows).
