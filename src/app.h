/* app.h — 全局状态 */
#pragma once
#include <stdint.h>
#include "eq.h"
#include "smf.h"

#define MAX_TRACKS 512

typedef enum { V_PANEL = 0, V_LCD, V_PLAY, V_EQ, V_DAC, V_DIAG, V_COUNT } view_t;

typedef enum {
    K_NONE = 0, K_UP, K_DOWN, K_LEFT, K_RIGHT, K_ENTER, K_ESC, K_TAB,
    K_SPACE, K_PLUS, K_MINUS, K_1, K_2, K_3, K_4, K_5, K_6, K_7, K_8, K_9,
    K_M, K_L, K_Q, K_R, K_S, K_P, K_X, K_F, K_I, K_C,
    K_VOLDOWN, K_VOLUP, K_G,
    K_PLAYPAUSE, K_NEXT, K_PREV, K_MUTE, K_HOME, K_END, K_PGUP, K_PGDN,
    K_V, K_INS, K_BLUP, K_BLDOWN,
    K_W, K_A, K_D, K_E, K_N, K_Z,   /* 无 fn 方向/走带键（3.4.8） */
    K_O, K_Y, K_HELP,               /* 3.4.9：循环模式 / 中英切换 / 键位帮助浮层 */
} skey_t;

typedef struct {
    dac_cfg_t dac;
    eq_t     *eq;

    /* 播放列表（3.4.7 起带目录层级） */
    char      list[MAX_TRACKS][160];
    char      title[MAX_TRACKS][64];   /* 从 MIDI meta 0x03 读出的曲子名（懒加载） */
    unsigned char title_ok[MAX_TRACKS];
    unsigned char isdir[MAX_TRACKS];   /* 0 = .mid 文件，1 = 子目录，2 = 上级目录(..) */
    int       nlist;
    int       list_sel;
    int       cur_idx;                 /* 当前播放曲在列表中的下标 */
    smf_t    *cur;
    int       loop;
    int       play_mode;               /* 0 = 顺序播放，1 = 乱序播放 */
    int       auto_next;               /* 一首放完自动下一首 */
    int       fav_only;                /* 列表只显示收藏夹 */
    char      mididir[192];            /* MIDI 库根目录（= ~/sc55-midi） */
    char      brow[224];               /* 当前浏览的目录（根目录或它的子目录） */

    /* 面板参数（16 声部） */
    int       part;             /* 1..16 当前声部 */
    int       part_vol[16];
    int       part_pan[16];
    int       part_rev[16];
    int       part_cho[16];
    int       part_mute[16];
    int       panel_row;        /* 0..7 面板参数行 */
    int       transpose;
    int       speed;

    /* 视图与光标 */
    int       view;
    int       eq_band;
    int       eq_preset;
    int       dac_row;
    int       lcd_src;          /* 0 = CORE(ROM)，1 = PLAYER(自绘页) */
    int       lcd_page;         /* 0..7 */
    int       lcd_mode;         /* 2=全景整幅contain(默认) 0=1:1原生 1=铺满cover 3=点阵直出 */
    int       lcd_fit;          /* 兼容旧字段：= (lcd_mode != 0) */
    int       lcd_pan_x;        /* 1:1 模式下的视口偏移 */
    int       lcd_pan_y;
    uint32_t  lcd_hint_ms;      /* 液晶页操作提示的自动隐藏时间 */

    /* 运行状态 */
    int       rom_ok;
    char      romset[24];
    int       volume;           /* 0..100 -> master */
    char      toast[40];
    uint32_t  toast_ms;
    uint32_t  vol_osd_ms;       /* 音量 OSD 显示截止时间 */
    uint32_t  help_ms;          /* 键位帮助浮层显示截止时间（0 = 关） */
    int       last_code;        /* 最近一次按键的原始 keycode（帮助浮层里显示，便于核对键帽） */
    int       last_mapped;      /* 最近一次按键被映射成的动作（skey_t） */
    int       muted_out;        /* 输出静音（fn+A），记住静音前音量 */
    int       vol_before_mute;
    uint32_t  boot_ms;
    int       fps;

    /* DAC 页可选项 */
    int       out_rate_idx;     /* 0=48000 1=44100 2=66207 */
    int       dither_idx;       /* 0 off 1 TPDF */
    int       bits;             /* 16 / 24 */

    /* 语言与 LCD 配色 */
    int       lang;             /* 0 = 中文，1 = English */
    int       lcd_theme;        /* 0..LCD_THEME_COUNT-1，0 = 原厂琥珀 */
} app_t;

#define LCD_THEME_COUNT 7

extern app_t g_app;

uint32_t now_ms(void);
void     toast(const char *msg);
/* 发送 GS/GM 通道参数 */
void     send_part_volume(int part, int v);
void     send_part_pan(int part, int v);
void     send_part_reverb(int part, int v);
void     send_part_chorus(int part, int v);
void     send_part_key(int part, int semis);
void     send_gs_reset(void);
void     send_gm_reset(void);
void     send_all_notes_off(void);
void     playlist_scan(const char *dir);
void     playlist_rebuild(void);
void     playlist_open(int idx);
void     playlist_enter(int idx);      /* 目录项：进目录 / 返回上级（..） */
int      playlist_up(void);            /* 返回上级目录，1 = 动了，0 = 已在根 */
int      playlist_is_dir(int idx);     /* 目录项返回 1 */
const char *playlist_browse_label(void); /* 相对根目录的路径，给 PLAY 页脚标 */
const char *track_title(int idx);      /* 曲子名（无 meta 时退化到文件名） */
int      playlist_is_fav(int idx);
int      playlist_toggle_fav(int idx); /* 1 加入，0 移出，-1 失败 */
void     app_auto_next(void);          /* 顺序/乱序自动续播检查 */
void     prefs_save(void);             /* 语言/配色/音量/播放模式落盘 */
void     app_backlight_step(int d);    /* fn+U / fn+I：屏幕亮度 ±10 */
int      app_backlight_level(void);    /* 当前亮度 0..100 */