# 05 · 阶段 3：三模无线（nRF52840 BLE + 2.4G + 接收器）

> **本阶段目标**：打通整个项目最核心、最难的部分——让 RP2040（QMK）与 nRF52840 无线协处理器通过 UART 协作，实现 **USB 有线 / 蓝牙 5.0（3 设备切换）/ 2.4GHz 接收器** 三模无缝切换，并可选实现 2.4G 下透传 Vial 改键。
>
> **策略**：千万不要一口气写完所有功能！按 **3A → 3B → 3C → 3D → 3E** 五个小里程碑逐个验收。

---

## 1. 搭建 nRF52840 开发环境（Zephyr / nRF Connect SDK）

1. 安装 **VS Code**，在扩展商店安装 **nRF Connect for VS Code Extension Pack**。
2. 安装 **nRF Command Line Tools**（含 `nrfjprog`）和 **SEGGER J-Link** 驱动。
3. 在 VS Code 的 nRF Connect 面板中：
   - 点击 **Install Toolchain** → 安装最新稳定版（如 v2.7.x / v2.9.x）。
   - 点击 **Manage SDKs → Install SDK** → 安装同版本 **nRF Connect SDK (NCS)**。
4. **先跑官方例程验证工具链**：
   - 打开 `nrf/samples/bluetooth/peripheral_hids_keyboard`，Target 选 `nrf52840dk/nrf52840`。
   - 编译并烧录到你的 nRF52840 DK，用手机/电脑蓝牙连上它，按 DK 上的 Button 1 能打出字符，说明环境 100% 正常。

> [!TIP]
> 强烈建议先花 1–2 天免费刷完 Nordic 官方互动教程 **Nordic DevAcademy — nRF Connect SDK Fundamentals**，能省掉后面 80% 的踩坑时间。

---

## 2. RP2040 ↔ nRF52840 共享通信协议（`firmware/protocol/link_protocol.h`）

### 2.1 物理层

- **UART**：`1,000,000 bps`（1 Mbps）、8N1、无流控。
- **接线**（原型：Pico ↔ nRF52840 DK，注意共地！）：
  - Pico `GP0 (TX)` → DK `UART RX`（如 `P0.08` 或自定义 UART1）
  - Pico `GP1 (RX)` ← DK `UART TX`
  - Pico `GP6 (WAKE_NRF)` → DK 任意 GPIO（用于唤醒休眠中的 nRF）
  - Pico `GP5 (NRF_IRQ)` ← DK 任意 GPIO（nRF 有状态/按键/Vial 数据时拉低提醒）
  - `GND` ↔ `GND`
- **成帧方式**：**COBS 编码 + `0x00` 帧尾定界符**（永远不会把有效载荷里的 `0x00` 误判为帧尾，实现仅 30 行 C 代码）。

### 2.2 帧格式

解码后的原始二进制包：

```text
+---------+---------+--------------------+---------+
| type(1) | seq(1)  | payload (0..40 B)  | crc8(1) |
+---------+---------+--------------------+---------+
```

- `crc8`：多项式 `0x07`，初值 `0x00`，校验 `type + seq + payload`。

### 2.3 消息类型定义

