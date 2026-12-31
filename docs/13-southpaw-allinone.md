# 13 · 最终定稿（一体式 · 非模块化）：SP108 左置数字键盘全尺寸三模机械键盘

> **方案定位**：彻底砍掉磁吸模块化（省去从机芯片 CH32V003、WCH-LinkE、磁吸连接器、限流开关与多壳拼接公差），把整把键盘做成**一块主板 + 一块定位板 + 一套一体外壳**。
>
> **形态完全还原你的参考图**：
> - **左侧**：左置数字键盘（18 键，左手小指按回车/加减、食指按退格，右手留出超大鼠标空间）+ 左上角空白区放置 **最左端独立大空间 `EC11` 音量旋钮 + 右侧 `0.91"` 纯平 OLED 状态屏**（左手往最左上角一摸就能从外侧捏转旋钮，屏幕更靠近视线正前方！）。
> - **中间**：美式符号形状 + `Esc & F1–F12` + 日式底排（`無変換 / 2.25u+2.25u 双分裂空格 / 変換 / かな`，已去掉 `Menu`），共 77 键。
> - **右侧**：标准 TKL 导航与方向键区（13 键，正面方向键上方保持极简纯平；2.4G 接收器磁吸收纳仓隐藏在底壳右后壁下方）。
> - **核心配置**：**三模无线（USB-C 有线 / 蓝牙 5.0 3设备 / 2.4G 1000Hz 接收器）+ RP2040（QMK & Vial 实时改键）+ nRF52840 邮票孔无线模组 + 凯华热插拔轴座 + 108 颗单键 RGB + 全键无冲（NKRO）**。

---

## 1. 取消模块化后，整套系统简化了多少？

| 对比项 | 原模块化方案 | **现一体式方案（SP108）** |
| :--- | :--- | :--- |
| PCB 数量 | 主板 + Pogo 小板 + 多个模块板 | **仅 1 块主板 PCB + 1 块 FR4 定位板** |
| 芯片种类 | RP2040 + nRF52840 + 多颗 CH32V003 | **仅 RP2040 + nRF52840**（少学一种芯片和工具链） |
| 砍掉的器件 | CH32V003、WCH-LinkE、6-Pin 磁吸连接器、SY6280 限流芯片、N52 对接磁铁、JST 转接线 | **全部砍掉，立省 ¥150–250 且彻底消灭接触不良风险** |
| 开发阶段 | 7 个阶段 | **直接跳过阶段 2（[archive/04-phase2-module-bus.md](archive/04-phase2-module-bus.md) 作废）**，省 2–3 个周末 |
| OLED 连接 | 经磁吸触点热插拔 | **直接焊/插在主板上（GP2/GP3）**，开机即亮不用做热插拔恢复 |

---

## 2. 整机物理配列与尺寸（总宽 `22.5u × 6.25u`）

```text
x:   0               4  4.25                                             19.25 19.5       22.5u
    ┌──────┬──────────┐  ┌───┐   ┌───┬───┬───┬───┐ ┌───┬───┬───┬───┐ ┌───┬───┬───┬───┐  ┌───┬───┬───┐
y=0 │(旋钮)│0.91"OLED │  │Esc│   │F1 │F2 │F3 │F4 │ │F5 │F6 │F7 │F8 │ │F9 │F10│F11│F12│  │PSc│SLk│Pau│
    └──────┴──────────┘  └───┘   └───┴───┴───┴───┘ └───┴───┴───┴───┘ └───┴───┴───┴───┘  └───┴───┴───┘
     ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ 0.25u (4.76 mm) 标准行间距 ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─
    ┌───┬───┬───┬───┐  ┌───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───────┐  ┌───┬───┬───┐
1.25│Num│ * │ / │BS │  │ ` │ 1 │ 2 │ 3 │ 4 │ 5 │ 6 │ 7 │ 8 │ 9 │ 0 │ - │ = │Bksp 2u│  │Ins│Hom│PgU│
    ├───┼───┼───┼───┤  ├───┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─────┤  ├───┼───┼───┤
