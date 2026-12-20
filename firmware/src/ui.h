#pragma once

#include <lvgl.h>
#include <stdint.h>

// Fontes externas oficiais (assets Phosphor + Inter em firmware/src/assets/)
LV_FONT_DECLARE(phosphor_20);
LV_FONT_DECLARE(phosphor_28);
LV_FONT_DECLARE(phosphor_32);
LV_FONT_DECLARE(phosphor_42);
LV_FONT_DECLARE(inter_16);
LV_FONT_DECLARE(inter_medium_16);
LV_FONT_DECLARE(inter_bold_16);

// Ícones Phosphor (UTF-8 verificados em phosphor_20/28/32/42.c)
#define PH_ICN_MIXER     "\xEE\x88\xA8" // U+E228 Faders / Mixer
#define PH_ICN_BT        "\xEE\x83\x9A" // U+E0DA Bluetooth
#define PH_ICN_BT_OFF    "\xEE\x83\x9E" // U+E0DE Bluetooth Slash
#define PH_ICN_CROSSHAIR "\xEE\x87\x8A" // U+E1CA Crosshair / CS2 C4
#define PH_ICN_FILM      "\xEE\x89\x80" // U+E240 FilmSlate / Disney+
#define PH_ICN_FIRE      "\xEE\x89\x82" // U+E242 Fire / C4 Plantada
#define PH_ICN_GAME      "\xEE\x89\xAE" // U+E26E Gamepad / Steam
#define PH_ICN_GEAR      "\xEE\x89\xB0" // U+E270 Gear / Configurações
#define PH_ICN_HOME      "\xEE\x8B\x82" // U+E2C2 Home
#define PH_ICN_INFO      "\xEE\x8B\x8E" // U+E2CE Info / Sistema
#define PH_ICN_LOCK      "\xEE\x8B\xBA" // U+E2FA Lock / Rede Protegida
#define PH_ICN_SMART     "\xEE\x8B\x9C" // U+E2DC Lightbulb / Brilho
#define PH_ICN_SEARCH    "\xEE\x8C\x8C" // U+E30C MagnifyingGlass / Scan
#define PH_ICN_MIC_ON    "\xEE\x8C\xA6" // U+E326 Microphone On
#define PH_ICN_MIC_OFF   "\xEE\x8C\xA8" // U+E328 Microphone Slash
#define PH_ICN_MPLAY     "\xEE\x8C\xB4" // U+E334 MonitorPlay / Max
#define PH_ICN_MUSIC     "\xEE\x8D\x80" // U+E340 Music Notes / Mídia
#define PH_ICN_PAUSE     "\xEE\x8E\xA0" // U+E3A0 Pause
#define PH_ICN_PLAY      "\xEE\x8F\x92" // U+E3D2 Play
#define PH_ICN_POWER     "\xEE\x8F\x9A" // U+E3DA Power / Reiniciar
#define PH_ICN_PREV      "\xEE\x90\xAE" // U+E42E SkipBack / Anterior
#define PH_ICN_NEXT      "\xEE\x90\xB0" // U+E430 SkipForward / Próximo
#define PH_ICN_WARNING   "\xEE\x93\xA0" // U+E4E0 Warning / C4 Crítico
#define PH_ICN_WIFI      "\xEE\x93\xAA" // U+E4EA Wi-Fi High / Rede
#define PH_ICN_WIFI_OFF  "\xEE\x93\xB0" // U+E4F0 Wi-Fi Slash
#define PH_ICN_APP       "\xEE\x97\x9A" // U+E5DA SquaresFour / Atalhos
#define PH_ICN_CPU       "\xEE\x98\x90" // U+E610 CPU / Hardware
#define PH_ICN_GPU       "\xEE\x8C\xB2" // U+E332 Monitor / GPU
#define PH_ICN_DISCORD   "\xEE\x98\x9A" // U+E61A Discord
#define PH_ICN_BROWSER   "\xEE\x98\xBA" // U+E63A Browser / Globe
#define PH_ICN_VOL       "\xEE\x99\xAE" // U+E66E Speaker / Volume

enum UiConnState : uint8_t {
    UI_CONN_WAITING = 0,      // Aguardando conexão do PC (âmbar)
    UI_CONN_SYNCED = 1,       // Sincronizado via Serial USB (verde)
    UI_CONN_WIFI = 2,         // Conectado via WebSocket Wi-Fi (verde)
    UI_CONN_DISCONNECTED = 3, // Timeout / desconectado (vermelho)
};

enum UiScreenId : uint8_t {
    UI_SCREEN_HOME = 0,
    UI_SCREEN_AUDIO = 1,
    UI_SCREEN_MEDIA = 2,
    UI_SCREEN_HARDWARE = 3,
    UI_SCREEN_MACROS = 4,
    UI_SCREEN_GAMES = 5,
    UI_SCREEN_GAME_HUD = 6,
    UI_SCREEN_SETTINGS = 7,
    UI_SCREEN_WIFI = 8,
    UI_SCREEN_BRIGHTNESS = 9,
    UI_SCREEN_SYSTEM = 10,
    UI_SCREEN_SCREENSAVER = 11,
    UI_SCREEN_SMARTHOME = 12,
};

enum UiPierreState : uint8_t {
    UI_PIERRE_UNKNOWN  = 0,
    UI_PIERRE_CHARGING = 1,
    UI_PIERRE_DOCKING  = 2,
    UI_PIERRE_CLEANING = 3,
    UI_PIERRE_PAUSED   = 4,
    UI_PIERRE_IDLE     = 5,
    UI_PIERRE_ERROR    = 6,
};

