# SP108 文档总索引

> **★ 协作成员唯一权威入口**：请直接阅读 **[`PRD-SP108.md`](PRD-SP108.md)**（产品与工程完整需求文档 v1.0）。
>
> 当前定稿架构：**一体式左置数字键盘 SP108（108 键 + 最左上角 EC11 旋钮 + 右侧 0.91" OLED + 美式符号/日语假名标点/日式底排双分裂空格 `2.25u+2.25u` + 上灯位透光/黑透磨砂 PC + 单芯 `nRF52840` `MDBT50Q-1MV2` + ZMK / RMK）**。
> 若早期迭代文档（双芯 RP2040、65% JIS、模块化磁吸）与总纲冲突，**一律以 [`PRD-SP108.md`](PRD-SP108.md) 和 [`17-sp108-nrf52840-zmk.md`](17-sp108-nrf52840-zmk.md) 为准**。

---

## 一、当前生效主文档（协作成员必读）

| 文件 | 内容 | 角色推荐 |
| :--- | :--- | :---: |
| **[`PRD-SP108.md`](PRD-SP108.md)** | **【权威总纲 v1.0】不可妥协底线、数组与层设计、单芯 `nRF52840` 48-GPIO 引脚、结构公差、ZMK 需求、BOM 预算、4 组分工与验收门禁** | **全体成员** |
| **[`17-sp108-nrf52840-zmk.md`](17-sp108-nrf52840-zmk.md)** | **【单芯方案 B 详规】`MDBT50Q-1MV2` (`C5118826`) 射频安全引脚表 + ZMK `.conf/.dts` 骨架 + 淘宝/Etsy 透光键帽实战指南** | 硬件 / 固件 / 采购 |
| **[`16-bom-cost-audit.md`](16-bom-cost-audit.md)** | **【国际 BOM 与排雷审计】免中国手机号采购清单（实核 JLCPCB 基础/扩展库 LCSC 编号）、真实造价与 5 处工程排雷** | 采购 / 硬件 |
| **[`15-sp108-assembly-guide.md`](15-sp108-assembly-guide.md)** | **【拆解图与组装教程】13 层 3D 爆炸拆解图 + 九步组装流程（MJF 尼龙热熔铜螺母、防顶撕轴座手法、电池绝缘与极性红线）** | 结构 / 装机 |
| **[`14-cad-modeling-guide.md`](14-cad-modeling-guide.md)** | **【3D 建模说明】现成水密可打印 `.stl`、离线 3D 浏览器预览器与 Fusion 360 一键参数化建模脚本** | 结构 |
| **[`13-southpaw-allinone.md`](13-southpaw-allinone.md)** | **【配列与矩阵基准】SP108 108 键 KLE、12×11 对折双工矩阵全表与层定义** *(主控已升级至单芯 `nRF52840`，见文档 17)* | 全体参考 |

---

## 二、通用工程参考文档 (`docs/references/`)

| 文件 | 内容 |
| :--- | :--- |
| [`references/06-phase4-power.md`](references/06-phase4-power.md) | 锂电安全红线、`BQ24075` 充电/限流计算、`1 MΩ` 电量分压与 µA 级深休眠电流测量手法 |
| [`references/07-phase5-pcb.md`](references/07-phase5-pcb.md) | KiCad 8/9 插件（`kbplacer` / `Fabrication Toolkit`）、4 层板 90 Ω USB 差分与天线净空铁律 |
| [`references/09-phase7-assembly-test.md`](references/09-phase7-assembly-test.md) | 裸板首次上电短路排查、全功能验收清单与排障手册 |
| [`references/10-jis-layout.md`](references/10-jis-layout.md) / [`references/11-remap-profiles.md`](references/11-remap-profiles.md) | 日文键码（`INT2/4/5`、`LANG1/2`）、Windows/macOS 日文输入法设置与叠加层逻辑 |

---

## 三、早期迭代归档文档 (`docs/archive/`，仅供参考)

- [`archive/01-spec-architecture.md`](archive/01-spec-architecture.md)、[`archive/02-tools-bom.md`](archive/02-tools-bom.md)、[`archive/03-phase1-wired-qmk.md`](archive/03-phase1-wired-qmk.md)、[`archive/05-phase3-wireless.md`](archive/05-phase3-wireless.md)、[`archive/08-phase6-case.md`](archive/08-phase6-case.md)：早期双芯（RP2040 + nRF52840）与 65% 原型阶段文档。
- [`archive/04-phase2-module-bus.md`](archive/04-phase2-module-bus.md)、[`archive/12-modular-v2.md`](archive/12-modular-v2.md)：已取消的磁吸模块化拼接方案存档。
- [`archive/legacy-v0.3.json`](archive/legacy-v0.3.json)：早期 v0.2/v0.3 配列草稿。