```c
// firmware/protocol/link_protocol.h
#pragma once
#include <stdint.h>

enum link_msg_type {
    // ── Host (RP2040) -> Radio (nRF52840) ──
    MSG_PING             = 0x01,  // 心跳/连通测试
    MSG_HID_KEYBOARD     = 0x10,  // 8 字节标准 6KRO 报告 [mods, 0, k0..k5]
    MSG_HID_NKRO         = 0x11,  // (可选) [mods] + QMK NKRO 位图（须覆盖到 0x91 以支持 JIS 键，2.4G 用，BLE 仍用 6KRO）
    MSG_HID_CONSUMER     = 0x12,  // 2 字节媒体键（音量/播放等）
    MSG_HID_MOUSE        = 0x13,  // 5 字节鼠标报告
    MSG_RADIO_CMD        = 0x14,  // 控制指令：[cmd, arg]
    MSG_VIAL_RAW_TX      = 0x15,  // 32 字节 Vial 响应包（经 2.4G 发回电脑）

    // ── Radio (nRF52840) -> Host (RP2040) ──
    MSG_PONG             = 0x81,
    MSG_STATUS           = 0x90,  // [mode, conn_state, bt_slot, bat_pct, flags]
    MSG_HOST_LEDS        = 0x91,  // [leds_bitmask] Caps/Num/Scroll 指示灯
    MSG_KNOB_BTN         = 0x92,  // [pressed: 0/1] 旋钮按压转发
    MSG_VIAL_RAW_RX      = 0x95,  // 32 字节 Vial 请求包（来自 2.4G 接收器）
};

enum radio_mode { MODE_USB = 0, MODE_BLE = 1, MODE_24G = 2 };

enum radio_cmd {
    RCMD_BT_SELECT    = 0x01, // arg = 0..2（切蓝牙通道 1~3）
    RCMD_BT_PAIR      = 0x02, // arg = 0..2（清绑定并进入配对）
    RCMD_24G_PAIR     = 0x03, // 2.4G 对码模式
    RCMD_SET_RGB_PWR  = 0x04, // arg = 0 关 / 1 开（通知 nRF 控制 EN_RGB）
    RCMD_PREPARE_SLEEP = 0x05,// RP2040 告知已保存状态，可以断主域电
};
```

> [!NOTE]
> **JIS 键位注意**：Nordic 例程的 HID 描述符键码范围只到 0x65，JIS 的 `ろ ¥ 変換 無変換 かな`（0x87–0x8B）会在无线下失效。键盘侧 BLE 描述符和接收器 USB 描述符都必须改成 0x00–0xFF，详见 [10-jis-layout.md](10-jis-layout.md) §7。
>
> 为什么蓝牙推荐 6KRO（8 字节标准引导报告）？因为绝大多数手机、平板、BIOS 和 macOS 对标准 8 字节 BLE HID 兼容性最好，不会出现漏键。2.4G 模式可以自由用 6KRO 或 NKRO。

---

## 3. 五个小里程碑（一步步验收）

### 里程碑 3A：UART 双向 Ping-Pong（1 个周末）

1. 在 `firmware/protocol/` 写好 `cobs.c/.h`、`crc8.c/.h`、`link_protocol.h`（双方共用同一份文件）。
2. RP2040 每秒发一次 `MSG_PING`，nRF 收到校验通过后回 `MSG_PONG` + 当前开关/按钮状态。
3. **验收**：在 nRF DK 的 RTT / 串口日志里看到连续 1000 帧无丢包、CRC 错误为 0；按 DK 上按键时 Pico 能收到 `MSG_KNOB_BTN`。

---

### 里程碑 3B：QMK 无线传输层切换（1 个周末）

这是让 QMK **支持有线/无线切换且不破坏 Vial** 的关键技巧：利用 QMK 内置的 `host_driver_t` 机制！

在 QMK 的 `wireless_transport.c` 中实现一个自定义驱动：

```c
// wireless_transport.c 核心原理
static uint8_t wl_leds = 0;

static uint8_t wl_keyboard_leds(void) { return wl_leds; }

static void wl_send_keyboard(report_keyboard_t *report) {
    // 把 8 字节标准键盘报告通过 UART 发给 nRF52840
    link_send(MSG_HID_KEYBOARD, report->raw, 8);
}

static void wl_send_mouse(report_mouse_t *report) {
    link_send(MSG_HID_MOUSE, (uint8_t *)report, sizeof(report_mouse_t));
}

static void wl_send_extra(report_extra_t *report) {
    if (report->report_id == REPORT_ID_CONSUMER) {
        link_send(MSG_HID_CONSUMER, (uint8_t *)&report->usage, 2);
    }
}

static host_driver_t wireless_driver = {
    .keyboard_leds = wl_keyboard_leds,
    .send_keyboard = wl_send_keyboard,
    .send_mouse    = wl_send_mouse,
    .send_extra    = wl_send_extra,
};

static host_driver_t *usb_driver = NULL;

void transport_set_mode(uint8_t mode) {
    if (!usb_driver) usb_driver = host_get_driver();  // 开机时保存原 USB 驱动
    if (mode == MODE_USB) {
        host_set_driver(usb_driver);
    } else {
        clear_keyboard();                              // 切换前先清空按键，防卡键
        host_set_driver(&wireless_driver);
    }
}
```

