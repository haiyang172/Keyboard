# SP108 多人协作指南（CONTRIBUTING）

欢迎参与 **SP108** 开源客制化键盘协作！在提交改动前，请先通读 **[`docs/PRD-SP108.md`](docs/PRD-SP108.md)** 中的不可妥协底线与阶段门禁。

---

## 1. 分工与目录边界

| 协作组 | 主要负责目录 | 核心禁止越界事项 |
| :--- | :--- | :--- |
| **A. 键帽与采购组** | `layout/`, `docs/16-bom-cost-audit.md` | 改动任何键帽尺寸或灯位方向时，必须开 Issue 通知 **B/C 组** 同步更新 |
| **B. 硬件 / KiCad 组** | `hardware/pcb/` | 严禁在未确认最终灯位方向（上灯位/下灯位）前发出 Gerber；严禁随意改动 `PRD-SP108.md` §3.2 已验证的射频安全引脚表 |
| **C. 结构 / 3D 打印组** | `hardware/case/` | 改完结构必须重跑 `hardware/case/scripts/generate_3d_models.py` 确认全部 STL `unmatched_directed_edges=0` 且同步 `fusion_sp108_generator.py` |
| **D. 固件 / ZMK 组** | `firmware/`（或独立 `zmk-config-sp108` 仓库） | 严禁移除 `CONFIG_ZMK_MOUSE=n`（反作弊要求）或调高 `CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX` 超过安全电流上限 |

---

## 2. Git 分支与提交规范

- `main` 分支保持随时可复现、文档与模型同步。
- 新改动请拉独立分支并提 PR：
  - `feat/pcb-<topic>`（原理图 / PCB 布线）
  - `feat/case-<topic>`（外壳 / 定位板尺寸修改）
  - `feat/fw-<topic>`（ZMK 固件 / 键位层）
  - `docs/<topic>`（需求文档 / BOM / 组装记录）
- **严禁提交任何个人隐私或密钥**（API Key、Token、订单截图里的收货地址/手机号、KiCad 本地临时锁文件 `*.lck` / `*.kicad_prl`）。

---

## 3. 代码与模型变更必跑校验命令

### 3.1 修改 3D 外壳/定位板脚本后
```bash
python3 hardware/case/scripts/generate_reference_dxf.py
python3 hardware/case/scripts/generate_3d_models.py
python3 hardware/case/scripts/export_sp108_glb.py
python3 hardware/case/scripts/export_exploded_view.py
python3 -m py_compile hardware/case/fusion_sp108_generator/fusion_sp108_generator.py
```
**验收红线**：所有 5 个网格必须输出 `unmatched_directed_edges=0, duplicate_directed=0`。

### 3.2 修改键帽字符布局后
```bash
python3 layout/generate_keycap_laser_svg.py
```
重新打开 `layout/sp108_taobao_keycap_card.html` 目视核对 108 键与 8 颗增补键无错字、无越界。

### 3.3 提交 KiCad PCB PR 前自检
- [ ] KiCad **ERC** 与 **DRC** 全部 `0 Error`。
- [ ] `USB-C` 的 `CC1`、`CC2` 各自独立接 `5.1 kΩ` 下拉电阻。
- [ ] `MDBT50Q-1MV2` 陶瓷天线区域全 4 层保持净空（无铜皮、无走线）。
- [ ] 8 组标准 `2u` 卫星轴安装孔与钢丝下方无贴片元件碰撞。
- [ ] 导出 JLCPCB Gerber / BOM / CPL 后已在 JLCPCB 3D 预览中逐颗核对芯片、二极管与 `SK6812 MINI-E` 缺口方向。
