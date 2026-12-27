# SP108 · 左置数字键盘 108 键无线背光机械键盘

> **一体式左置全尺寸（Southpaw Full-Size）· 日式底排 (`3u` 空格 + `無変換/変換/かな`) · 最左上角旋钮 & 0.91" OLED · 上灯位苹果风正刻透光 · 单芯 `nRF52840` (`MDBT50Q-1MV2`) + ZMK 无线开源键盘**

![SP108 13层爆炸拆解图](hardware/case/sp108_exploded_diagram.png)

---

## 核心规格一览

| 维度 | 定稿规格 |
| :--- | :--- |
| **物理配列** | **108 键一体式左置全尺寸**（`22.5u × 6.25u`，左数字区 18 键 + 美式主区符号/47 键日语假名标点/日式底排 + 右 TKL 导航方向区 13 键） |
| **左上角交互** | 最左上角 `EC11` 金属旋钮（20 mm 长轴，旋转音量/亮度，按压静音）+ 右侧 `0.91"` SSD1306 OLED 状态屏（纯平烟灰亚克力窗） |
| **背光系统** | 108 颗 **上灯位（North-facing）** 反贴 `SK6812 MINI-E` + 导光柱轴体 + 正刻透光键帽；不加侧边灯；固件锁定安全亮度上限 `25%` + 闲置硬断电 |
| **主控与无线** | **单芯 `Raytac MDBT50Q-1MV2` (`nRF52840`, LCSC `C5118826`, 48 GPIO)** + `32.768 kHz` 低频晶振 (`C32346`) |
| **固件与防反作弊** | **ZMK**（USB-C 1000Hz 有线 + 蓝牙 5.0 五设备秒切 + **ZMK Studio** 实时改键 + 真 **NKRO** + 强制关闭鼠标 HID 防内核反作弊）；硬件同兼容 **Rust RMK（无线 Vial）** |
| **电源与续航** | `BQ24075` 充电与动态电源路径 + `RT9080-33` (2 µA) + `TPS22918` RGB 域硬断电 + 4000–5000 mAh 锂电（深休眠 `< 30 µA`） |
| **外壳结构** | `444.63 × 142.06 mm` 6° 倾角 Gasket 软弹结构，MJF PA12 尼龙 3D 打印；后壁带沉槽 USB-C、左侧大号滑块开关、右后隐藏接收器磁吸暗仓 |

---

## 新成员先读什么？（快速导航）

| 入口文件 | 说明 | 推荐读者 |
| :--- | :--- | :--- |
| **[`docs/PRD-SP108.md`](docs/PRD-SP108.md)** | **【唯一权威入口】完整产品与工程需求文档 v1.0**（不可妥协底线、引脚表、结构公差、BOM、4 组分工与验收门禁） | **所有协作成员必读** |
| [`docs/17-sp108-nrf52840-zmk.md`](docs/17-sp108-nrf52840-zmk.md) | 单芯 `MDBT50Q-1MV2` 48-GPIO 射频安全引脚表 + ZMK `.conf/.dts` 骨架 + 键帽拿货攻略 | 硬件 & 固件组 |
| [`docs/16-bom-cost-audit.md`](docs/16-bom-cost-audit.md) | 完整国际采购 BOM（实核 LCSC 基础/扩展库编号）、真实造价与设计排雷审计 | 采购 & 硬件组 |
| [`docs/15-sp108-assembly-guide.md`](docs/15-sp108-assembly-guide.md) | 13 层爆炸拆解图与九步组装手册（防顶撕轴座、电池极性安全红线） | 结构 & 装机组 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | 多人协作 Git 分支规范、PR 审查清单与脚本重新生成命令 | **所有协作成员** |

---

## 仓库目录结构

```text
.
├── README.md                              # 项目总览（本页）
├── CONTRIBUTING.md                        # 多人协作与 PR 审查规范
├── docs/
│   ├── PRD-SP108.md                       # ★ 权威完整需求文档 (v1.0)
│   ├── 17-sp108-nrf52840-zmk.md           # ★ 单芯 nRF52840 + ZMK 架构与淘宝/Etsy 键帽指南
│   ├── 16-bom-cost-audit.md               # ★ 完整 BOM、LCSC 编号、成本与工程审计
│   ├── 15-sp108-assembly-guide.md         # 13 层拆解图与组装教程
│   ├── 14-cad-modeling-guide.md           # CAD 尺寸规格与 Fusion 360 建模说明
│   ├── 13-southpaw-allinone.md            # SP108 配列与 12×11 对折双工矩阵定义
│   └── 01..12-*.md                        # 早期迭代参考与归档文档
├── layout/
│   ├── sp108-kle.json                     # KiCad kbplacer 矩阵坐标 KLE JSON (108 键)
│   ├── sp108-kle-legends.json             # 含 47 键日语假名/标点的视觉 KLE JSON
│   ├── sp108_layout_map.html              # 交互式配列/层功能浏览器预览
│   ├── sp108_taobao_keycap_card.html      # 键帽定制询价卡片（含淘宝 R1-R4 行高对照）
│   ├── sp108_keycap_laser_template.svg    # 全套 108 键 1:1 激光镭雕矢量图
│   ├── sp108_addon_keys_laser_template.svg# 仅 8 颗非标增补键 1:1 矢量图
│   └── generate_keycap_laser_svg.py       # 键帽矢量图生成脚本
├── hardware/
│   └── case/
│       ├── sp108_top_case.stl             # 上壳 3D 打印件（水密 2-流形已验）
│       ├── sp108_bottom_case.stl          # 6° 底壳（含 USB-C 沉槽/左侧滑轨/隐藏仓/走线槽）
│       ├── sp108_switch_slider.stl        # 左侧大号开关 3D 打印滑块拨帽
│       ├── sp108_plate.stl / .dxf         # 1.5 mm FR4 Gasket 定位板
│       ├── sp108_pcb_outline.dxf          # PCB 板框（428.63 × 124.06 mm）
│       ├── sp108_full_assembly.glb        # 整机彩色 3D 装配模型
│       ├── sp108_exploded_assembly.glb    # 13 层 3D 爆炸拆解模型
│       ├── sp108_3d_preview.html          # 零依赖离线浏览器 3D 预览器
│       ├── fusion_sp108_generator/        # Fusion 360 一键参数化建模脚本
│       └── generate_3d_models.py          # 纯 Python 参数化 STL 生成与水密校验脚本
└── keyboard/                              # KiCad 主板工程目录（开发中）
```

---

## 当前协作状态与阻塞项（Milestones）

- [x] **M0**：整机配列（108 键）、单芯 `MDBT50Q-1MV2` 48-GPIO 引脚、13 层 3D 闭合水密模型、键帽 1:1 矢量雕刻图定稿
- [ ] **M1（进行中 · 最高优先）**：锁定键帽供应商（Etsy `MaxKeycap` / 淘宝），确认 **高度（OEM）**、**灯位（North/South）** 与实测 **`3u` 空格卫星轴孔距**
- [ ] **M2（可并行启动）**：用 `Pro Micro nRF52840` 面包板跑通 ZMK Studio + OLED + EC11 + SK6812 25% 限流 + 深休眠 `< 30 µA`
- [ ] **M3**：冻结 `3u` 孔位后完成 KiCad 4 层单面底贴原理图与 PCB（DRC 0 Error），提交 JLCPCB 打样与 SMT
- [ ] **M4**：JLC3DP MJF PA12 尼龙打印外壳与 FR4 定位板，裸板测通后组装整机验收
