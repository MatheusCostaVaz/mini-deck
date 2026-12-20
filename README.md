# 🎛️ Mini Deck IoT — Versão 2.5 Oficial

![Versão](https://img.shields.io/badge/Vers%C3%A3o-v2.5-2563EB?style=for-the-badge)
![Discord RPC](https://img.shields.io/badge/Discord-Local%20RPC%20Mute-5865F2?style=for-the-badge&logo=discord&logoColor=white)
![Smart Home](https://img.shields.io/badge/Smart%20Home-Pierre%20%28Tuya%20Cloud%29-F59E0B?style=for-the-badge)

Dispositivo físico autônomo com **display touch IPS de 3.5" (480×320)** baseado em **ESP32-S3** (**Guition JC3248W535C** / compatível com a linha 3.5" ESP32-3248S035), desenvolvido para controle em tempo real de **mute exclusivo do Discord (via Local RPC), casa inteligente (autônomo via Wi-Fi), áudio, telemetria contínua de hardware, mídia, atalhos, hub de jogos e configurações do Windows 11** via **Wi-Fi / WebSocket de ultra-baixa latência**.

---

## ✨ Novidades & Histórico de Versões

### 🚀 O que há de novo na v2.5 (Botão Dinâmico de Mute do Discord)
* **Botão `[ DC ]` no Header Universal (Visibilidade Dinâmica):**
  - **Aparece só em call:** monitora em tempo real via **Discord Local RPC/IPC** (`\\.\pipe\discord-ipc-0`) quando você entra ou sai de um canal/servidor de voz (`VOICE_CHANNEL_SELECT`). Fora de call ou com o Discord fechado/PC desconectado, o botão desaparece automaticamente (`LV_OBJ_FLAG_HIDDEN`) e o header se reajusta sem buracos nem sobreposição.
  - **Mute exclusivo do Discord:** alterna o microfone **apenas dentro do Discord** (`SET_VOICE_SETTINGS`), sem afetar o microfone global do Windows nem exigir atalhos de teclado frágeis — funciona perfeitamente mesmo em jogos tela cheia (CS2, PUBG, etc.).
  - **Sincronização bidirecional instantânea:** escuta `VOICE_SETTINGS_UPDATE` por push; mutar ou desmutar diretamente no app do Discord no PC atualiza a cor/ícone do botão `[ DC ]` no Mini Deck em milissegundos (roxo `#5865F2` ativo ↔ vermelho `#DC2626` mutado).
  - **Zero dependências externas & hot-reload:** implementado em Python puro (`backend/discord_rpc.py` via Win32 Named Pipes/`ctypes`) com renovação automática do token OAuth2 e carregamento em tempo real de `discord_rpc.json`.

### 🏠 Novidades da v2.4 (Módulo Casa Inteligente)
* **Controle Operacional do Robô Pierre (KaBuM! Smart 800 Pro / Tuya):**
  - **Telemetria em Tempo Real:** Leitura dinâmica da porcentagem de bateria (`GET /api/v1/vacuum/status`) e estado operacional (Carregando, Limpando, Pausado) com ícones visuais no display.
  - **Ações Rápidas Táteis:** Botões dedicados com feedback tátil para `[ ▶ Iniciar Limpeza Geral ]`, `[ ⏸ Pausar ]` e `[ ⚡ Voltar para a Base ]`.
  - **Seletor de Potência de Sucção:** Controle direto entre os modos `Silencioso`, `Normal` e `Forte` com destaque visual do modo ativo.
  - **Seletor de Fluxo de Água (Mop):** Ajuste em tempo real do fluxo do reservatório entre `Sem Água`, `Baixo`, `Médio` e `Alto`.
  - **Localizador Sonoro:** Botão `[ 🔍 Localizar ]` para emissão de sinal sonoro no robô.
  - **Infraestrutura em Nuvem (VPS Coolify):** Microserviço FastAPI conteinerizado (Docker) atuando como ponte segura entre o ESP32-S3 e a Tuya OpenAPI, com comunicação HTTPS isolada em FreeRTOS Task no Core 0 (zero travamentos no toque).

---

## 📱 Telas e Recursos do Mini Deck

| Tela / Módulo | Descrição | Status |
| :--- | :--- | :--- |
| **Home Dashboard** | Relógio, atalhos rápidos e status geral | ✅ Operacional |
| **Header Universal `[ DC ]`** | Mute exclusivo do microfone no Discord (visível apenas em call) | ✅ **Novo na v2.5** |
| **Mixer de Áudio** | Controle de canais e master do Windows via WebSocket | ✅ Operacional |
| **Hub de Jogos** | Lançamento rápido e telemetria (CS2, GTA V, etc.) | ✅ Operacional |
| **C4 CS2 Defuse** | Minigame e integração temática interativa | ✅ Operacional |
| **Monitor de Hardware** | Uso de CPU, GPU, RAM e temperatura em tempo real | ✅ Operacional |
| **Casa Inteligente** | Controle operacional do robô aspirador Pierre (Tuya Cloud) | ✅ Operacional (v2.4) |
| **Configurações** | Ajuste de brilho e conexões de rede | ✅ Operacional |

---

## 🚀 Download & Instalação Rápida (Windows)

Não é necessário instalar Python, clonar o projeto ou usar o terminal.

[![Baixar MiniDeckSetup.exe](https://img.shields.io/badge/Download-MiniDeckSetup.exe_(v2.3)-2563EB?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/MatheusCostaVaz/mini-deck/releases/download/v2.3/MiniDeckSetup.exe)

> 💡 **Link direto alternativo:** [Clique aqui para baixar o MiniDeckSetup.exe](https://github.com/MatheusCostaVaz/mini-deck/releases/download/v2.3/MiniDeckSetup.exe) (~12,5 MB)

### Como Usar:
1. Baixe o **`MiniDeckSetup.exe`** no link acima.
2. Dê **dois cliques** para instalar em `%LOCALAPPDATA%\MiniDeck`:
   - **Sem UAC / sem permissão de Administrador** (`PrivilegesRequired=lowest`).
   - **Runtime Python portátil embutido e oficialmente assinado** (*Python Software Foundation*) — **100% silencioso** (zero telas pretas no console) e **imune a falsos-positivos do Windows Smart App Control / Defender**.
   - **Inicialização automática com o Windows** via `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\MiniDeckBridge.lnk` apontando para [`backend/iniciar_silencioso.vbs`](backend/iniciar_silencioso.vbs).
   - **Atalhos no Menu Iniciar (e opcionais na Área de Trabalho):** Iniciar Bridge, Parar Bridge ([`backend/parar_bridge.vbs`](backend/parar_bridge.vbs)), Editar Jogos/Atalhos (`config.json`) e Desinstalar com limpeza automática.
3. Conclua a instalação mantendo marcada a opção **`[X] Iniciar o Mini Deck Bridge agora`**: a bridge inicia automaticamente em segundo plano e já se conecta ao Mini Deck.

### 📦 Como Gerar o Instalador a partir do Código-Fonte
Basta executar [`build_installer.bat`](build_installer.bat) na raiz do projeto:
1. Localiza automaticamente o **Inno Setup Compiler (`ISCC.exe`)** — ou instala o `JRSoftware.InnoSetup` via `winget` caso ainda não esteja presente.
2. Monta e valida o runtime Python portátil assinado via [`backend/prepare_portable_runtime.ps1`](backend/prepare_portable_runtime.ps1).
3. Compila [`backend/installer.iss`](backend/installer.iss) e valida o executável final em **`dist/MiniDeckSetup.exe`**.

---

## ✨ Detalhamento dos Módulos

### 🏠 1. Casa Inteligente — Robô Pierre (`screen_smarthome`)
- **Operação 100% Autônoma via Wi-Fi:** controla o robô aspirador diretamente pelo ESP32-S3 via HTTPS (VPS Coolify / FastAPI / Tuya OpenAPI), sem precisar do PC ligado.
- **Arquitetura Dual-Core (FreeRTOS):** todas as chamadas TLS (`WiFiClientSecure`) rodam em task dedicada no **Core 0**, mantendo o LVGL e a fluidez de toque intactos no **Core 1**.
- **Polling Inteligente:** consulta `/api/v1/vacuum/status` ao entrar na tela e mantém atualização suave a cada 30 s apenas enquanto a tela estiver aberta.

### 🎮 2. Hub de Jogos Dinâmico & Game HUD (`screen_games` + `screen_game_hud`)
- **Steam Auto-Scan:** localiza automaticamente a Steam via Registro do Windows (`HKCU\Software\Valve\Steam`), lê todas as bibliotecas em `libraryfolders.vdf` e importa todos os jogos instalados via `appmanifest_*.acf` (filtrando ferramentas internas como Steamworks, Proton e Redistributables).
- **Jogos Personalizados (`config.json`):** mescla jogos manuais/não-Steam (como **WARDOGS**) com a biblioteca Steam sem duplicatas e com **hot-reload automático** (basta salvar o arquivo para atualizar os botões no display sem regravar o ESP32).
- **Game HUD Dedicado:** telemetria ao vivo de CPU/GPU/RAM, slider lateral exclusivo para o **volume do jogo ativo**, botão discreto **`<`** no cabeçalho para retornar à lista de jogos e proteção via `psutil` contra reabertura de jogos já em execução.
- **CS2 GSI C4 Timer (40s — Ultra-Low Latency):** servidor HTTP local em `127.0.0.1:3000` com `buffer: 0.0`, `throttle: 0.0`, `TCP_NODELAY` no WebSocket e `WiFi.setSleep(false)` no ESP32, com alertas visuais críticos (< 10s / < 5s).

### 📊 3. Monitor de Hardware Contínuo com Anti-Standby (`screen_hardware`)
- Telemetria em tempo real (1,5s) com uso (`%`) e temperaturas (`°C`) de **CPU** (PDH/WMI) e **GPU NVIDIA** (`nvml.dll`, sem subprocessos), além de **RAM** (GB e `%`) e **Disco C:**, com alerta visual acima de 80°C.
- **Proteção Anti-Standby Inteligente:** o firmware bloqueia automaticamente a entrada no descanso de tela enquanto o display estiver em **`screen_hardware`**, **`screen_games`** ou **`screen_game_hud`**, permitindo manter o monitor de temperaturas ou o HUD do jogo sempre visíveis.

### ⚙️ 4. Configurações Modulares com PWM (`screen_settings`)
Hub 2×2 com telas dedicadas e confortáveis para toque:
- **📶 Wi-Fi (`screen_wifi_manager`):** sistema **Multi-Wi-Fi** com até **4 redes salvas na NVS** (`Preferences.h`), auto-seleção no boot pela rede conhecida com melhor RSSI, scanner assíncrono, teclado virtual LVGL completo (`480×240`) e fallback seguro de 12s em caso de falha.
- **ᛒ Bluetooth do PC:** controle bidirecional do rádio Bluetooth do Windows via WinRT (`Windows.Devices.Radios`).
- **💡 Tela & Brilho (`screen_brightness`):** slider horizontal (`10%–100%`) e presets rápidos (`25%`, `60%`, `100%`) com controle por hardware **PWM LEDC** (`GFX_BL` — GPIO 1 na Guition JC3248W535C / configurável para GPIO 27 em variantes ESP32-3248S035) persistido na NVS.
- **ℹ️ Sistema / Info (`screen_system_info`):** versão do firmware, Heap RAM / PSRAM / Flash livres ao vivo, IP do PC conectado, seletor de **Standby / Auto-Sleep** (`Desativado`, `2 min`, `5 min`, `10 min`), calibração touch e reinicialização segura (`ESP.restart()`).

### 🌙 5. Descanso de Tela Inteligente (`screen_screensaver`)
- Relógio digital grande (`48 px`), data em português via NTP (`GMT-3`) e **clima em tempo real de São Luís** (Open-Meteo API, atualizado a cada 30 min) com dimerização suave do brilho.
- Acionado automaticamente por inatividade real do PC (`GetLastInputInfo` > 5 min), suspensão/queda do WebSocket (> 20s) ou tempo de standby configurado — respeitando o bloqueio **Anti-Standby** nas telas de Hardware e Jogos.
- Desperta instantaneamente ao tocar na tela (toque consumido com segurança) ou ao mexer no mouse/teclado do PC.

### 🎚️ 6. Mixer de Áudio, Player de Mídia & Atalhos Configuráveis
- **Mixer de Áudio (`screen_audio`):** controle independente (0–100% + Mute) de **Master**, **Navegador**, **Voz/Discord** e **Jogo Ativo**, com recuperação automática **Hot-Plug WASAPI** ao conectar/desconectar fones Bluetooth ou headsets USB.
- **Player de Mídia (`screen_media`):** integração nativa com o **Windows Media Manager (WinRT SMTC)** exibindo faixa/vídeo, artista, controles **Anterior / Play-Pause / Próximo** e volume do navegador.
- **Atalhos Configuráveis (`screen_macros`):** grade dinâmica alimentada por `config.json` (apps locais, protocolos `steam://`/`discord://` e URLs).
- **Header Universal:** relógio NTP, botão **Home**, status de conexão e botão rápido de **Mute do Microfone** acessíveis em todas as telas.

---

## 📝 Configuração Dinâmica (`config.json`)

Edite `config.json` (pelo atalho **Editar Jogos e Atalhos** no Menu Iniciar ou em `backend/config.json`) e salve — as mudanças sincronizam em tempo real via hot-reload:

```json
{
  "games": [
    {
      "id": "cs2",
      "name": "CS2",
      "process": "cs2.exe",
      "launch": "steam://rungameid/730",
      "has_c4": true
    },
    {
      "id": "pubg",
      "name": "PUBG",
      "process": "TslGame.exe",
      "launch": "steam://rungameid/578080",
      "has_c4": false
    },
    {
      "id": "wardogs",
      "name": "WARDOGS",
      "process": "WardogsClient-Win64-Shipping.exe",
      "launch": "steam://rungameid/1867240",
      "has_c4": false
    }
  ],
  "macros": [
    { "id": "edge", "name": "EDGE", "target": "msedge.exe" },
    { "id": "steam", "name": "STEAM", "target": "steam.exe" },
    { "id": "discord", "name": "DISCORD", "target": "Discord.exe" },
    { "id": "disney", "name": "DISNEY+", "target": "https://www.disneyplus.com" },
    { "id": "max", "name": "MAX", "target": "https://www.max.com" }
  ]
}
```

---

## 🎧 Manual de Configuração — Mute Exclusivo do Discord (Local RPC)

O botão dinâmico **`[ DC ]`** se comunica diretamente com o Discord Desktop pelo pipe local do Windows (`\\.\pipe\discord-ipc-0`). Para liberar o controle de voz na sua própria conta (gratuito e sem necessidade de aprovação pública), basta fazer esta configuração **uma única vez**:

### Passo 1 — Criar o Aplicativo no Discord Developer Portal
1. Acesse https://discord.com/developers/applications logado na mesma conta do seu Discord Desktop.
2. Clique em **New Application**, dê um nome (ex.: `Mini Deck IoT`) e confirme.

### Passo 2 — Copiar `Client ID`, Gerar `Client Secret` e Adicionar Redirect
1. No menu lateral esquerdo, abra a aba **OAuth2** *(não use a "Public Key" de General Information)*.
2. Na seção **Client information**:
   - Copie o **Client ID** (*ID do aplicativo*).
   - Em **Client Secret**, clique em **Reset Secret** (*Redefinir segredo*), confirme e copie o segredo gerado.
3. Ainda na página **OAuth2**, role até **Redirects**, clique em **Add Redirect**, digite exatamente:
   ```text
   http://127.0.0.1
   ```
   e clique em **Save Changes**.

### Passo 3 — Criar o Arquivo `discord_rpc.json`
Crie o arquivo `discord_rpc.json` usando como base [`backend/discord_rpc.example.json`](backend/discord_rpc.example.json):
- **Se instalou pelo `MiniDeckSetup.exe`:** salve em `%LOCALAPPDATA%\MiniDeck\discord_rpc.json` (atalho rápido: *Menu Iniciar → Mini Deck Bridge → Abrir Pasta de Instalação*).
- **Se roda direto do repositório:** salve em `backend/discord_rpc.json`.

Conteúdo do arquivo:
```json
{
  "client_id": "SEU_CLIENT_ID_AQUI",
  "client_secret": "SEU_CLIENT_SECRET_AQUI",
  "redirect_uri": "http://127.0.0.1"
}
```

### Passo 4 — Autorização Única no Discord
1. Com o aplicativo do **Discord aberto no PC**, aguarde até **5 segundos** (a bridge possui *hot-reload* automático e não precisa ser reiniciada).
2. O próprio Discord exibirá um pop-up nativo perguntando se deseja autorizar o `Mini Deck IoT`. Clique em **Autorizar**.
3. Pronto! O token OAuth2 fica salvo localmente em `discord_rpc_token.json` e é renovado automaticamente. Sempre que você entrar em um canal de voz, o botão **`[ DC ]`** aparecerá ao lado do `MIC` em todas as telas do Mini Deck, e desaparecerá assim que você sair da call.

> 🔒 **Segurança:** `discord_rpc.json` e `discord_rpc_token.json` estão listados no `.gitignore` e nunca são enviados ao Git.

---

## 🔐 Credenciais Locais (`secrets.h` e `discord_rpc.json`)

Nenhuma senha, SSID, token da API Smart Home ou segredo OAuth2 do Discord fica exposto no Git (`firmware/include/secrets.h`, `backend/discord_rpc.json` e `backend/discord_rpc_token.json` estão no `.gitignore`).
- **Firmware ESP32:** copie [`firmware/include/secrets.h.example`](firmware/include/secrets.h.example) para `firmware/include/secrets.h` para definir opcionalmente a rede Wi-Fi padrão de fábrica e as credenciais da API Smart Home (`PIERRE_API_BASE_URL` e `PIERRE_API_TOKEN`).
- **Discord RPC (Windows):** siga o manual acima usando [`backend/discord_rpc.example.json`](backend/discord_rpc.example.json).
- Sem Wi-Fi pré-configurado em `secrets.h`, basta cadastrar até 4 redes pelo teclado virtual em **⚙️ Configurações → Wi-Fi**.

---

## 🛠️ Setup de Desenvolvimento & Build

### 1. Preparar Ambiente Python & Gerar Instalador
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
.\build_installer.bat
```

### 2. Compilar e Gravar o Firmware ESP32-S3
```powershell
pio run -d firmware --target upload
```

### Stack & Tecnologias
- **Hardware:** Guition **JC3248W535C** (ESP32-S3-N16R8, 16 MB Flash, 8 MB OPI PSRAM, display IPS 3.5" 480×320 QSPI AXS15231B + touch capacitivo I²C).
- **Firmware:** PlatformIO / Arduino-ESP32, `Arduino_GFX`, `LVGL 8.3.11`, `ArduinoJson 7`, `WebSocketsServer`, `HTTPClient`, `WiFiClientSecure`, FreeRTOS Dual-Core, `Preferences` (NVS).
- **Smart Home Cloud:** Microserviço FastAPI em Docker (Coolify VPS) + Tuya OpenAPI (KaBuM! Smart 800 Pro).
- **Backend Windows & Distribuição:** Python 3.14 portátil assinado (`pycaw`, `websockets`, `psutil`, `comtypes`, `winrt-Windows.Media.Control`, `winrt-Windows.Devices.Radios`), cliente **Discord Local RPC/IPC** (`ctypes` Named Pipes), executores silenciosos `wscript.exe`/`pythonw.exe` e empacotamento via **Inno Setup 6** (`MiniDeckSetup.exe`).