2.25│ - │ 7 │ 8 │ 9 │  │Tab  │ Q │ W │ E │ R │ T │ Y │ U │ I │ O │ P │ [ │ ] │ \   │  │Del│End│PgD│
    ├───┼───┼───┼───┤  ├─────┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴┬──┴─────┤  └───┴───┴───┘
3.25│ + │ 4 │ 5 │ 6 │  │Caps  │ A │ S │ D │ F │ G │ H │ J │ K │ L │ ; │ ' │Enter   │  (正面留白整洁)
    ├───┼───┼───┼───┤  ├──────┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴─┬─┴────────┤      ┌───┐
4.25│   │ 1 │ 2 │ 3 │  │Shift   │ Z │ X │ C │ V │ B │ N │ M │ , │ . │ / │Shift 2.75│      │ ↑ │
    │Ent├───┴───┼───┤  ├────┬───┴┬──┴─┬─┴──┬┴───┴───┴───┼───┴┬──┴┬──┴─┬─┴┬────┬────┤  ┌───┼───┼───┐
5.25│   │   0   │ . │  │Alt │Win │無変換│Ctl│SpaceL 2.25│SpaceR 2.25│変換│かな│Ctrl│Fn│Alt │  │ ← │ ↓ │ → │
    └───┴───────┴───┘  └────┴────┴────┴───┴───────────┴───────────┴────┴───┴────┴──┴────┘  └───┴───┴───┘
```

### 2.1 核心机械尺寸
- **三区水平分隔**：左数字区 `4u` + 间隙 `0.25u` (`4.76 mm`) + 主键区 `15u` + 间隙 `0.25u` + 右导航区 `3u` = **总键区宽 `22.5u` (`428.63 mm`)**。
- **总键区高**：顶排 `1u` + 间隙 `0.25u` + 下五排 `5u` = **`6.25u` (`119.06 mm`)**。
- **PCB 尺寸**：约 **`433 × 123 mm`**（在嘉立创常规 `500 mm` 加工范围内，无需超长特制费）。
- **外壳外尺寸**（四周边框 5 mm）：约 **`440 × 130 mm`**。
- **左上角旋钮+屏防卡手尺寸（旋钮在最左上角、屏幕在旋钮右侧）**：
  - `x = 0.9u`（距左键区边缘 `17.15 mm`）、`y = 0.5u`：放 `EC11` 旋钮中心，配 **`Ø18–20 mm` 旋钮帽** + 上壳 **`Ø23.5 mm` 倒角圆孔**。左手手指直接从键盘最左外侧包过去捏旋钮，零阻挡；右侧也是纯平不凸起的 OLED 窗，距下方 `NumLock` 键帽 `14.3 mm`，完全不卡手。
  - `x = 1.8u ~ 4.0u`（中心 `X = 55.25 mm`）：`0.91" (128×32)` OLED 纯平亚克力视窗，紧邻 `Esc` 左侧，视线观察更顺眼。
- **卫星轴清单（全机统一 8 组标准 `2u` PCB 螺丝卫星轴！）**：
  - `2u × 8`：主区 `Backspace`、`Enter`、`LShift`、`RShift`、**`Space_L (2.25u)`**、**`Space_R (2.25u)`**；左数字区 `Enter`（竖装）、`0`（横装）。（全部统一标准 `2u`，零冷门 `3u` 钢丝风险！）

---

## 3. 单颗 RP2040 直扫 108 键秘诀：`12 行 × 11 列` 左右对折双工矩阵

普通 `6 × 21` 矩阵需要 `27` 个引脚，加上串口、OLED、RGB、旋钮就会超出 RP2040 的 30 个 GPIO。
**标准客制化工程解法是「对折双工矩阵（Duplex Matrix）」**：把物理上的 6 行从键盘正中间（`6` 和 `7` 之间）左右切开，左半边 6 行叫 `R0–R5`，右半边 6 行叫 `R6–R11`，左右共用 `C0–C10` 共 11 根列线——**只需 `12 + 11 = 23` 个 GPIO 就能放下 `132` 个键位，且 PCB 走线全是横平竖直、零绕线！**