- 同时在 `process_record_user()` 里处理自定义键码（`KC_BT1`、`KC_BT2`、`KC_BT3` 及其 3 秒长按配对），发送 `MSG_RADIO_CMD`。
- 参考实现：可以打开 GitHub 上 `Keychron/qmk_firmware` 的 `keyboards/keychron/common/wireless/` 对照学习（处理了更多边界情况，如 USB 挂起、重连重发）。
- **验收**：切到无线模式后，按面包板按键，nRF 串口打印出对应的 HID Usage ID（如按 `A` 打印 `0x04`）；切回有线模式，USB 立刻恢复打字。

---

### 里程碑 3C：蓝牙 BLE 5.0 多设备 HID（1–2 个周末）

基于 NCS 的 `peripheral_hids_keyboard` 改造 `firmware/radio_nrf52/`：

1. **多设备（3 通道）实现方式**：
   - 在 `prj.conf` 中设置 `CONFIG_BT_ID_MAX=4`（id 0 保留，id 1/2/3 对应通道 1/2/3）和 `CONFIG_BT_MAX_PAIRED=3`、`CONFIG_BT_SETTINGS=y`。
   - 开机用 `bt_id_create()` 确保 3 个独立 MAC 地址存在。
   - 切换通道时：断开当前连接 → 停止广播 → 使用目标 `id` 开启定向/非定向广播。
   - 长按 3 秒配对：`bt_unpair(target_id, BT_ADDR_LE_ANY)` → 开启可发现广播。
2. **数据通路**：
   - UART 收到 `MSG_HID_KEYBOARD` → 调用 `bt_hids_inp_rep_send()` 发送键盘输入报告。
   - 电脑下发 CapsLock/NumLock LED 变化回调 → 通过 UART 发 `MSG_HOST_LEDS` 给 RP2040。
   - 加入 **Battery Service (`CONFIG_BT_BAS=y`)**，向电脑/手机上报电量百分比。
3. **连接间隔调优**：
   - 活跃打字时请求较短连接间隔（`7.5 ms ~ 15 ms`），手感跟手。
   - 30 秒无按键后请求较长间隔或增大 Slave Latency，省电。
4. **验收**：
   - 同时绑定电脑 + 手机，按 `Fn+1` / `Fn+2` 能在 1–2 秒内切换设备打字。
   - 手机蓝牙界面能看到键盘电量；电脑按 CapsLock 时键盘能收到 LED 状态。

---

### 里程碑 3D：2.4GHz 私有协议 + USB 接收器（1–2 个周末）

使用 Nordic 免费的 **ESB（Enhanced ShockBurst）** 协议（NCS 内置 `nrf/samples/esb/`），原生硬件 CRC + 自动 ACK 重传，**1 ms 级延迟（1000 Hz）**。

#### 两个固件：
1. **接收器端（`firmware/dongle_nrf52/`，刷入 nRF52840 USB Dongle）**：
   - **USB 端**：开启 Zephyr USB HID，注册复合设备：
     - Interface 0：标准 Keyboard + Consumer + Mouse HID
     - Interface 1（里程碑 3E）：Raw HID（Usage Page `0xFF60`，Usage `0x61`，32 字节 In/Out，给 Vial 用）
   - **射频端**：ESB PRX（接收模式），收到键盘发来的 `esb_payload` 后解析并喂给 USB HID。
   - 利用 ESB 的 **ACK Payload** 功能，把主机 CapsLock LED 状态（及 3E 的 Vial 下行包）顺路带回键盘！