enum UiPierreSuction : uint8_t {
    UI_SUCTION_UNKNOWN = 0,
    UI_SUCTION_GENTLE  = 1,
    UI_SUCTION_NORMAL  = 2,
    UI_SUCTION_STRONG  = 3,
};

enum UiPierreCistern : uint8_t {
    UI_CISTERN_UNKNOWN = 0,
    UI_CISTERN_CLOSED  = 1,
    UI_CISTERN_LOW     = 2,
    UI_CISTERN_MIDDLE  = 3,
    UI_CISTERN_HIGH    = 4,
};

struct UiWifiNetwork {
    char ssid[33];
    int32_t rssi;
    bool secured;
};

struct UiGameItem {
    char id[24];
    char name[24];
    bool has_c4;
};

struct UiMacroItem {
    char id[24];
    char name[24];
};

using UiVolumeCallback      = void (*)(const char *target, int value);
using UiMuteCallback        = void (*)(const char *target);
using UiMediaCallback       = void (*)(const char *action);
using UiScreenCallback      = void (*)(const char *screen_name);
using UiMacroCallback       = void (*)(const char *action);
using UiLaunchGameCallback  = void (*)(const char *game_id);
using UiPcBluetoothCallback = void (*)(void);
using UiWifiScanCallback     = void (*)(void);
using UiWifiConnectCallback  = void (*)(const char *ssid, const char *password);
using UiPierreActionCallback  = void (*)(const char *action); // "start", "pause", "dock", "seek", "refresh"
using UiPierreSettingCallback = void (*)(const char *code, const char *value); // "suction"|"cistern"
using UiDiscordMuteCallback   = void (*)(void);

// Inicializa arquitetura multi-screen LVGL (Home, Mixer, Mídia, Hardware, Atalhos, Jogos, Game HUD, Config, SmartHome)
void ui_init(
    UiVolumeCallback on_volume_change,
    UiMuteCallback on_mute_toggle,
    UiMediaCallback on_media_action = nullptr,
    UiScreenCallback on_screen_change = nullptr,
    UiMacroCallback on_macro_action = nullptr,
    UiLaunchGameCallback on_launch_game = nullptr,
    UiPcBluetoothCallback on_pc_bt_toggle = nullptr,
    UiWifiScanCallback on_wifi_scan = nullptr,
    UiWifiConnectCallback on_wifi_connect = nullptr,
    UiPierreActionCallback on_pierre_action = nullptr,
    UiPierreSettingCallback on_pierre_setting = nullptr,
    UiDiscordMuteCallback on_discord_mute = nullptr);

// Navegação entre telas
void ui_show_screen(UiScreenId screen_id, bool animate = true);

// Sincronização vinda do PC (não dispara eventos de volta)
void ui_sync_volume(const char *target, int value);
void ui_sync_mute(const char *target, bool muted);
void ui_sync_label(const char *target, const char *label);
void ui_sync_media(const char *title, const char *artist, bool playing);
void ui_sync_stats(
    int cpu_pct,
    int cpu_temp,
    int gpu_pct,
    int gpu_temp,
    int ram_pct,
    const char *ram_used,
    const char *ram_total,
    int disk_pct = -1);
void ui_sync_cs2_c4(const char *state, int time_left);
void ui_sync_pc_bluetooth(bool enabled);
void ui_sync_discord_voice(bool in_voice, bool muted);
void ui_sync_games_config(const UiGameItem *games, int count);
void ui_sync_macros_config(const UiMacroItem *macros, int count);
void ui_set_conn_state(UiConnState state);
void ui_set_pc_connected(bool connected);
void ui_set_status_text(const char *text);

// Indicadores de Wi-Fi, Scanner, Relógio/Data (NTP), Clima e Sistema
void ui_set_wifi_status(bool connected, const char *ip_str, const char *ssid = nullptr, int32_t rssi = 0);
void ui_set_wifi_scan_results(const UiWifiNetwork *networks, int count);
void ui_set_wifi_scan_status(const char *status_text);
void ui_set_clock_text(const char *hhmm);
void ui_set_date_text(const char *date_str);
void ui_sync_weather(int temp_c, const char *city);
void ui_set_system_metrics(uint32_t free_heap_kb, uint32_t free_psram_kb, uint32_t free_flash_kb, const char *host_ip);

// Descanso de Tela Inteligente (Screensaver)
void ui_enter_screensaver();
void ui_wake_screensaver();
bool ui_is_screensaver_active();
UiScreenId ui_get_active_screen();
bool ui_is_wifi_modal_open();

// Casa Inteligente — Robô Aspirador Pierre (atualização thread-safe a partir do Core 1)
void ui_sync_pierre_status(
    bool online,
    int battery_pct,
    bool charging,
    UiPierreState state,
    UiPierreSuction suction,
    UiPierreCistern cistern,
    const char *status_text,
    bool busy);
void ui_show_pierre_feedback(const char *message, bool is_error = false);

// Controle de brilho PWM, Standby NVS e Reinicialização (implementados em main.cpp)
void set_screen_brightness(uint8_t percentage);
uint8_t get_screen_brightness();
void save_screen_brightness(uint8_t percentage);
void set_screensaver_dim(bool dimmed);
uint8_t get_standby_minutes(); // 0=Desativado, 2, 5, 10
void set_standby_minutes(uint8_t minutes);
void restart_esp32_device();