### 3.1 RP2040 完整引脚分配表（30 个 GPIO 零浪费、零扩展芯片）

| GPIO | 信号名 | 方向 | 说明 |
| :--- | :--- | :---: | :--- |
| `GP0` | `UART0_TX` | 出 | 接 nRF52840 `UART_RX`（1 Mbps；浅休眠时发低脉冲唤醒 nRF） |
| `GP1` | `UART0_RX` | 入 | 接 nRF52840 `UART_TX`（硬件串口中断接收，无需额外 IRQ 线） |
| `GP2` | `I2C1_SDA` | 双向 | 接板载 0.91" OLED（`2.2 kΩ` 上拉到 `3V3_MAIN`） |
| `GP3` | `I2C1_SCL` | 出 | 接板载 0.91" OLED（`2.2 kΩ` 上拉到 `3V3_MAIN`） |
| `GP4` | `RGB_DIN` | 出 | 经 `SN74LV1T34` 电平转换后串联驱动 108 颗 `SK6812 MINI-E` |
| `GP5` | `ENC_A` | 入 | 左上角 EC11 旋钮 A 相（QMK 原生 `ENCODER_MAP` 直接支持！） |
| `GP6` | `ENC_B` | 入 | 左上角 EC11 旋钮 B 相 |
| `GP7–GP12` | `ROW0–ROW5` | 出 | **左半区**第 0~5 行（覆盖左数字键盘 + 主键区左半） |
| `GP13–GP18` | `ROW6–ROW11` | 出 | **右半区**第 0~5 行（覆盖主键区右半 + 右导航方向区） |
| `GP19–GP29` | `COL0–COL10` | 入 | 11 根列线（左右半区对应列在 PCB 上并联，内部上拉） |

> **旋钮按压怎么接？** 和之前一样，左上角 EC11 的**按压开关**一端接 `GND`、一端直连 **nRF52840 的 `KNOB_BTN`** 引脚：深度休眠（`< 100 µA`，RP2040 彻底断电）时按一下旋钮即可唤醒整机；平时由 nRF 经 UART 发 `MSG_KNOB_BTN` 给 RP2040，填入矩阵空位 **`R0C0`**。

### 3.2 `12 × 11` 矩阵坐标全表

**左半区（`R0–R5`，`C0–C3` 为左数字键盘，`C4–C10` 为主区左半）**：

