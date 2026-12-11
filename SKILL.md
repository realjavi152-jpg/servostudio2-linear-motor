---
name: servostudio2-linear-motor
description: 在 Servotronix CDHD/CDHD2S 驱动器上配置直线电机（绝对值编码器 BiSS-C）的完整流程与判据。覆盖两条路线：串口 ASCII 命令直连（推荐，可脚本化，读写 VarCom 变量、MOTORSETUP 校验、HOMECMD 置零、MOVEABS 定位、CONFIG/SAVE/CLEARFAULTS）与 ServoStudio 2 界面操作（恢复出厂、电机向导、限值、校验、回零、试运行）。含 Arms/Apeak 的 √2 换算、电机参数逐台核对、MPHASE 重复性判据、MOTORTYPE 必须先设等关键坑。当需要在 ServoStudio2 或串口上新建/复配直线电机、核对电机参数、排查校验失败、反馈通讯错误、回零或定位异常时使用。
agent_created: true
---

# ServoStudio2 直线电机配置

把一台直线电机从"驱动器刚上电/刚恢复出厂"配到"能定位且参数已固化"。适用于 Servotronix CDHD / CDHD2S（含 PROFINET 型号，如 CDHD2S-PN）配合直线电机与绝对值编码器。

## 两条路线，先选一条

| 路线 | 适用 | 代价 |
|---|---|---|
| **B 串口 ASCII 直连**（推荐） | 需要可靠、可复现、可脚本化；或拿不到 GUI 操作权 | 需知道变量名；详见 `references/ascii-serial.md` |
| A ServoStudio 2 界面 | 人已在现场，需要目视、试车 | 逐项手填，二十多处点击，易漏项 |

两条路线改的是同一批参数，可混用：界面配一部分、串口读回来核对。**界面在线时会独占串口**，用串口前必须先「断开」。

## 铁律

1. **电机参数逐台核对**：推力、电流、电感、极距每台不同，禁止沿用上一台。规格表只取「规格参数」列，不取「计算值」列。
2. **先设电机类型，再写任何数值**。`MOTORTYPE 2`（直线）必须最先写并 `CONFIG`；否则后续数值会被按旋转电机的 rev/rpm 解释，`MSPEED 1000` 会变成 333.333 mm/s、`PEMAX 10` 会变成 200 mm，必须整遍重写。
3. **涉及使能与移动的步骤必须由人确认**：行程内无工具与人手、限位正常、能随时断电。配置阶段只写参数不动作；校验与试运行前停一步确认。
4. **不确定的数值不猜**：规则值与实填值不一致时并列记录、由用户裁定，不自行换算或取整。
5. **改完要 CONFIG，收尾要 SAVE**：只写变量不 CONFIG 不生效，不 SAVE 断电丢失。

## 前置信息（开工前必须问清）

| 项 | 用途 |
|---|---|
| 编码器类型、位数、分辨率 | FEEDBACKTYPE/MENCTYPE、MENCRES、到位位置误差 |
| 极距（N-N） | 单位转换、PEMAX |
| 峰值/持续推力、峰值/持续电流 | MKF、MICONT、MIPEAK |
| 相间电阻、相间电感 | MR、ML |
| 动子/滑台质量 | MMASS |
| 最大速度 | MSPEED、VLIM |
| 是否带温度传感器 | THERMODE |

缺项就索要，不要按同类电机推断。

## 路线 B：串口配置主流程

链路：`115200 / 8 / None / 1`，命令以 `\r\n` 结尾，提示符 `-->`；读=发变量名，写=变量名+空格+值。完整命令表、错误码、实测流水见 **`references/ascii-serial.md`**，封装脚本 **`scripts/drive_cli.ps1`**。

