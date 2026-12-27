# 03 · 阶段 1：面包板有线键盘（QMK + Vial）

> **本阶段目标**：用 Raspberry Pi Pico 在面包板上搭出一个 3×4 按键矩阵 + 1 个 EC11 旋钮 + WS2812 灯条，跑通 `vial-qmk` 编译、刷机、正常打字，并在 Vial 网页端实时改键和调灯。

---

## 1. 准备工作（Windows 环境）

### 1.1 安装 QMK MSYS 与克隆 `vial-qmk`

1. 下载并安装 **QMK MSYS**：https://msys.qmk.fm/
2. 打开 **QMK MSYS** 终端，拉取 `vial-qmk`（注意是 `vial-qmk`，不是上游 `qmk_firmware`）：

```bash
mkdir -p /d/keyboard/toolchains
cd /d/keyboard/toolchains
git clone --depth 1 https://github.com/vial-kb/vial-qmk.git
cd vial-qmk
qmk setup -H /d/keyboard/toolchains/vial-qmk -y
```

> [!TIP]
> 如果 GitHub 访问慢，可以先配好代理再执行 `git clone` 和 `make git-submodule`。子模块（尤其是 `chibios`、`pico-sdk`）拉全后就能离线编译。

3. 验证环境能否编译一个官方 RP2040 键盘：

```bash
qmk compile -kb converter/usb_usb/hasu -km default  # 或任意 rp2040 目标，例如:
qmk compile -kb keebio/bdn9/rev2 -km default -e CONVERT_TO=rp2040_ce
```

看到 `Creating UF2 file for deployment` 且退出码为 0，说明工具链完全就绪。

---

## 2. 面包板接线（严格对齐最终引脚表）

使用 [01-spec-architecture.md](01-spec-architecture.md) §4.2 的引脚编号，这样以后换到最终 PCB 时固件逻辑几乎零改动。

### 2.1 3×4 按键矩阵（COL2ROW）

每个按键串联一颗 `1N4148` 二极管，**黑色环（阴极）朝向 ROW（行线）**：

```text
COL0 (GP15) ──┬── [轴 S00] ──|>|──┐
              ├── [轴 S10] ──|>|──┼── ROW1 (GP11)
              └── [轴 S20] ──|>|──┼── ROW2 (GP12)
                                  │
       (S00 的二极管阴极接 ROW0 = GP10)

二极管方向：轴脚 ── 阳极(无环) [1N4148] 阴极(黑环) ── ROW 行线
```

引脚连接表：

| 信号 | Pico GPIO | 物理脚号（Pico） |
| :--- | :--- | :---: |
| ROW0 / ROW1 / ROW2 | GP10 / GP11 / GP12 | Pin 14 / 15 / 16 |
| COL0 / COL1 / COL2 / COL3 | GP15 / GP16 / GP17 / GP18 | Pin 20 / 21 / 22 / 24 |
| EC11 A / B | GP8 / GP9 | Pin 11 / 12 |
| EC11 公共脚 C | GND | Pin 13 |
| EC11 按压脚（原型暂接 R0C3 或单独测试） | 先接矩阵空位，阶段 3 改接 nRF | — |
| WS2812B DIN | GP7（串联 330 Ω 电阻） | Pin 10 |
| WS2812B 5V / GND | VBUS (Pin 40) / GND (Pin 38) | — |

> [!WARNING]
> 原型阶段如果 WS2812B 灯条超过 8 颗且全白满亮度，电流可能超 USB 500 mA。请先剪 4–8 颗测试，并在 `config.h` 里把 `RGB_MATRIX_MAXIMUM_BRIGHTNESS` 限制到 `100`。

---

## 3. 创建你的键盘工程目录

在 `d:\keyboard\firmware\qmk\km65_proto\` 编写代码，然后通过软链接或复制到 `vial-qmk/keyboards/diy/km65_proto/`。

目录结构：

```text
vial-qmk/keyboards/diy/km65_proto/
├── info.json
├── config.h
├── rules.mk
└── keymaps/
    └── vial/
        ├── config.h
        ├── rules.mk
        ├── vial.json
        └── keymap.c
