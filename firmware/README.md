# SP108 固件目录（ZMK · 单芯 `nRF52840`）

本目录存放 **SP108-ZMK** 的起始配置骨架，严格对齐 [`docs/PRD-SP108.md`](../docs/PRD-SP108.md) §3.2 射频安全 48-GPIO 引脚表与安全电流/反作弊红线：

- `zmk/sp108.conf`：ZMK Kconfig 配置（开启 ZMK Studio、真 NKRO、禁用鼠标防内核反作弊、SK6812 25% 安全上限 + `ext-power` 断电、OLED、EC11、15 分钟深休眠）。
- `zmk/sp108.dts`：基于 `Raytac MDBT50Q-1MV2` (`nRF52840`) 的设备树骨架（`12×11` 对折双工矩阵、`I2C0` OLED、`EC11`、`VBAT` 分压、`EN_RGB`）。

## 下一步开发说明（固件组）
1. 在阶段 M2 先用便宜的 `Pro Micro nRF52840` 在面包板验证 OLED + EC11 + SK6812 + BLE 休眠电流 `< 30 µA`。
2. 补齐完整 ZMK Shield（`Kconfig.shield`、`Kconfig.defconfig`、`sp108.keymap`、`sp108-layouts.dtsi`、`sp108_pinctrl.dtsi`）并接入 GitHub Actions 云端自动编译 `.uf2`。
