# 🎸 Snow Rock 'n' Roll — Guitar Preset Studio

![Snow Rock 'n' Roll](assets/snow_rock_icon.png)

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython/)
[![Tests](https://github.com/derikpetiz/Snow-Rock-n-Roll/actions/workflows/tests.yml/badge.svg)](https://github.com/derikpetiz/Snow-Rock-n-Roll/actions/workflows/tests.yml)
![Version](https://img.shields.io/badge/Versão-1.8.4-b22222)
![Platform](https://img.shields.io/badge/Plataforma-Windows%2010%2F11-blue)

Aplicativo desktop para organizar, personalizar e preparar presets de guitarra e respostas de gabinete (IRs) para a pedaleira **CUVAVE / M-VAVE Cube Baby convencional**.

**Concepção e condução do projeto: Derik Petiz.** Implementação, revisão técnica e documentação contaram com apoio de ferramentas de inteligência artificial.

---

## 📌 Índice

- [Contexto e objetivo](#-contexto-e-objetivo)
- [Funcionalidades](#-funcionalidades)
- [Organização dos bancos](#-organização-dos-bancos)
- [Diagnóstico e compatibilidade](#-diagnóstico-e-compatibilidade)
- [Arquitetura](#-arquitetura)
- [Tecnologias](#-tecnologias)
- [Instalação e execução](#-instalação-e-execução)
- [Compilação](#-compilação)
- [Testes](#-testes)
- [Segurança e limitações](#-segurança-e-limitações)
- [Licença e créditos](#-licença-e-créditos)

## 📝 Contexto e objetivo

A Cube Baby possui três posições de preset (A/B/C) e oito posições de resposta de gabinete (IR). O Snow Rock 'n' Roll organiza essas áreas separadamente para preparar timbres de músicas, riffs, introduções e solos sem confundir a gravação de presets com a instalação de respostas de gabinete.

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
- O amplificador é uma referência de timbre: não é instalado como um novo modelo DSP na Cube Baby.

### 🎛️ Gerenciamento de IRs

- Gerenciamento das oito posições de IR disponíveis na pedaleira.
- Importação de arquivos WAV externos.
- Preparação e conversão de WAV para o formato de memória utilizado pelo dispositivo.
- Escolha explícita do slot de destino IR 1–8.
- Backup do setor antes da gravação.
- Leitura integral dos 4096 bytes após a gravação.
- Validação do marcador de presença correspondente ao slot.

### 🔌 Comunicação e presets

- Comunicação USB/MIDI com a Cube Baby.
- Leitura e edição dos parâmetros dos presets.
- Preparação dos bancos A/B/C.
- Backup do banco completo antes de operações de preset.
- Preservação dos outros dois slots ao editar um preset.
- Carga da IR na RAM do DSP e leitura de conferência quando a IR externa está ativa.

## 🧭 Organização dos bancos

| Área | Função |
|---|---|
| Preset A | Música/solo 1 |
| Preset B | Música/solo 2 |
| Preset C | Música/solo 3 |
| IR 1 a IR 8 | Oito posições de respostas de gabinete WAV |

Um preset pode selecionar qual IR já instalada será utilizada. **Preparar ou gravar um preset não instala nem sobrescreve uma IR.** Instalar uma IR também não altera os presets A/B/C.

## 🔬 Diagnóstico e compatibilidade — Cube Baby convencional

O protocolo e o mapa de memória foram verificados na unidade física identificada por SysEx como `SINCO-CubeBaby`.

### Achados técnicos

- Os setores IR são lidos em `0x69000 + índice × 0x1000`, com 4096 bytes por posição.
- As posições de fábrica IR 1–7 usam marcador `01 00 00 00`; a posição IR 8 usa marcador zero.
- A gravação de IR faz backup, apaga somente o setor escolhido, grava e confere os 4096 bytes por leitura de retorno.
- A IR externa precisa estar ativa antes da troca de Cabinet para que o firmware dispare o carregamento automático.
- A carga direta do payload de IR na RAM do DSP também possui verificação por readback.
- ACK é tratado como informação auxiliar; a leitura de retorno é a confirmação efetiva.

### Validação física realizada em 21/12/2026

Na unidade SINCO-CubeBaby, as oito posições foram instaladas/auditadas por leitura integral de 4096 bytes:
- IR 1 e 2: Marshall 1960A T75 (duas posições independentes).
- IR 3: Mesa Rectifier 4x12.
- IR 4: Mesa Mark 4x12.
- IR 5: Vox AC30 Bright.
- IR 6: Brutal 4x12 V30.
- IR 7: Orange Custom 4x12.
- IR 8: Soldano 412B.
- Preset A: Guns N' Roses — Sweet Child O' Mine (intro clean), Cabinet 6 (Brutal 4x12 V30), IR externa ativa.
- Preset B: Metallica — Master of Puppets (main riff), Cabinet 4 (Mesa Mark), IR externa ativa.
- Preset C: AC/DC — Back in Black (main riff), Cabinet 1 (Marshall 1960A T75), IR externa ativa.
- O Preset C foi atualizado em 21/12/2026 a partir do perfil autoral `Presets/Top 100/041_ac_dc_back_in_black_main_riff.json`.
- A e B foram preservados byte a byte durante a atualização de C; o banco completo foi relido e comparado após a gravação.
- Os oito setores foram lidos novamente; todos têm 4096 bytes, marcador correto e 512 amostras não vazias.

A validação técnica de memória foi concluída. A validação auditiva dos três timbres com fones ainda está pendente; depois será repetida no amplificador Meteoro Space Junior 35GS.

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

## 🧪 Testes

Os testes offline podem ser executados da raiz do projeto:

~~~powershell
python tests/test_protocol.py
python tests/test_client_write.py
python tests/test_ir_write_safety.py
python tests/test_irfile.py
python tests/test_library_integrity.py
python tests/test_live_ir.py
~~~

Os seis testes acima passaram localmente no Windows com Python 3.12. O GitHub Actions executa a mesma suíte automaticamente. Testes offline/simulados não enviam comandos à pedaleira física; a validação física é documentada separadamente nesta seção.

## 🛡️ Segurança e limitações

- A gravação ROM está habilitada somente para o dispositivo identificado como `SINCO-CubeBaby`, cuja compatibilidade foi validada em teste físico controlado.
- Cada gravação de IR exige confirmação individual; somente o slot escolhido é apagado e regravado.
- Antes de gravar uma IR, o programa salva o setor anterior em `Documents/Snow Rock 'n' Roll/Backups/IR`.
- Antes de gravar A/B/C, o programa salva o banco completo e preserva os outros dois slots.
- A gravação cancela se o cabeçalho não corresponder ao slot de destino.
- O aplicativo não considera o ACK isoladamente como prova de sucesso ou falha: readback integral é a confirmação.
- Não desconecte o cabo USB durante uma operação.
- Não foi realizada alteração de firmware.
- A validação de memória foi realizada em uma unidade; outras revisões de hardware/firmware devem ser validadas separadamente.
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

**Versão documentada:** 1.8.4

Consulte também [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) para as referências de materiais de terceiros.

[executed on device: Derik (471b0c7a-9b51-4342-be94-4c51fe7942d8)]