```text
行\列 C0       C1     C2     C3      C4     C5    C6     C7     C8      C9    C10
R0    旋钮按*  ---    ---    ---     Esc    F1    F2     F3     F4      F5    F6
R1    Num      KP *   KP /   KP BS   `      1     2      3      4       5     6
R2    KP -     KP 7   KP 8   KP 9    Tab    Q     W      E      R       T     Y
R3    KP +     KP 4   KP 5   KP 6    Caps   A     S      D      F       G     H
R4    KP Ent   KP 1   KP 2   KP 3    LSft   Z     X      C      V       B     N
R5    ---      KP 0   ---    KP .    LAlt   LWin  無変換  LCtrl  SpcL    SpcR  ---
```

**右半区（`R6–R11`，`C0–C6` 为主区右半，`C7–C9` 为右导航区，`C10` 全空备用）**：

```text
行\列 C0     C1     C2     C3    C4      C5     C6      C7     C8     C9     C10
R6    F7     F8     F9     F10   F11     F12    ---     PSc    SLk    Paus   ---
R7    7      8      9      0     -       =      Bksp    Ins    Home   PgUp   ---
R8    U      I      O      P     [       ]      \       Del    End    PgDn   ---
R9    J      K      L      ;     '       Enter  ---     ---    ---    ---    ---
R10   M      ,      .      /     RSft    ---    ---     ---    Up     ---    ---
R11   変換   かな   RCtrl  Fn    RAlt    ---    ---     Left   Down   Right  ---
```

- 物理轴体总数：左半 `59` 颗 + 右半 `49` 颗 = **`108` 颗轴体**（配 `108` 个凯华热插拔轴座、`108` 颗 `1N4148W` 二极管、`108` 颗 `SK6812 MINI-E`）。

---

## 4. 一体式 KLE 数据（直接复制保存为 `layout/sp108-kle.json`）

打开 http://www.keyboard-layout-editor.com → **Raw data** 粘贴以下数据，将同时用于 **KiCad `kbplacer` 自动摆 108 颗轴/二极管/灯** 和 **定位板 DXF 生成**（左上角 `4u×1u` 已留空给 OLED 与 EC11 圆孔）：

```text
[{x:4.25},"0,4",{x:1},"0,5","0,6","0,7","0,8",{x:0.5},"0,9","0,10","6,0","6,1",{x:0.5},"6,2","6,3","6,4","6,5",{x:0.25},"6,7","6,8","6,9"],
[{y:0.25},"1,0","1,1","1,2","1,3",{x:0.25},"1,4","1,5","1,6","1,7","1,8","1,9","1,10","7,0","7,1","7,2","7,3","7,4","7,5",{w:2},"7,6",{x:0.25},"7,7","7,8","7,9"],
["2,0","2,1","2,2","2,3",{x:0.25,w:1.5},"2,4","2,5","2,6","2,7","2,8","2,9","2,10","8,0","8,1","8,2","8,3","8,4","8,5",{w:1.5},"8,6",{x:0.25},"8,7","8,8","8,9"],
["3,0","3,1","3,2","3,3",{x:0.25,w:1.75},"3,4","3,5","3,6","3,7","3,8","3,9","3,10","9,0","9,1","9,2","9,3","9,4",{w:2.25},"9,5"],
[{h:2},"4,0","4,1","4,2","4,3",{x:0.25,w:2.25},"4,4","4,5","4,6","4,7","4,8","4,9","4,10","10,0","10,1","10,2","10,3",{w:2.75},"10,4",{x:1.25},"10,8"],
[{x:1,w:2},"5,1","5,3",{x:0.25,w:1.25},"5,4",{w:1.25},"5,5",{w:1.25},"5,6","5,7",{w:2.25},"5,8",{w:2.25},"5,9",{w:1.25},"11,0","11,1",{w:1.25},"11,2","11,3",{w:1.25},"11,4",{x:0.25},"11,7","11,8","11,9"]
```

---

## 5. 透光背光 LED、轴体与键帽实现方案（必看避坑！）

要让**透光键帽的字符真正亮得清晰均匀**，必须把 **PCB 灯位方向 + 导光柱轴体 + 透光键帽** 三个环节配套做对：

1. **PCB 必须做「上灯位（North-Facing LED）」——针对正刻透光键帽！**
   - 市面上 99% 的正面透光键帽，透光字符都做在键帽的**上半部（北侧）**。如果 PCB 画成“下灯位”，轴心会把一半光线挡死，字母几乎不亮！
   - **正确画法**：画 PCB 时，把 108 颗轴体全部按 **LED 槽朝上（北侧）** 摆放，凯华热插拔轴座在下方，`SK6812 MINI-E` 反贴灯珠开孔放在轴心的**正上方**，灯光直接垂直照进透光字符正下方。
   - *(如你更喜欢“侧刻透光键帽”+“原厂高度不卡轴”，则反过来选下灯位即可，二选一在画 PCB 摆键前定死。)*
2. **轴体必须选「带导光柱（Light Diffuser）」或全透壳轴体**：
   - 千万别买黑色不透明底壳的轴！选带**独立透明导光柱**的轴（如佳达隆 G Pro 3.0 导光柱版、TTC 导光柱系列、凯华透壳 BOX 轴），同时**现代加长轴心（提前触底轴）还能顺便彻底解决上灯位兼容原厂高度键帽的问题**！
3. **108 颗 RGB 灯珠供电与有线/无线动态亮度**：
   - 108 颗 `SK6812 MINI-E` 经 `SN74LV1T34` 电平转换驱动，4 层板内层铺完整宽铜 `VRGB` 电源网，每隔 15~20 颗灯加一颗 `10 µF` 滤波电容防末端发黄。
   - 固件限制最大亮度 `RGB_MATRIX_MAXIMUM_BRIGHTNESS`（有线可开到 `150–180` 约 `500–700 mA` 高亮透光，切无线电池模式自动降到柔和亮度或一键关灯）；底部装 4000–5000 mAh 薄锂电。
4. **透光键帽采购（含日语标符号 + 3u 空格）**：
   - **定制全透光方案（最还原你这张图）**：淘宝搜「定制透光键帽 / 激光镭雕透光 / 侧透热升华」，把 `sp108-kle-legends.json` 截图直接发给商家定制全套 108 键（含黄色/浅蓝底排、3u 空格、1u `+` 和全部日语假名标点），一套约 ¥150–260。
   - **现成买法**：买一套 **OEM 或 XDA 高度的 PBT 双色注塑透光日文键帽套装**（注意现成套装通常英文字母透光、日语假名是丝印/热升华副刻，并需单配一颗 `3u` 空格）。
5. **隐藏式 2.4G 接收器收纳仓（已挪到底壳右后壁）**：
   - 位于底壳后壁右端 **`X = 392 ~ 408 mm, Z' = -21.0 ~ -13.0 mm`**（完全藏在 PCB 腔体下方、6° 楔形最厚的实心区里，尺寸 `16 × 8 × 深 24 mm`），正面和侧面完全看不见；洞底粘一颗 `Ø6×2 mm` 磁铁吸住接收器金属 USB 头，随取随放不掉落。

