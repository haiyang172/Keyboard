# 04 · 阶段 2：磁吸模块总线（I2C + CH32V003 + OLED）

> **本阶段目标**：定义主机与模块之间的 I2C 寄存器协议，用 CH32V003 做出一个可热插拔的旋钮宏键模块（M1），并在同一条总线上接入 OLED 模块（M2）。插上后 QMK 自动识别，模块按键与旋钮可直接出现在 Vial 里改键，拔掉不卡键、不死机。

---

## 1. 模块 I2C 协议规范（`firmware/protocol/module_regs.h`）

主机（RP2040）是唯一 I2C Master（400 kHz），所有扩展模块是 I2C Slave，共享一根开漏中断线 `MOD_INT`（低有效）。

### 1.1 I2C 地址分配

| 7-bit 地址 | 模块类型 | 说明 |
| :---: | :--- | :--- |
| `0x20` | M1 旋钮宏键（主槽） | 4 键 + 2 旋钮 |
| `0x21` | M3 数字小键盘 | 17 键 |
| `0x24` / `0x25` | 同类模块备用地址 | PCB 上留 0 Ω 电阻跳线，支持同时吸两个同类模块 |
| `0x3C` | M2 OLED（SSD1306） | 硬件自带地址，不需要 MCU |

### 1.2 寄存器映射（所有 MCU 模块统一遵守）

```c
// firmware/protocol/module_regs.h
#pragma once
#include <stdint.h>

#define KM_MOD_MAGIC        0x4B  // 'K'
#define KM_MOD_PROTO_VER    0x01

enum km_mod_type {
    KM_MOD_TYPE_NONE   = 0x00,
    KM_MOD_TYPE_M1_KNOB = 0x01,   // 4 keys + 2 encoders (with push)
    KM_MOD_TYPE_M3_NUM  = 0x02,   // 17-key numpad
};

// 寄存器地址（主机先写 1 字节起始寄存器地址，再 Repeated-Start 读 N 字节）
#define REG_MAGIC           0x00  // R: 恒为 0x4B
#define REG_TYPE            0x01  // R: enum km_mod_type
#define REG_PROTO_VER       0x02  // R: 0x01
#define REG_STATUS          0x03  // R: bit0=KEY_CHG, bit1=ENC_CHG, bit2=BOOTED
#define REG_KEY_MAP_0       0x04  // R: 按键位图 bit 0..7（1=按下）
#define REG_KEY_MAP_1       0x05  // R: 按键位图 bit 8..15
#define REG_KEY_MAP_2       0x06  // R: 按键位图 bit 16..23
#define REG_ENC0_DELTA      0x07  // R: int8_t 旋钮 0 步进增量（主机读取后从机自动清零）
#define REG_ENC1_DELTA      0x08  // R: int8_t 旋钮 1 步进增量（读取后自动清零）
#define REG_HOST_LED        0x10  // W: 主机下发（bit0=Caps, bit1=Num, bit2=SleepHint）

// 一次突发读取 REG_STATUS..REG_ENC1_DELTA（共 6 字节）即可拿全所有输入状态！
#define REG_INPUT_START     REG_STATUS
#define REG_INPUT_LEN       6
```

### 1.3 交互规则（关键细节）

1. **防卡键**：主机每 500 ms 做一次在线巡检；任意 I2C 通信连续失败 3 次，主机立刻判定该模块已拔出，**将其对应的虚拟矩阵行全部清零**，防止拔掉模块时按住的键一直卡在按下状态。
2. **中断释放**：模块有按键变化或旋钮转动时，把 `MOD_INT` 拉低（开漏输出低）；当主机读完 `REG_STATUS..REG_ENC1_DELTA` 后，模块清除 `STATUS` 标志并把 `MOD_INT` 释放为高阻态。
3. **热插拔总线锁死恢复**：如果模块在传输半途被拔出，SDA 可能被拉死为低。主机发现 I2C 超时时，临时把 SCL 切回普通 GPIO 输出 **9 个时钟脉冲 + 1 个 STOP**，再重新初始化 I2C1。

---

## 2. 面包板接线