```

### 3.1 `info.json`

```json
{
  "keyboard_name": "KM65 Proto",
  "manufacturer": "DIY",
  "maintainer": "you",
  "processor": "RP2040",
  "bootloader": "rp2040",
  "usb": {
    "vid": "0xFEED",
    "pid": "0x6501",
    "device_version": "0.0.1"
  },
  "diode_direction": "COL2ROW",
  "matrix_pins": {
    "rows": ["GP10", "GP11", "GP12"],
    "cols": ["GP15", "GP16", "GP17", "GP18"]
  },
  "encoder": {
    "rotary": [
      { "pin_a": "GP8", "pin_b": "GP9", "resolution": 4 }
    ]
  },
  "ws2812": {
    "driver": "vendor",
    "pin": "GP7"
  },
  "rgb_matrix": {
    "driver": "ws2812",
    "max_brightness": 100,
    "animations": {
      "solid_color": true,
      "breathing": true,
      "cycle_left_right": true,
      "typing_heatmap": true
    },
    "layout": [
      { "matrix": [0, 0], "x": 0,   "y": 0,  "flags": 4 },
      { "matrix": [0, 1], "x": 75,  "y": 0,  "flags": 4 },
      { "matrix": [0, 2], "x": 150, "y": 0,  "flags": 4 },
      { "matrix": [0, 3], "x": 224, "y": 0,  "flags": 4 }
    ]
  },
  "layouts": {
    "LAYOUT": {
      "layout": [
        { "matrix": [0, 0], "x": 0, "y": 0 },
        { "matrix": [0, 1], "x": 1, "y": 0 },
        { "matrix": [0, 2], "x": 2, "y": 0 },
        { "matrix": [0, 3], "x": 3, "y": 0 },
        { "matrix": [1, 0], "x": 0, "y": 1 },
        { "matrix": [1, 1], "x": 1, "y": 1 },
        { "matrix": [1, 2], "x": 2, "y": 1 },
        { "matrix": [1, 3], "x": 3, "y": 1 },
        { "matrix": [2, 0], "x": 0, "y": 2 },
        { "matrix": [2, 1], "x": 1, "y": 2 },
        { "matrix": [2, 2], "x": 2, "y": 2 },
        { "matrix": [2, 3], "x": 3, "y": 2 }
      ]
    }
  }
}
```

> [!NOTE]
> `ws2812.driver` 填 `"vendor"` 会自动启用 RP2040 的 PIO 硬件状态机驱动灯珠，不占用 CPU 且时序精准。灯珠数量需与 `rgb_matrix.layout` 里的条目数一致（上面示例是 4 颗灯，如接 8 颗就补到 8 条）。

### 3.2 `config.h` 与 `rules.mk`

`config.h`：

```c
#pragma once

#define DEBOUNCE 5
#define FORCE_NKRO  // 默认开启全键无冲（仍可在 Vial 的 QMK Settings 中切换）
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_TIMEOUT 500U
```

`rules.mk`：

```make
ENCODER_ENABLE = yes
RGB_MATRIX_ENABLE = yes
NKRO_ENABLE = yes
```

### 3.3 Vial 专属文件（`keymaps/vial/`）

**先生成唯一 UID**（在 QMK MSYS 里执行）：

```bash
python3 util/vial_generate_keyboard_uid.py
```

把输出粘贴进 `keymaps/vial/config.h`：

```c
#pragma once