---

## 6. 固件配置：`config.h`、`keymap.c` 与 `vial.json`

### 6.1 `config.h` 与 `rules.mk` 核心项

`config.h`：
```c
#pragma once

#define MATRIX_ROWS 12
#define MATRIX_COLS 11
#define DIODE_DIRECTION COL2ROW

#define DEBOUNCE 5
#define FORCE_NKRO                      // 默认开启全键无冲
#define RGB_MATRIX_LED_COUNT 108
#define RGB_MATRIX_MAXIMUM_BRIGHTNESS 100

// 板载 OLED (I2C1: GP2=SDA, GP3=SCL)
#define I2C_DRIVER I2CD1
#define I2C1_SDA_PIN GP2
#define I2C1_SCL_PIN GP3
#define I2C1_CLOCK_SPEED 400000

#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_TIMEOUT 500U
```

`rules.mk`：
```make
CUSTOM_MATRIX = lite        # 扫描 12×11 GPIO 矩阵，并把 nRF 发来的旋钮按压或进 R0C0
ENCODER_ENABLE = yes        # GP5 / GP6 原生编码器
RGB_MATRIX_ENABLE = yes
OLED_ENABLE = yes
OLED_DRIVER = ssd1306
NKRO_ENABLE = yes           # 全键无冲
MOUSEKEY_ENABLE = no        # 禁止暴露鼠标 HID 接口，避免触发 Vanguard / ACE 等内核反作弊误判
```

### 6.2 `keymap.c`（`12 × 11` 完整四层 + 叠加层记忆）

- **层 0（基础层）**：美式符号 + 顺手底排（`無変換` = 拇指 Fn，`変換` = 单击退格/按住 Fn，`かな` = `Win+Space` 切输入法）。
- **层 1（日文叠加层）**：`Fn + N` 一键开关（断电记忆），底排恢复原生 `INT5 / INT4 / INT2`（配合 [references/10-jis-layout.md](references/10-jis-layout.md) §6–§7 在日文系统下使用）。
- **层 2（macOS 叠加层）**：`Fn + M` 一键开关（断电记忆），对调 `Win/Ctrl`，`無変換/変換` 变 Mac `英数/かな`。
- **层 3（Fn 层）**：`Fn + Q/W/E` 切蓝牙 1/2/3（长按 3 秒配对）、`Fn + R` 2.4G 对码、`Fn + A~G` 调灯、`Fn + 旋钮` 调灯光亮度。
- **层 4、5**：空层留给 Vial 自由自定义。