```
# 0 备份（先读一遍存 JSON，改坏可回滚）
# 1 电机类型
MOTORTYPE 2            → CONFIG
# 2~4 电机参数
MPITCH 20 ; MPOLES 2 ; ML 5.4 ; MR 2.5 ; MMASS 0.75 ; MKF 11.165
MICONT 3.536 ; MIPEAK 10.607 ; MSPEED 1000
# 5 反馈（必须成对！）
FEEDBACKTYPE 16 ; MENCTYPE 0        BiSS-C：16 + 0
MENCRES 5000                       每极距线数 LPP
# 6 单位与限值
UNITSLINPOS 3                      位置→mm，速度/加速度自动跟随，保持 1
PEMAX 10 ; PEINPOS 0.01            极距/2、分辨率×10
VLIM 1000 ; ILIM 10.607
# 7 回零与温度
HOMETYPE 35 ; THERMODE 3
# 8 收口
CONFIG → CLEARFAULTS → SAVE
```

## 路线 A：界面配置主流程

`配置→通信→串口` 选 COM 口、115200、Parity None、连接（判据：在线 + 绿字「连接成功」+ 三参数置灰）→ `通用→备份&恢复→恢复出厂设置`（第一框选「否」不备份，第二框选「是」切 Comm Mode 0，连接不中断）→ `配置→电机→定义新电机`（类型选直线电机）→ 十项参数（电流填 **Arms**）→ 编码器选 **BiSS-C 接口编码器**（自动带出 Feedback Type 16 / Encoder Type 0）→ 过温选「3-忽略温度反馈输入」→「写入驱动器」→ 清故障 → 运动单位切 mm 制 → 位置/速度/电流限值 → 勾「跳过电机ML/MR估测步骤」→「校验」→ 回零类型 35 → 工作模式串行位置 → 试运行 → 保存至驱动器。

界面上「配置」「写入驱动器」「保存至驱动器」是三个不同入口，别用混：前者使配置生效、中者只写电机参数、后者整体落盘。

## 校验（两条路线同一个过程）

界面点「校验」= 串口 `MOTORSETUP`。它会改写 `MFBDIR / MENCRES / MPOLES / MPHASE / MENCZPOS`，耗时约 **78 s**，直线电机移动约一个极距。

```
MOTORSETUP → 轮询 MOTORSETUPST
  见到 Wait for enable      → EN（不是 SWEN 1，SWEN 只读）
  见到 Wait for configuration → CONFIG
  见到 Succeeded            → K 撤使能 → SAVE
```

- **不要中途发 `MOTORSETUP 0`**：那是中止命令，事后状态变 `Motor Setup Failed`，需重跑完整流程。
- 判据：同一台电机多次校验 `MPHASE` 偏差应 **≤ 30°**；实测两次均为 80°，偏差 0°。
- 校验通过后 `MENCRES` 一般不被改写；若被改写，说明驱动器实测值与设定值差异较大，属于正常修正。

## 置零与定位

```
OPMODE 8      串行位置模式（0=速度，2=电流，4=齿轮/脉冲，8=位置）
ACC/DEC 1000  加减速度 mm/s²
EN            使能
HOMECMD       HOMETYPE 35 → 声明当前位置为零，不移动
MOVEABS 100 50  绝对定位：距离 mm、速度 mm/s
轮询 PFB/PE/INPOS/V 判到位 → K → SAVE
```

- `HOMECMD` 要求先 `OPMODE 8` **且已使能**；中止用 `HOMECMD 0`。
- 到位判据：`PE` 收敛到 ≈0、`INPOS 1`、`V 0`。
- 首次试运行降规：速度与加速度都取小值，先 5 mm 试方向，再走全程。

## 界面字段 ↔ VarCom 变量（速查）