2. **键盘端（`firmware/radio_nrf52/` 的 2.4G 模式）**：
   - 切换到 2.4G 时关闭 BLE（`bt_disable()` 或停止广播与连接），初始化 ESB PTX（发射模式）。
   - 收到 RP2040 的 `MSG_HID_KEYBOARD` 立刻 `esb_write_payload()` 发送；空闲时每 50–100 ms 发一次极短心跳包以拉取 ACK Payload。
   - **安全与防串扰**：首次对码时（按键进入对码模式），双方在固定对码信道交换随机 5 字节 `base_addr` + AES-128 密钥并存入 Flash（NVS）。第一版原型可先用固定地址跑通，第二版再加随机对码和加密。

> [!WARNING]
> **切记**：BLE 和 ESB 不能同时直接操作射频硬件！切模式前必须先完整关闭另一个（或在切换模式时写入保留寄存器并触发一次极快的软复位 `< 20 ms`，这是最稳妥、最不容易出射频状态机死锁的工程做法）。

- **验收**：插上 nRF52840 Dongle，电脑免驱识别为键盘，打字无感延迟；用在线 Keyboard Polling Rate Tester 测试，快速连按能跑出 500–1000 Hz。

---

### 里程碑 3E（进阶）：2.4G 无线下直接用 Vial 改键

这一步**非必需**（有线插上就能用 Vial 改键），但完成后体验极佳：

```text
电脑 Vial 网页 ──(USB Raw HID 32B)──► Dongle ──(ESB ACK Payload)──► 键盘 nRF
                                                                         │ (UART MSG_VIAL_RAW_RX)
电脑 Vial 网页 ◄──(USB Raw HID 32B)── Dongle ◄──(ESB TX Payload)── 键盘 nRF ◄──(MSG_VIAL_RAW_TX)── RP2040 QMK
```

实现要点：
1. Dongle 的 USB VID/PID 和 Vial 序列号前缀（`vial:f64c2b3c`）必须与主键盘完全一致，Vial 网页才会认它。
2. 在 QMK 端，收到 `MSG_VIAL_RAW_RX` 时直接调用 `raw_hid_receive(data, 32)`；拦截 `raw_hid_send()`，当处于 2.4G 模式时改为通过 UART 发 `MSG_VIAL_RAW_TX` 而不是走 USB。
3. **验收**：拔掉主键盘 USB 线，仅插 2.4G 接收器，打开 https://vial.rocks 能识别 `KM65` 并成功改键。

---

## 4. 常见坑排查

| 现象 | 原因 | 解决方法 |
| :--- | :--- | :--- |
| Windows 蓝牙连上但打不出字，或重刷固件后连不上 | Windows 缓存了旧的 GATT 表和绑定密钥 | 在 Windows 蓝牙设置里彻底"删除设备"，nRF 端擦除 Flash（`nrfjprog --eraseall`）再重新配对 |
| 2.4G Dongle 刷完进不去 Bootloader | PCA10059 自带 USB DFU Bootloader，不能用 SWD 覆盖前部 MBR（除非你用 J-Link 刷） | 编译 Dongle 时 Target 选 `nrf52840dongle/nrf52840`，用 nRF Connect Programmer 刷 `.hex` |
| 快速打字 UART 丢字节 | 1 Mbps 下阻塞式读取来不及 | nRF 端用 Zephyr Async UART（EasyDMA + 双缓冲），RP2040 端用带环形缓冲的串口中断 |
| 蓝牙与 Wi-Fi 互相干扰卡顿 | 2.4G 信道刚好撞上路由器 | ESB 选择避开常见 Wi-Fi 中心频点的信道（如 2402 / 2480 MHz），或实现简单跳频 |