```c
#include QMK_KEYBOARD_H

enum sp_layers { L_BASE = 0, L_JIS, L_MAC, L_FN, L_USER1, L_USER2 };

enum sp_keycodes {
    KM_BT1 = QK_KB_0, KM_BT2, KM_BT3,  // 蓝牙通道 1~3（长按 3 秒配对）
    KM_24G_PAIR,                        // 2.4G 对码
    KM_BATT,                            // 显示电量
    KM_TOG_JIS,                         // 日文叠加层开关（断电记忆）
    KM_TOG_MAC,                         // macOS 叠加层开关（断电记忆）
};

#define BSPC_FN LT(L_FN, KC_BSPC)
#define IME_SW  LGUI(KC_SPC)
#define TROW11  { _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______ }

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [L_BASE] = {
        /* R0 左顶 */ { KC_MUTE, XXXXXXX, XXXXXXX, XXXXXXX, KC_ESC,  KC_F1,   KC_F2,    KC_F3,   KC_F4,   KC_F5,   KC_F6   },
        /* R1 左1  */ { KC_NUM,  KC_PAST, KC_PSLS, KC_BSPC, KC_GRV,  KC_1,    KC_2,     KC_3,    KC_4,    KC_5,    KC_6    },
        /* R2 左2  */ { KC_PMNS, KC_P7,   KC_P8,   KC_P9,   KC_TAB,  KC_Q,    KC_W,     KC_E,    KC_R,    KC_T,    KC_Y    },
        /* R3 左3  */ { KC_PPLS, KC_P4,   KC_P5,   KC_P6,   KC_CAPS, KC_A,    KC_S,     KC_D,    KC_F,    KC_G,    KC_H    },
        /* R4 左4  */ { KC_PENT, KC_P1,   KC_P2,   KC_P3,   KC_LSFT, KC_Z,    KC_X,     KC_C,    KC_V,    KC_B,    KC_N    },
        /* R5 左底 */ { XXXXXXX, KC_P0,   XXXXXXX, KC_PDOT, KC_LALT, KC_LGUI, MO(L_FN), KC_LCTL, KC_SPC,  KC_SPC,  XXXXXXX },

        /* R6 右顶 */ { KC_F7,   KC_F8,   KC_F9,   KC_F10,  KC_F11,  KC_F12,  XXXXXXX,  KC_PSCR, KC_SCRL, KC_PAUS, XXXXXXX },
        /* R7 右1  */ { KC_7,    KC_8,    KC_9,    KC_0,    KC_MINS, KC_EQL,  KC_BSPC,  KC_INS,  KC_HOME, KC_PGUP, XXXXXXX },
        /* R8 右2  */ { KC_U,    KC_I,    KC_O,    KC_P,    KC_LBRC, KC_RBRC, KC_BSLS,  KC_DEL,  KC_END,  KC_PGDN, XXXXXXX },
        /* R9 右3  */ { KC_J,    KC_K,    KC_L,    KC_SCLN, KC_QUOT, KC_ENT,  XXXXXXX,  XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX },
        /* R10右4  */ { KC_M,    KC_COMM, KC_DOT,  KC_SLSH, KC_RSFT, XXXXXXX, XXXXXXX,  XXXXXXX, KC_UP,   XXXXXXX, XXXXXXX },
        /* R11右底 */ { BSPC_FN, IME_SW,  KC_RCTL, MO(L_FN),KC_RALT, XXXXXXX, XXXXXXX,  KC_LEFT, KC_DOWN, KC_RGHT, XXXXXXX },
    },
    [L_JIS] = {
        TROW11, TROW11, TROW11, TROW11, TROW11,
        /* R5  */ { _______, _______, _______, _______, _______, _______, KC_INT5, _______, _______, _______, _______ },
        TROW11, TROW11, TROW11, TROW11, TROW11,
        /* R11 */ { KC_INT4, KC_INT2, _______, _______, _______, _______, _______, _______, _______, _______, _______ },
    },
    [L_MAC] = {
        TROW11, TROW11, TROW11, TROW11, TROW11,
        /* R5  */ { _______, _______, _______, _______, _______, KC_LCTL, KC_LNG2, KC_LGUI, _______, _______, _______ },
        TROW11, TROW11, TROW11, TROW11, TROW11,
        /* R11 */ { KC_LNG1, _______, KC_RGUI, _______, _______, _______, _______, _______, _______, _______, _______ },
    },
    [L_FN] = {
        /* R0  */ { KC_CALC, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______ },
        TROW11,
        /* R2  */ { _______, _______, _______, _______, _______, KM_BT1,  KM_BT2,  KM_BT3,  KM_24G_PAIR, _______, _______ },
        /* R3  */ { _______, _______, _______, _______, _______, RGB_TOG, RGB_MOD, RGB_HUI, RGB_SAI, RGB_VAI, RGB_SPI },
        /* R4  */ { _______, _______, _______, _______, _______, _______, _______, _______, _______, KM_BATT, KM_TOG_JIS },
        TROW11,
        TROW11, TROW11, TROW11,
        /* R9  */ { _______, _______, _______, _______, QK_BOOT, _______, _______, _______, _______, _______, _______ },
        /* R10 */ { KM_TOG_MAC, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______ },
        TROW11,
    },
    [L_USER1] = { TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11 },
    [L_USER2] = { TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11, TROW11 },
};

#if defined(ENCODER_MAP_ENABLE)
const uint16_t PROGMEM encoder_map[][NUM_ENCODERS][NUM_DIRECTIONS] = {
    [L_BASE]  = { ENCODER_CCW_CW(KC_VOLD, KC_VOLU) },
    [L_JIS]   = { ENCODER_CCW_CW(_______, _______) },
    [L_MAC]   = { ENCODER_CCW_CW(_______, _______) },
    [L_FN]    = { ENCODER_CCW_CW(RGB_VAD, RGB_VAI) },
    [L_USER1] = { ENCODER_CCW_CW(_______, _______) },
    [L_USER2] = { ENCODER_CCW_CW(_______, _______) },
};
#endif

/* 叠加层断电记忆 */
typedef union {
    uint32_t raw;
    struct { bool jis : 1; bool mac : 1; };
} user_config_t;
static user_config_t user_config;

void eeconfig_init_user(void) {
    user_config.raw = 0;
    eeconfig_update_user(user_config.raw);
}

void keyboard_post_init_user(void) {
    user_config.raw = eeconfig_read_user();
    if (user_config.jis) layer_on(L_JIS);
    if (user_config.mac) layer_on(L_MAC);
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    if (!record->event.pressed) return true;
    switch (keycode) {
        case KM_TOG_JIS:
            user_config.jis = !user_config.jis;
            layer_invert(L_JIS);
            eeconfig_update_user(user_config.raw);
            return false;
        case KM_TOG_MAC:
            user_config.mac = !user_config.mac;
            layer_invert(L_MAC);
            eeconfig_update_user(user_config.raw);
            return false;
    }
    return true;
}
```