| 界面字段 | 变量 | 单位/取值 | 换算 |
|---|---|---|---|
| 电机类型 | `MOTORTYPE` | 0=旋转 2=直线 | 改后 CONFIG |
| 极距 / 极数 | `MPITCH` / `MPOLES` | mm / — | |
| 线间电感 / 电阻 | `ML` / `MR` | mH / Ω | |
| 动子质量 | `MMASS` | kg | |
| 推力常数 | `MKF` | N/A(Apeak) | 界面 N/Arms **÷√2** |
| 连续/峰值电流 | `MICONT` / `MIPEAK` | A(Apeak) | 界面 Arms **×√2** |
| 最大速度 | `MSPEED` | mm/s | |
| 速度/电流限值 | `VLIM` / `ILIM` | mm/s / A | ≤VMAX / ≤IMAX |
| 反馈类型 / 子类型 | `FEEDBACKTYPE` / `MENCTYPE` | BiSS-C = **16 / 0** | 必须成对 |
| 每极距线数 | `MENCRES` | LPP | |
| 位置单位 | `UNITSLINPOS` | 3=mm | 速度/加速度跟随 |
| 最大位置误差 | `PEMAX` | mm | 极距/2 |
| 到位位置误差 | `PEINPOS` | mm | 分辨率×10 |
| 回零类型 | `HOMETYPE` | 35 | |
| 过温模式 | `THERMODE` | 3=忽略恒温器 | **不是 THERMTYPE** |
| 换相角 | `MPHASE` | 电气角 | 校验产生 |
| 通信/运行模式 | `COMMODE` / `OPMODE` | 0=串行 / 8=串行位置 | |
| 使能 | `EN` / `K` | 命令 | SWEN 只读 |

完整定义与取值范围以官方 VarCom 手册为准（`CDHD2S_VarCom_Rev.x.pdf`，PDF 可按 `references/ascii-serial.md` 的检索方式查章节）。

## Arms / Apeak 的 √2 关系（最容易误判处）

界面输入用 **Arms**，驱动器内部按 **Apeak**；推力常数输入按 **N/Arms**，内部按 **N/A(peak)**。

- 电流回显 = 输入 × 1.414（2.5 → 3.536 A，7.5 → 10.607 A）
- 推力常数回显 = 输入 ÷ 1.414（15.79 → 11.165 N/A）

两者方向相反、互相抵消，**不需要额外换算**。只看其中一项会误以为偏了 1.4 倍。串口路线直接用 Apeak 与 N/A(peak)，不涉及 √2。

## 高频误区（都踩过）

| 误区 | 事实 |
|---|---|
| `SWEN 1` 上使能 | SWEN 只读，报 `ERR 36`；用 `EN` / `K` |
| `ZERO` 用来置零 | `ZERO{0\|1}` 是锁轴标定；置零用 `HOMECMD`+`HOMETYPE 35` |
| `OPMODE 0` 是位置模式 | 0 是速度；**8** 才是串行位置 |
| `THERMTYPE` 设过温忽略 | THERMTYPE 是 PTC/NTC；忽略是 `THERMODE 3` |
| 先写参数后选电机类型 | 数值会按 rev/rpm 换算，必须重写 |
| 只写 FEEDBACKTYPE | 必须同时写 MENCTYPE，否则 `FLT 34 反馈通讯错误`+`FLT 106` |
| `INPOS` 当到位误差 | INPOS 是只读状态位；到位误差是 `PEINPOS` |
| `VMAX` 写速度限值 | VMAX 只读；写 `VLIM` |
| MENCRES 该按 ×4 算 | 实测 5000 LPP 下 100 mm 指令走 100.000 mm，无需 ×4 |

## 已知可忽略项

**Fb14（FBINTYPE 内存不足）**：串行模式忽略，改总线控制后自动消失。

## 配套资源

- `references/ascii-serial.md` —— 串口协议、命令/变量全表、错误码、校验与定位流水、实测数据。
- `references/parameters.md` —— 字段级说明、取值来源、换算公式。
- `references/pitfalls.md` —— 踩坑清单、顺序约束、数值口径差异处理。
- `scripts/drive_cli.ps1` —— 零依赖 PowerShell 封装：`status/read/write/apply/setup/zero/move/save`。
- `assets/config_checklist_template.md` —— 可交付的空白配置清单。
- `assets/spec_example.json` —— 电机规格文件样例。

## 交付物

按顺序排列的步骤清单（含每步判据）、本机参数表、数值口径差异记录、校验/回零/定位的验证结果，以及生效参数的 JSON 存档。模板见 `assets/config_checklist_template.md`。
