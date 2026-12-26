# sc55-pocket Makefile — v3：GS-55 原生引擎（masanaohayashi/Nuked-SC55）
# host    : x86_64 预览/自测
# zig     : aarch64 交叉编译（默认 CardputerZero 固件）
# arm64   : 系统 aarch64-linux-gnu-* 交叉工具链

SRC_CORE := vendor/gs55/sc55_patch.cpp \
            port/GS55Engine.cpp port/lcd_raster.cpp port/core_api.cpp
SRC_C     := vendor/gs55/sha/sha224-256.c
SRC_APP  := src/main.c src/gfx.c src/ui.c src/smf.c src/eq.c src/audio.c src/i18n.c src/imu.c

CXXFLAGS_COMMON := -std=c++20 -O3 -fno-rtti -fno-strict-aliasing -w -Ivendor/gs55 -Iport
CFLAGS_COMMON   := -std=gnu11 -O3 -w -Iport -Isrc
LDFLAGS_COMMON  := -lpthread -lm
LDFLAGS_EXTRA   :=

ZIG ?= /home/user/.local/lib/python3.12/site-packages/ziglang/zig

ifeq ($(TARGET),zig)
CXX := $(ZIG) c++ -target aarch64-linux-gnu.2.28 -mcpu=cortex_a53
CC  := $(ZIG) cc -target aarch64-linux-gnu.2.28 -mcpu=cortex_a53
OUT := build/arm64
LDFLAGS_EXTRA := -s
else ifeq ($(TARGET),arm64)
CXX := aarch64-linux-gnu-g++
CC  := aarch64-linux-gnu-gcc
OUT := build/arm64
LDFLAGS_EXTRA := -s
else
CXX := g++
CC  := gcc
OUT := build/host
endif

CXXFLAGS := $(CXXFLAGS_COMMON)
CFLAGS   := $(CFLAGS_COMMON)

CORE_OBJ := $(patsubst %.cpp,$(OUT)/%.o,$(SRC_CORE)) $(patsubst %.c,$(OUT)/%.o,$(SRC_C))
APP_OBJ  := $(patsubst %.c,$(OUT)/%.o,$(SRC_APP))

all: $(OUT)/sc55-pocket

# 头文件依赖：改 app.h / font_*.h 必须重编所有引用者，
# 否则会出现"结构体布局不一致"的静默内存错乱（字段读成别的值）。
HDRS := $(wildcard src/*.h port/*.h)

$(OUT)/%.o: %.cpp $(HDRS)
	@mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -c $< -o $@

$(OUT)/%.o: %.c $(HDRS)
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(OUT)/sc55-pocket: $(CORE_OBJ) $(APP_OBJ)
	$(CXX) -o $@ $^ $(LDFLAGS_COMMON) $(LDFLAGS_EXTRA)
	@echo "built $@"

clean:
	rm -rf build

.PHONY: all clean