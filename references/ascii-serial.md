# 串口 ASCII 直连路线（推荐）

不经过 ServoStudio 界面，直接对 COM 口发 ASCII 命令读写 VarCom 变量。优势：可脚本化、每条命令有回包可验证、不需要窗口焦点、不需要登录密码。ServoStudio 打开时会独占串口，此时必须先「断开」或关闭程序。

## 一、链路

| 项 | 值 |
|---|---|
| 端口 | 驱动器 USB 转串口（本机 `COM4`，CH9102） |
| 参数 | **115200 / 8 / None / 1** |
| 终止符 | `\r\n` |
| 提示符 | `--> `（回包格式：`<回显> \\r\\n <结果> \\r\\n--> `） |
| 读 | 直接发变量名，如 `MPITCH` → `MPITCH 20.000 [mm]` |
| 写 | 变量名 + 空格 + 值，如 `MPITCH 20` → `MPITCH 20`（回显即成功，无 OK） |

读取要点：每发一条命令前清空接收缓冲（`DiscardInBuffer`），发完等 350~600 ms 再 `ReadExisting`，否则响应会与下一条粘连。

## 二、错误码

| 回包 | 含义 | 典型原因 |
|---|---|---|
| `ERR 20 Unknown command` | 命令名不存在 | 变量名拼错；该参数不开放 ASCII |
| `ERR 25 Value out of range` | 值不在枚举内 | 枚举取值猜错（如 MOTORTYPE 写 1） |
| `ERR 28 Syntax error` | 语法错 | 带引号的字符串参数（如 MOTORNAME）、参数个数不对 |
| `ERR 29 Value too high` | 超上限 | 超出该变量 Range（如 UNITSLINVEL 写 3） |
| `ERR 36 Not programmable` | 不可写 | 该变量只读（SWEN/INPOS/VMAX），或当前状态不允许 |

## 三、配置顺序（顺序错会导致数值被按错误单位换算）

```
1  MOTORTYPE 2                    电机类型＝直线（0=旋转）→ CONFIG
2  MPITCH / MPOLES                极距、极数
3  ML / MR / MMASS / MKF          电感、电阻、动子质量、推力常数
4  MICONT / MIPEAK / MSPEED       电流与最大速度
5  FEEDBACKTYPE 16 + MENCTYPE 0   BiSS-C 必须成对写，否则 FLT 34/106
6  MENCRES 5000                   每极距线数（LPP）
7  UNITSLINPOS 3                  位置单位→mm（速度/加速度自动跟随，保持 1）
8  PEMAX / PEINPOS                最大位置误差、到位位置误差
9  VLIM / ILIM                    速度限值、电流限值
10 HOMETYPE 35 / THERMODE 3       回零类型、忽略恒温器
11 CONFIG → CLEARFAULTS → SAVE
```

**第 1 步必须最先做**。若先按旋转电机写数值再改 `MOTORTYPE`，驱动器会把 `MSPEED 1000` 当 rpm 换算成 333.333 mm/s、`PEMAX 10` 当 rev 换算成 200 mm，必须回头重写一遍。

## 四、校验（等同界面「校验」）

```
MOTORSETUP                        → Stage 6/55 State: Wait for enable
EN                                → ACTIVE 1 / READY 1 / SWEN 1
  Stage 9/55   Force build
  Stage 19/55  Check currents
  Stage 20/55  Check direction
  Stage 30/55  Feedback run
  Stage 31/55  Feedback negative run
  Stage 52/55  Torque command
  Stage 55/55  Wait for configuration end
CONFIG                            → Motor Setup Succeeded
K                                 → SWEN 0 / ACTIVE 0
SAVE
```

- 全程约 **78 s**，电流脉冲 630~704 mA。
- 轮询 `MOTORSETUPST`；见到 `Wait for enable` 立即发 `EN`；见到 `Wait for configuration` 发 `CONFIG`；见到 `Succeeded` 结束。
- **不要中途发 `MOTORSETUP 0`**（那是中止命令），中止后状态变 `Motor Setup Failed`，需重跑完整流程。
- `MOTORSETUP` 会改写 `MFBDIR / MENCRES / MPOLES / MPHASE / MENCZPOS`。
- 判据：同台电机两次校验 `MPHASE` 偏差 ≤ 30°，实测两次均为 **80°**，偏差 0°。

## 五、置零与定位

```
OPMODE 8          串行位置模式（0=速度，2=电流，8=位置，4=齿轮/脉冲）
ACC 1000          加速度 mm/s²
DEC 1000          减速度 mm/s²
EN                使能
HOMECMD           HOMETYPE 35 → 把当前位置声明为 0，不移动（实测 -23.990 → 0.000 瞬时完成）
MOVEABS 100 50    绝对定位：距离 mm、速度 mm/s
轮询 PFB / PE / INPOS / STOPPED 判断到位
K                 撤使能
SAVE
```

- `HOMECMD` 要求先处于 `OPMODE 8` **且已使能**；中止用 `HOMECMD 0`。
- 到位判据：`PE` 收敛、`INPOS 1`、`V 0`。
- 实测：`MOVEABS 100 50`（ACC/DEC 1000）→ 2.9 s 到达，`PFB 100.000`、`PE 0.000`、`INPOS 1`。

## 六、两个容易误用的命令

| 命令 | 实际语义 | 误判后果 |
|---|---|---|
| `ZERO` | `ZERO{0\|1}` 是**锁轴标定**（锁住转子以确定 MPHASE），不是置零 | 想置零却把轴锁住并通固定电流 |
| `SWEN` | 只读状态位，不能写 | `SWEN 1` 报 `ERR 36`；应用 `EN` / `K` |

## 七、工程化注意

- **Windows 下长命令易失败**：在 WorkBuddy 沙箱里，超长内联脚本会报 `CreateProcessW (ConPTY) 失败: 文件名或扩展名太长`。把逻辑写成 `.ps1` 文件，再用 `powershell -NoProfile -ExecutionPolicy Bypass -File xxx.ps1` 执行。
- **串口独占**：ServoStudio 在线时打开端口会 `访问被拒绝`，先让其断开。
- **运动前先备份**：把所有当前变量读一遍存 JSON，改坏了可逐项回滚。
- **运动中要监控**：轮询 `PFB`，超出目标一定余量立即 `STOP`；同时轮询 `FLT`。

## 八、配套脚本

`scripts/drive_cli.ps1` 封装了上述动作，零依赖（.NET SerialPort）：

```powershell
# 状态总览
powershell -NoProfile -ExecutionPolicy Bypass -File drive_cli.ps1 -Action status

# 读单个变量
... -Action read -Name MPHASE

# 写单个变量
... -Action write -Name VLIM -Value 1000

# 生效 + 保存
... -Action apply

# 校验（自动等待并使能）
... -Action setup

# 置零 / 定位
... -Action zero
... -Action move -Dist 100 -Vel 50 -Acc 1000 -Dec 1000
```
