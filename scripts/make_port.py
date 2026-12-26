#!/usr/bin/env python3
# 从 vendor/nuked 原始源码生成 headless 移植版（mcu_port.cpp / lcd_port.cpp）
# 只做最小改动：去掉 SDL 音频/窗口依赖，暴露环形缓冲与 LCD 帧缓冲。
import sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
src = root / "vendor" / "nuked"

def patch(name, rules):
    t = (src / name).read_text(encoding="utf-8", errors="replace")
    for old, new in rules:
        if old not in t:
            sys.exit(f"anchor not found in {name}: {old[:60]!r}")
        t = t.replace(old, new, 1)
    return t

mcu = patch("mcu.cpp", [
    ('#include "utf8main.h"\n',
     '/* PORT: 自写 ALSA/线程入口 */\n'
     'extern "C" int Port_OpenAudio(int pageSize, int pageNum);\n'
     'extern "C" void Port_Run(void);\n'),
    ("int main(int argc, char *argv[])\n{",
     "extern \"C\" int NukedAppMain(int argc, char *argv[]);\n\nint NukedAppMain(int argc, char *argv[])\n{"),
    ('    printf("Base path is: %s\\n", argv[0]);\n\n'
     '    if(Files::dirExists(basePath + "/../share/nuked-sc55"))\n'
     '        basePath += "/../share/nuked-sc55";\n',
     '    /* PORT: ROM 目录由 SC55_ROMDIR 环境变量/参数指定 */\n'
     '    {\n'
     '        const char *envRom = getenv("SC55_ROMDIR");\n'
     '        if (envRom && envRom[0]) basePath = envRom;\n'
     '    }\n'),
    ('    if (SDL_Init(SDL_INIT_AUDIO | SDL_INIT_VIDEO | SDL_INIT_TIMER) < 0)\n'
     '    {\n'
     '        fprintf(stderr, "FATAL ERROR: Failed to initialize the SDL2: %s.\\n", SDL_GetError());\n'
     '        fflush(stderr);\n'
     '        return 2;\n'
     '    }\n\n', ''),
    ('    if (!MCU_OpenAudio(audioDeviceIndex, pageSize, pageNum))',
     '    if (!Port_OpenAudio(pageSize, pageNum))'),
    ('    if(!MIDI_Init(port))\n'
     '    {\n'
     '        fprintf(stderr, "ERROR: Failed to initialize the MIDI Input.\\nWARNING: Continuing without MIDI Input...\\n");\n'
     '        fflush(stderr);\n'
     '    }\n', ''),
    ('    MCU_Run();\n\n    MCU_CloseAudio();\n    MIDI_Quit();\n    LCD_UnInit();\n    SDL_Quit();\n',
     '    /* PORT: 只起工作线程，UI 由外置程序接管 */\n    Port_Run();\n\n'),
])

# Port_OpenAudio / Port_ReadSamples / Port_Run / Port_Stop 追加在 mcu_port.cpp 末尾，
# 以便直接访问本文件内的 static 环形缓冲与工作线程。
mcu += r'''
/* ===================== sc55-pocket 移植层 ===================== */
#include <pthread.h>
#include <time.h>
#include <string.h>
#include <stdlib.h>

static int g_audio_rate = 66207;

extern "C" {

int Port_OpenAudio(int pageSize, int pageNum)
{
    audio_page_size = (pageSize / 2) * 2;
    audio_buffer_size = audio_page_size * pageNum;
    sample_buffer = (short*)calloc(audio_buffer_size, sizeof(short));
    if (!sample_buffer) return 0;
    sample_read_ptr = 0;
    sample_write_ptr = 0;
    g_audio_rate = (mcu_mk1 || mcu_jv880) ? 64000 : 66207;
    return 1;
}

/* 取一帧立体声 S16（与上游 audio_callback 相同语义：取出后清零） */
int Port_ReadSamples(short *dst, int frames)
{
    int n = frames * 2;
    if (n > audio_buffer_size) n = audio_buffer_size;
    if (sample_read_ptr + n <= audio_buffer_size)
    {
        memcpy(dst, &sample_buffer[sample_read_ptr], n * sizeof(short));
        memset(&sample_buffer[sample_read_ptr], 0, n * sizeof(short));
    }
    else
    {
        int first = audio_buffer_size - sample_read_ptr;
        memcpy(dst, &sample_buffer[sample_read_ptr], first * sizeof(short));
        memset(&sample_buffer[sample_read_ptr], 0, first * sizeof(short));
        memcpy(dst + first, &sample_buffer[0], (n - first) * sizeof(short));
        memset(&sample_buffer[0], 0, (n - first) * sizeof(short));
    }
    sample_read_ptr = (sample_read_ptr + n) % audio_buffer_size;
    return frames;
}

int Port_GetRate(void) { return g_audio_rate; }
int Port_GetFifoFill(void)
{
    int d = sample_write_ptr - sample_read_ptr;
    if (d < 0) d += audio_buffer_size;
    return audio_buffer_size ? (d * 100 / audio_buffer_size) : 0;
}

static pthread_t g_work_thread;
static pthread_t g_lcd_thread;
static int g_work_started = 0;
static int g_lcd_started = 0;

/* 上游的 LCD 刷新在 GUI 循环里，这里搬到独立线程（15ms 周期） */
static void *PortLcdTramp(void *p)
{
    (void)p;
    while (work_thread_run)
    {
        LCD_Update();
        struct timespec ts = { 0, 15 * 1000 * 1000 };
        nanosleep(&ts, NULL);
    }
    return NULL;
}

static volatile int g_work_alive = 0;

static void *PortThreadTramp(void *p)
{
    work_thread(p);
    g_work_alive = 0;
    return NULL;
}

void Port_Run(void)
{
    if (g_work_started) return;
    work_thread_run = true;
    g_work_alive = 1;
    if (pthread_create(&g_work_thread, NULL, PortThreadTramp, NULL) == 0)
        g_work_started = 1;
    if (pthread_create(&g_lcd_thread, NULL, PortLcdTramp, NULL) == 0)
        g_lcd_started = 1;
}

void Port_Stop(void)
{
    work_thread_run = false;
    /* 上游"等环形缓冲"的内层循环不看退出标志：这里主动排空，让它能跳出 */
    if (g_work_alive)
    {
        static short junk[1024];
        for (int i = 0; i < 400 && g_work_alive; i++)
        {
            Port_ReadSamples(junk, 256);
            struct timespec ts = { 0, 2000000 };
            nanosleep(&ts, NULL);
        }
    }
    if (g_lcd_started)
    {
        if (!g_work_alive) pthread_join(g_lcd_thread, NULL);
        else { pthread_cancel(g_lcd_thread); pthread_detach(g_lcd_thread); }
        g_lcd_started = 0;
    }
    if (g_work_started)
    {
        if (!g_work_alive) pthread_join(g_work_thread, NULL);
        else { pthread_cancel(g_work_thread); pthread_detach(g_work_thread); }
        g_work_started = 0;
    }
    g_work_alive = 0;
}

void Port_FreeAudio(void)
{
    if (sample_buffer) { free(sample_buffer); sample_buffer = NULL; }
}

}
'''