#define VIAL_KEYBOARD_UID {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0}  // 替换为命令生成的值
#define VIAL_UNLOCK_COMBO_ROWS { 0, 2 }
#define VIAL_UNLOCK_COMBO_COLS { 0, 3 }  // 同时按左上角和右下角解锁安全操作
#define DYNAMIC_KEYMAP_LAYER_COUNT 4
```

`keymaps/vial/rules.mk`：

```make
VIA_ENABLE = yes
VIAL_ENABLE = yes
ENCODER_MAP_ENABLE = yes
QMK_SETTINGS = yes
```

`keymaps/vial/vial.json`：

```json
{
  "name": "KM65 Proto",
  "vendorId": "0xFEED",
  "productId": "0x6501",
  "lighting": "vialrgb",
  "matrix": { "rows": 3, "cols": 4 },
  "layouts": {
    "keymap": [
      ["0,0", "0,1", "0,2", "0,3", {"x": 0.5}, "0,0\n\n\n\n\n\n\n\n\ne", "0,1\n\n\n\n\n\n\n\n\ne"],
      ["1,0", "1,1", "1,2", "1,3"],
      ["2,0", "2,1", "2,2", "2,3"]
    ]
  }
}
```

> `0,0\n...\ne` 和 `0,1\n...\ne` 是 Vial 用来在界面上渲染旋钮 0 逆时针/顺时针的固定语法。

`keymaps/vial/keymap.c`：

```c
#include QMK_KEYBOARD_H

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [0] = LAYOUT(
        KC_Q,    KC_W,    KC_E,    KC_R,
        KC_A,    KC_S,    KC_D,    KC_F,
        MO(1),   KC_X,    KC_C,    KC_V
    ),
    [1] = LAYOUT(
        RGB_TOG, RGB_MOD, RGB_VAI, RGB_VAD,
        KC_1,    KC_2,    KC_3,    KC_4,
        KC_TRNS, QK_BOOT, KC_MUTE, KC_ENT
    )
};

#if defined(ENCODER_MAP_ENABLE)
const uint16_t PROGMEM encoder_map[][NUM_ENCODERS][NUM_DIRECTIONS] = {
    [0] = { ENCODER_CCW_CW(KC_VOLD, KC_VOLU) },
    [1] = { ENCODER_CCW_CW(RGB_HUD, RGB_HUI) }
};
#endif
```

---

## 4. 编译与刷机

1. 在 QMK MSYS 中编译：

```bash
cd /d/keyboard/toolchains/vial-qmk
qmk compile -kb diy/km65_proto -km vial
```

2. 产物为 `diy_km65_proto_vial.uf2`。
3. 按住 Pico 上的 **BOOTSEL** 按钮插入电脑 USB，电脑会出现一个名为 `RPI-RP2` 的 U 盘。
4. 把 `.uf2` 文件直接拖进 `RPI-RP2`，Pico 自动重启。
5. 打开 Chrome/Edge 访问 https://vial.rocks（或安装 Vial 桌面客户端），点 **Start Vial**，选中 `KM65 Proto`。

---

## 5. 验收标准（全部通过再进阶段 2）

- [ ] 12 个按键在记事本和 Vial Matrix Tester 里全部能准确触发，同时按 6 个以上不鬼键。
- [ ] 在 Vial 里把 `KC_Q` 改成 `KC_Z`，拔插 USB 后修改依然生效（说明 RP2040 模拟 EEPROM 正常）。
- [ ] EC11 顺/逆时针调节音量正常，且能在 Vial 里重映射。
- [ ] 按住 `MO(1)` 再按第一行键能开关 RGB、切换灯效和亮度；在 Vial 的 Lighting 页也能实时调色。
- [ ] 按住 `MO(1)` + `QK_BOOT` 能无需按板载按钮直接进入 `RPI-RP2` 刷机模式。

---

## 6. 常见坑排查

| 现象 | 常见原因 | 排查方式 |
| :--- | :--- | :--- |
| 整行或整列没反应 | 某一颗二极管焊反，或面包板杜邦线接触不良 | 万用表二极管档测每颗 1N4148，正向压降约 0.5–0.7 V |
| 按一个键出整行字符 | 某两列短路，或二极管装反导致反向导通 | 拔电用通断档测相邻列 |
| Vial 找不到设备 | `VIAL_ENABLE` 未开，或 `vial.json` 语法有误 | 先检查设备管理器是否有 HID Keyboard + Raw HID |
| WS2812 乱闪或不亮 | GP7 3.3V 电平略低于 5V 供电灯珠的高电平门槛 | 原型时可把灯条改接 3.3V 临时验证；最终 PCB 已设计 `SN74LV1T34` 电平转换 |
| 旋钮转一格跳两格 | EC11 定位格与脉冲比不匹配 | 把 `info.json` 的 `resolution` 在 `2` 和 `4` 之间切换 |