### 6.3 `vial.json`（与真实物理键盘 1:1 对应）

左上角显示旋钮逆时针、按压（`0,0`）、顺时针，其余 108 键完全按你的图片排列：

```json
{
  "name": "SP108 Southpaw",
  "vendorId": "0xFEED",
  "productId": "0x5108",
  "lighting": "vialrgb",
  "matrix": { "rows": 12, "cols": 11 },
  "customKeycodes": [
    { "name": "BT1",     "title": "蓝牙通道 1（长按配对）", "shortName": "BT1" },
    { "name": "BT2",     "title": "蓝牙通道 2（长按配对）", "shortName": "BT2" },
    { "name": "BT3",     "title": "蓝牙通道 3（长按配对）", "shortName": "BT3" },
    { "name": "P24G",    "title": "2.4G 对码",             "shortName": "2.4G" },
    { "name": "BATT",    "title": "显示电量",              "shortName": "Batt" },
    { "name": "TOG_JIS", "title": "日文叠加层开关",         "shortName": "JIS" },
    { "name": "TOG_MAC", "title": "macOS 叠加层开关",       "shortName": "Mac" }
  ],
  "layouts": {
    "keymap": [
      ["0,0\n\n\n\n\n\n\n\n\ne","0,0","0,1\n\n\n\n\n\n\n\n\ne",{"x":1.25},"0,4",{"x":1},"0,5","0,6","0,7","0,8",{"x":0.5},"0,9","0,10","6,0","6,1",{"x":0.5},"6,2","6,3","6,4","6,5",{"x":0.25},"6,7","6,8","6,9"],
      [{"y":0.25},"1,0","1,1","1,2","1,3",{"x":0.25},"1,4","1,5","1,6","1,7","1,8","1,9","1,10","7,0","7,1","7,2","7,3","7,4","7,5",{"w":2},"7,6",{"x":0.25},"7,7","7,8","7,9"],
      ["2,0","2,1","2,2","2,3",{"x":0.25,"w":1.5},"2,4","2,5","2,6","2,7","2,8","2,9","2,10","8,0","8,1","8,2","8,3","8,4","8,5",{"w":1.5},"8,6",{"x":0.25},"8,7","8,8","8,9"],
      ["3,0","3,1","3,2","3,3",{"x":0.25,"w":1.75},"3,4","3,5","3,6","3,7","3,8","3,9","3,10","9,0","9,1","9,2","9,3","9,4",{"w":2.25},"9,5"],
      [{"h":2},"4,0","4,1","4,2","4,3",{"x":0.25,"w":2.25},"4,4","4,5","4,6","4,7","4,8","4,9","4,10","10,0","10,1","10,2","10,3",{"w":2.75},"10,4",{"x":1.25},"10,8"],
      [{"x":1,"w":2},"5,1","5,3",{"x":0.25,"w":1.25},"5,4",{"w":1.25},"5,5",{"w":1.25},"5,6","5,7",{"w":2.25},"5,8",{"w":2.25},"5,9",{"w":1.25},"11,0","11,1",{"w":1.25},"11,2","11,3",{"w":1.25},"11,4",{"x":0.25},"11,7","11,8","11,9"]
    ]
  }
}
```