```text
Pico (主控)                    磁吸 6-Pin（原型先用杜邦线/磁吸对插）     CH32V003F4P6 模块 M1
───────────                    ─────────────────────────────────     ────────────────────
3V3(OUT) ───────────────────── Pin 2 (3V3_MOD) ───────────────────── VDD
GND      ───────────────────── Pin 1 (GND)     ───────────────────── VSS
GP2      ──┬──[2.2kΩ→3V3]───── Pin 3 (SDA)     ───────────────────── PC1 (I2C_SDA)
GP3      ──┬──[2.2kΩ→3V3]───── Pin 4 (SCL)     ───────────────────── PC2 (I2C_SCL)
GP4      ──┬──[10kΩ→3V3]────── Pin 5 (INT)     ───────────────────── PD0 (开漏输出)
                                                                     
                               同一总线并联 0.96" OLED (0x3C):
                               OLED VCC→3V3, GND→GND, SDA→GP2, SCL→GP3
```

> [!WARNING]
> **切记**：CH32V003 的 `PD1` 是单线调试脚 **SWIO**，千万不要在代码里把 PD1 复用为普通 GPIO（除非你知道怎么擦除恢复），否则 WCH-LinkE 将无法再次烧录！

M1 模块的 CH32V003F4P6 引脚建议：
- `PC1 / PC2`：I2C1 SDA / SCL（硬件 I2C 从机）
- `PD0`：MOD_INT（开漏输出）
- `PC3 / PC4 / PC5 / PC6`：4 个直连按键（内部上拉，另一端接地，4 个键不需要矩阵和二极管）
- `PD2 / PD3 / PD4`：旋钮 1 的 A / B / 按压
- `PD5 / PD6 / PA1`：旋钮 2 的 A / B / 按压（不使用外部晶振，用内部 48 MHz HSI，省下 PA1/PA2）

---

## 3. 编写与烧录 CH32V003 模块固件

### 3.1 搭建开发环境