lcd = patch("lcd.cpp", [
    ('    raw = Files::utf8_fopen(m_back_path.c_str(), "rb");\n'
     '    if (!raw)\n'
     '        return;\n'
     '\n'
     '    fread(lcd_background, 1, sizeof(lcd_background), raw);\n'
     '    fclose(raw);\n'
     '\n'
     '    lcd_init = 1;\n',
     '    raw = Files::utf8_fopen(m_back_path.c_str(), "rb");\n'
     '    if (raw)\n'
     '    {\n'
     '        fread(lcd_background, 1, sizeof(lcd_background), raw);\n'
     '        fclose(raw);\n'
     '    }\n'
     '    else\n'
     '    {\n'
     '        /* PORT: 缺少 back.data 时给默认底色，保证 LCD 仍可渲染 */\n'
     '        uint32_t *bg = (uint32_t *)lcd_background;\n'
     '        for (size_t i = 0; i < sizeof(lcd_background) / 4; i++) bg[i] = 0x00201814;\n'
     '    }\n'
     '\n'
     '    lcd_init = 1;\n'),
    ('static uint32_t lcd_buffer[lcd_height_max][lcd_width_max];',
     'static uint32_t lcd_buffer[lcd_height_max][lcd_width_max];\n'
     '/* PORT: 双缓冲快照，UI 只读已完成的帧，避免读到半帧导致闪烁 */\n'
     'static uint32_t lcd_snap[2][268][741];\n'
     'static volatile int lcd_snap_idx = 0;\n'
     'extern "C" const uint32_t *Port_LcdBuffer(int *w, int *h, int *stride)\n'
     '{\n'
     '    if (w) *w = 741;\n'
     '    if (h) *h = 268;\n'
     '    if (stride) *stride = 741;\n'
     '    return &lcd_snap[lcd_snap_idx][0][0];\n'
     '}\n'
     'extern "C" void Port_LcdDumpPpm(const char *path)\n'
     '{\n'
     '    FILE *f = fopen(path, "wb");\n'
     '    if (!f) return;\n'
     '    fprintf(f, "P6\\n741 268\\n255\\n");\n'
     '    const uint32_t *src = &lcd_snap[lcd_snap_idx][0][0];\n'
     '    for (int i = 0; i < 741 * 268; i++)\n'
     '    {\n'
     '        uint32_t c = src[i];\n'
     '        unsigned char px[3] = { (unsigned char)(c & 0xff), (unsigned char)((c >> 8) & 0xff), (unsigned char)((c >> 16) & 0xff) };\n'
     '        fwrite(px, 1, 3, f);\n'
     '    }\n'
     '    fclose(f);\n'
     '}\n'),
    # 每帧渲染完把有效区域拷到备用快照，再翻页（单线程写、UI 读另一页）
    ('        MCU_WorkThread_Unlock();\n\n        SDL_UpdateTexture',
     '        MCU_WorkThread_Unlock();\n\n'
     '        {\n'
     '            int next = 1 - lcd_snap_idx;\n'
     '            for (int r = 0; r < 268; r++)\n'
     '                memcpy(&lcd_snap[next][r][0], &lcd_buffer[r][0], 741 * sizeof(uint32_t));\n'
     '            lcd_snap_idx = next;\n'
     '        }\n\n'
     '        SDL_UpdateTexture'),
])

(root / "port").mkdir(exist_ok=True)
(root / "port" / "mcu_port.cpp").write_text(mcu, encoding="utf-8")
(root / "port" / "lcd_port.cpp").write_text(lcd, encoding="utf-8")
print("port/mcu_port.cpp, port/lcd_port.cpp generated")