---

## 7. 外壳制造与键帽采购提醒

1. **外壳尺寸约 `440 × 130 mm`**：
   - **在线一体 3D 打印（推荐）**：嘉立创三维猴支持大尺寸光敏树脂一体打印（选韧性树脂如 8228/9600，一体无接缝，约 ¥120–200）。
   - **亚克力激光切割堆叠（性价比极高、不变形）**：`440 mm` 对激光切割机来说非常小，切 5–6 层 3 mm 磨砂/透明亚克力堆叠锁螺丝，刚性极佳且不屏蔽无线信号，费用约 ¥70–120。
2. **键帽注意小数字区的 `1u +` 与 `1u BS`**：
   - 你的参考图里左置数字键盘为了多放一颗退格键，把 `+` 从竖 2u 改成了 **`1u +` + `1u BS`**。
   - **最省心买法**：选 **等高球帽（如 XDA / MOA / DSA 高度）** 的日文假名大全套（任意 1u 键都能混装，不会有高度差！）；或者选包含增补键（Novelties / 1u `+`）的原厂高度大全套 + 单独配 1 颗 `3u` 空格。

---

## 8. 后续实施路线（注：主控现已升级为单芯 `nRF52840 + ZMK`，请以 [PRD-SP108.md](PRD-SP108.md) 与 [17-sp108-nrf52840-zmk.md](17-sp108-nrf52840-zmk.md) 为准！）

*(以下保留原始分阶段参考链接)*：
1. 早期有线 QMK 原型参考：[archive/03-phase1-wired-qmk.md](archive/03-phase1-wired-qmk.md)
2. 早期双芯无线参考：[archive/05-phase3-wireless.md](archive/05-phase3-wireless.md) & 日文系统设置：[references/10-jis-layout.md](references/10-jis-layout.md)
3. 电源与休眠电流测量：[references/06-phase4-power.md](references/06-phase4-power.md)
4. KiCad PCB 布线规范：[references/07-phase5-pcb.md](references/07-phase5-pcb.md)
5. 外壳参考与整机上电验收：[archive/08-phase6-case.md](archive/08-phase6-case.md)、[15-sp108-assembly-guide.md](15-sp108-assembly-guide.md) & [references/09-phase7-assembly-test.md](references/09-phase7-assembly-test.md)