推荐轻量的开源框架 **[ch32fun](https://github.com/cnlohr/ch32fun)**（纯 C + GCC，自带现成的 I2C Slave 示例 `examples/i2c_slave`），也可使用官方 **MounRiver Studio（MRS）**（Windows 下开箱即用，对新手更友好）。

用 MounRiver Studio 或 `ch32fun` 烧录：
- WCH-LinkE 接 3 根线到 CH32V003 开发板：`3V3`、`GND`、`SWIO (PD1)`。
- 注意先在 WCH-LinkUtility 里确认 WCH-LinkE 处于 **RISC-V 模式**（蓝灯灭）。

### 3.2 模块端核心逻辑（伪代码结构，约 200 行 C）

```c
// firmware/module_ch32/m1_knob/main.c 核心骨架
static volatile uint8_t regs[16] = {
    [REG_MAGIC]     = KM_MOD_MAGIC,
    [REG_TYPE]      = KM_MOD_TYPE_M1_KNOB,
    [REG_PROTO_VER] = KM_MOD_PROTO_VER,
};

static inline void int_assert(void)   { /* PD0 开漏输出 LOW */ }
static inline void int_release(void)  { /* PD0 释放为高阻 HIGH */ }

// I2C Slave 回调（当主机读取结束触发）
void on_i2c_read_complete(uint8_t start_reg) {
    if (start_reg == REG_INPUT_START) {
        regs[REG_STATUS]     = 0;
        regs[REG_ENC0_DELTA] = 0;
        regs[REG_ENC1_DELTA] = 0;
        int_release();
    }
}

int main(void) {
    system_init();
    gpio_init_inputs_pullup();     // 4 键 + 2 旋钮 A/B/SW
    i2c_slave_init(0x20, regs);    // 硬件 I2C 从机，地址 0x20

    // 上电立刻通知主机：我上线了
    regs[REG_STATUS] = 0x04;       // BOOTED
    int_assert();

    uint8_t last_keys = 0;
    while (1) {
        // 每 1 ms 扫描一次
        uint8_t cur_keys = read_6_buttons_debounced(); // 4 宏键 + 2 旋钮按压
        int8_t d0 = read_encoder_delta(0);
        int8_t d1 = read_encoder_delta(1);

        if (cur_keys != last_keys) {
            last_keys = cur_keys;
            regs[REG_KEY_MAP_0] = cur_keys;
            regs[REG_STATUS] |= 0x01;
            int_assert();
        }
        if (d0 != 0 || d1 != 0) {
            // 饱和加减，防 int8 溢出
            regs[REG_ENC0_DELTA] = clamp_i8((int8_t)regs[REG_ENC0_DELTA] + d0);
            regs[REG_ENC1_DELTA] = clamp_i8((int8_t)regs[REG_ENC1_DELTA] + d1);
            regs[REG_STATUS] |= 0x02;
            int_assert();
        }
        delay_ms(1);
    }
}
```

> [!TIP]
> **先单独验证 CH32V003**！把逻辑分析仪接上 SDA/SCL/INT，或者先用一块 Pico 跑 MicroPython 的 `i2c.scan()` 和 `i2c.readfrom_mem(0x20, 0x00, 9)` 读寄存器，看到返回 `0x4B, 0x01, 0x01, ...` 再去写 QMK 端代码。

---

## 4. QMK 主机端集成（自定义矩阵 + 热插拔）

### 4.1 启用 QMK I2C 与自定义矩阵

在主键盘的 `rules.mk` 中加入：

```make
I2C_DRIVER_REQUIRED = yes
CUSTOM_MATRIX = lite
OLED_ENABLE = yes
OLED_DRIVER = ssd1306
SRC += modular_bus.c matrix_custom.c
```

在 `config.h` 和 `halconf.h` / `mcuconf.h` 中启用 RP2040 的 `I2C1`（GP2/GP3）：

`mcuconf.h`：
```c
#pragma once
#include_next <mcuconf.h>
#undef RP_I2C_USE_I2C1
#define RP_I2C_USE_I2C1 TRUE
```

`halconf.h`：
```c
#pragma once
#define HAL_USE_I2C TRUE
#include_next <halconf.h>
```

`config.h`：
```c
#define I2C_DRIVER I2CD1
#define I2C1_SDA_PIN GP2
#define I2C1_SCL_PIN GP3
#define I2C1_CLOCK_SPEED 400000
#define MOD_INT_PIN GP4
```

### 4.2 把模块按键注入 QMK 虚拟矩阵（`matrix_custom.c`）

使用 `CUSTOM_MATRIX = lite` 时，只需要实现 `matrix_init_custom()` 和 `matrix_scan_custom(matrix_row_t current_matrix[])`：

- **Row 0..4**（原型为 0..2）：正常扫描 RP2040 物理 GPIO 矩阵。
- **Row 5**：来自 M1 模块（`0x20`）：
  - `bit 0..5`：直接填入 `REG_KEY_MAP_0`（4 个按键 + 2 个旋钮按压）。
  - `bit 6 / 7`：旋钮 0 逆/顺时针脉冲 —— 当读到 `enc0_delta > 0` 时，置位 `bit 7` 持续 15 ms 后自动清零，并把 `enc0_delta` 减 1；`< 0` 则触发 `bit 6`。
  - `bit 8 / 9`：旋钮 1 同理。
- **Row 6..7**：来自 M3 数字小键盘（`0x21`）的 17 个键位图。

核心扫描思路：

```c
// modular_bus.c 关键逻辑
typedef struct {
    uint8_t addr;
    bool    online;
    uint8_t fail_cnt;
    uint32_t key_bitmap;
    int8_t  enc_pending[2];
    uint16_t enc_pulse_timer[2];
} mod_slot_t;

static mod_slot_t slots[] = {
    { .addr = 0x20 }, // M1 -> Row 5
    { .addr = 0x21 }, // M3 -> Row 6..7
};

void modular_bus_task(void) {
    bool int_low = (readPin(MOD_INT_PIN) == 0);
    bool do_poll = int_low || (timer_elapsed(last_probe_ms) >= 500);
    if (!do_poll) return;
    if (!int_low) last_probe_ms = timer_read();

    for (int i = 0; i < ARRAY_SIZE(slots); i++) {
        uint8_t buf[REG_INPUT_LEN];
        uint8_t addr8 = (uint8_t)(slots[i].addr << 1); // 注意：QMK i2c_master 使用左移 1 位的 8-bit 地址！
        if (!slots[i].online) {
            uint8_t magic = 0;
            if (i2c_read_register(addr8, REG_MAGIC, &magic, 1, 5) == I2C_STATUS_SUCCESS
                && magic == KM_MOD_MAGIC) {
                slots[i].online = true;
                slots[i].fail_cnt = 0;
            }
            continue;
        }
        if (i2c_read_register(addr8, REG_INPUT_START, buf, sizeof(buf), 5) == I2C_STATUS_SUCCESS) {
            slots[i].fail_cnt = 0;
            slots[i].key_bitmap = buf[1] | ((uint32_t)buf[2] << 8) | ((uint32_t)buf[3] << 16);
            slots[i].enc_pending[0] += (int8_t)buf[4];
            slots[i].enc_pending[1] += (int8_t)buf[5];
        } else if (++slots[i].fail_cnt >= 3) {
            // 模块被拔掉：立即清零，防止卡键！
            slots[i].online = false;
            slots[i].key_bitmap = 0;
            slots[i].enc_pending[0] = 0;
            slots[i].enc_pending[1] = 0;
        }
    }
}
```

> [!IMPORTANT]
> 把 `i2c_read_register` 的超时时间设短（如 `5 ms`），避免拔出模块时卡住主键盘的矩阵扫描。

### 4.3 OLED 热插拔处理

QMK 默认只在开机时初始化一次 OLED，热插拔后会黑屏。做法：
1. 在 500 ms 巡检中顺便探测 `0x3C` 是否响应（读 1 字节或发空地址探测）。
2. 如果 `oled_online` 从 `false` 变为 `true`，立刻调用 `oled_init(OLED_ROTATION_0)` 重新初始化屏幕并刷新状态（当前模式、层号、在线模块图标、电量）。

### 4.4 更新 `vial.json`

把虚拟矩阵 Row 5（M1 的 4 键 + 2 旋钮按压 + 4 个旋转虚拟键）加入 `vial.json` 的 `layouts.keymap`，重新编译刷机。在 Vial 里就能直接看到旁边多出来的模块区，随意绑定快捷键或宏。

---

## 5. 验收标准（全部通过再进阶段 3）

- [ ] 用磁吸 6-Pin 接口把 M1 吸上，500 ms 内生效，按键与 2 个旋钮都能触发且在 Vial 里可单独改键。
- [ ] **按住 M1 上的某个键不放，直接把模块扯掉**：电脑上该键在 1 秒内自动抬起，不发生死键/连击；主键盘打字不受影响。
- [ ] **反复带电插拔 M1 和 OLED 共 20 次**：不重启 RP2040，插回 OLED 后屏幕自动重新点亮显示。
- [ ] 用逻辑分析仪抓一次按键波形：空闲时 I2C 总线仅每 500 ms 有一次极短探针，按键瞬间 `MOD_INT` 拉低并在 2 ms 内完成 I2C 读取。

---

## 6. 常见坑排查

| 现象 | 原因 | 解决方法 |
| :--- | :--- | :--- |
| 插上磁吸模块瞬间 RP2040 重启 | 模块电容过大，插入瞬间把 3V3 拉塌 | 减小模块侧退耦电容至 ≤ 4.7 µF；最终 PCB 上 `SY6280` 限流开关会彻底解决此问题 |
| 逻辑分析仪看到 I2C 波形上升沿很慢/呈锯齿 | 上拉电阻太大或漏接 | 主机端用 `2.2 kΩ` 上拉到 3.3V，模块端不要再放上拉 |
| CH32V003 偶发卡死总线 | I2C 从机出错状态未清（AF/BERR 标志） | 在 I2C 错误中断里清除标志并复位 I2C 外设；主机侧实现 9 时钟总线恢复 |
| 旋钮快速旋转丢步 | 15 ms 脉冲太长，队列积压 | 按下脉冲 8 ms + 抬起间隔 8 ms，每格仅 16 ms，足够跟上快速旋转 |
