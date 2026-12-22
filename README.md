# 🎸 Snow Rock 'n' Roll — Guitar Preset Studio

![Snow Rock 'n' Roll](assets/snow_rock_icon.png)

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython/)
[![Tests](https://github.com/derikpetiz/Snow-Rock-n-Roll/actions/workflows/tests.yml/badge.svg)](https://github.com/derikpetiz/Snow-Rock-n-Roll/actions/workflows/tests.yml)
![Version](https://img.shields.io/badge/Versão-1.8.2-b22222)
![Platform](https://img.shields.io/badge/Plataforma-Windows%2010%2F11-blue)

Aplicativo desktop para organizar, personalizar e preparar presets de guitarra e respostas de gabinete (IRs) para a pedaleira **CUVAVE / M-VAVE Cube Baby**.

**Concepção e condução do projeto: Derik Petiz.** Implementação, revisão técnica e documentação contaram com apoio de ferramentas de inteligência artificial.

---

## 📌 Índice

- [Contexto e objetivo](#-contexto-e-objetivo)
- [Funcionalidades](#-funcionalidades)
- [Organização dos bancos](#-organização-dos-bancos)
- [Arquitetura](#-arquitetura)
- [Tecnologias](#-tecnologias)
- [Instalação e execução](#-instalação-e-execução)
- [Compilação](#-compilação)
- [Testes](#-testes)
- [Segurança e limitações](#-segurança-e-limitações)
- [Licença e créditos](#-licença-e-créditos)

## 📝 Contexto e objetivo

A Cube Baby possui bancos de presets e posições de IR com funções distintas. O Snow Rock 'n' Roll foi concebido para tornar essa organização mais intuitiva, permitindo preparar timbres para músicas, riffs, introduções e solos sem confundir a gravação de presets com a instalação de respostas de gabinete.

O projeto prioriza experiência musical, organização visual e segurança operacional na comunicação com a pedaleira.

## 🚀 Funcionalidades

### 🎵 Biblioteca musical — Top 100 Rock

- Curadoria de 100 músicas e partes de guitarra de hard rock, classic rock, metal, grunge e rock alternativo.
- Pesquisa por banda, música e tipo de parte: intro, riff, base, clean e solo.
- Identificadores visuais originais para facilitar o reconhecimento das bandas.
- Preparação independente de três músicas nos slots A, B e C.
- Presets de partida editáveis e ajustáveis ao equipamento utilizado.
- Mais 30 presets adicionais organizados por banda.

### 🔊 Catálogo de amplificadores

- Catálogo de referência com 100 modelos e famílias de amplificadores.
- Pesquisa e filtros por fabricante e família de pré-amplificador.
- Recomendações de gabinete/IR como ponto de partida para construção do timbre.
- Observações para distinguir fotos do modelo de imagens ilustrativas.

> O catálogo é informativo. Os amplificadores apresentados não são instalados como novos modelos DSP na Cube Baby.

### 🎛️ Gerenciamento de IRs

- Gerenciamento das oito posições de IR disponíveis na pedaleira.
- Importação de arquivos WAV externos.
- Preparação e conversão de WAV para o formato de memória utilizado pelo dispositivo.
- Escolha explícita do slot de destino IR 1–8.
- Separação entre selecionar uma IR em um preset e gravar uma IR na memória do pedal.

### 🔌 Comunicação e presets

- Comunicação USB/MIDI com a Cube Baby.
- Leitura e edição de parâmetros dos presets.
- Preparação dos bancos A/B/C.
- Cópias de segurança antes das operações de gravação.
- Verificação de respostas do dispositivo e leitura de conferência quando suportada pelo fluxo.

## 🧭 Organização dos bancos

| Área | Função |
|---|---|
| Preset A | Música/solo 1 |
| Preset B | Música/solo 2 |
| Preset C | Música/solo 3 |
| IR 1 a IR 8 | Oito posições de respostas de gabinete WAV |

Um preset pode selecionar qual IR já instalada será utilizada. **Preparar ou gravar um preset não instala nem sobrescreve uma IR.** Instalar uma IR também não altera os presets A/B/C.

## 🏗️ Arquitetura

- `cubebaby/ui.py` — interface gráfica e fluxos de interação.
- `cubebaby/client.py` — cliente de comunicação com o dispositivo.
- `cubebaby/protocol.py` — estruturas e comandos do protocolo.
- `cubebaby/presetfile.py` — leitura e preparação de arquivos de presets.
- `cubebaby/irfile.py` — leitura, conversão e preparação de WAVs.
- `cubebaby/ampcatalog.py` — consulta ao catálogo de amplificadores.
- `Presets/` — biblioteca musical e presets.
- `AmpCatalog/` — metadados do catálogo.
- `IRLibrary/` — metadados e instruções da biblioteca local de IRs.
- `tests/` — testes de protocolo, segurança, simulação e integridade dos catálogos.
- `.github/workflows/tests.yml` — execução automática dos testes no GitHub Actions.

## 🛠️ Tecnologias

| Tecnologia | Aplicação |
|---|---|
| Python 3.12 | Linguagem principal |
| PySide6 Essentials | Interface gráfica desktop |
| python-rtmidi | Comunicação MIDI |
| PyInstaller | Empacotamento do executável |
| WAV / PCM / IEEE Float | Entrada e conversão de IRs |
| unittest / testes offline | Verificações automatizadas |

## 💻 Instalação e execução

**Pré-requisitos:** Windows 10/11, Python 3.12 e, para comunicação física, Cube Baby conectada por USB.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
~~~

O arquivo `setup.bat` automatiza a preparação do ambiente no Windows.

## 📦 Compilação

Com o ambiente virtual ativo:

~~~powershell
python build_exe.py
~~~

Ou execute `build_exe.bat`. O PyInstaller gera uma distribuição no modo **onedir**. Para executar em outro computador, mantenha o executável e a pasta `_internal` juntos.

O script `create_app_icon.py` gera os arquivos de identidade visual usados durante a compilação.

## 🧪 Testes

Os testes offline podem ser executados da raiz do projeto:

~~~powershell
python tests/test_protocol.py
python tests/test_client_write.py
python tests/test_ir_write_safety.py
python tests/test_library_integrity.py
~~~

O GitHub Actions executa esses testes automaticamente em cada push para `main` e em pull requests. Os testes de comunicação usam simulação; não enviam comandos a uma pedaleira física.

## 🛡️ Segurança e limitações

- Não interrompa o cabo USB durante uma gravação.
- Os fluxos de gravação fazem cópias de segurança antes de alterar a memória.
- Testes automatizados e simulados não substituem validação em hardware real.
- A gravação de IR deve ser considerada experimental até passar por validação controlada em diferentes unidades/firmwares.
- **Na versão atual, a gravação física de IR está bloqueada por segurança.** O mapa de memória usado pelo gravador ainda não foi confirmado para o Cube Baby convencional (não AC); não tente contornar esse bloqueio alterando endereços manualmente.
- A leitura/edição dos presets A/B/C permanece separada e disponível; o bloqueio se aplica somente à gravação de IR na memória flash.
- **Não foi realizada gravação física no pedal durante a preparação desta publicação.**
- O catálogo de amplificadores é uma referência de timbre, não uma expansão dos modelos DSP internos.
- Os presets são configurações de partida autorais e editáveis; não são presets oficiais nem reproduções exatas de gravações comerciais.

## 📁 Estrutura

~~~text
Snow-Rock-n-Roll/
├── .github/workflows/
├── AmpCatalog/
├── assets/
├── cubebaby/
├── docs/
├── IRLibrary/
├── Presets/
├── tests/
├── build_exe.py
├── create_app_icon.py
├── requirements.txt
├── setup.bat
└── main.py
~~~

Arquivos binários de terceiros (IRs e fotografias de amplificadores) não são redistribuídos neste repositório enquanto suas permissões individuais não estiverem confirmadas. Os WAVs podem ser importados pelo usuário. As imagens poderão ser adicionadas quando houver confirmação de licença e atribuição.

## 📜 Licença e créditos

**Este repositório não possui uma licença open source.** O código é disponibilizado publicamente para consulta; reutilização, distribuição ou uso comercial dependem de autorização expressa do autor, respeitados os direitos de terceiros. A ausência de um arquivo de licença não concede permissões adicionais.

**Concepção e condução do projeto: Derik Petiz.**

Projeto desenvolvido com apoio de ferramentas de inteligência artificial para implementação, revisão técnica e documentação.

- CUVAVE / M-VAVE, Cube Baby e nomes de fabricantes são marcas de seus respectivos proprietários.
- Nomes de bandas e músicas são utilizados apenas para identificação e organização da biblioteca de timbres.
- Os símbolos visuais das bandas são identificadores originais, não logotipos oficiais.
- IRs e fotografias de terceiros permanecem sujeitos aos direitos e condições de uso de seus autores.

**Versão documentada:** 1.8.2

Consulte também [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) para as referências de materiais de terceiros.
