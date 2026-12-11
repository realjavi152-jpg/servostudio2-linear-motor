# ServoStudio2 Linear Motor Skill

**高创 Servotronix CDHD / CDHD2S 直线电机配置与调试 AI Skill**

面向工业自动化工程师、伺服调试工程师和具备本地工具调用能力的 AI Agent。将直线电机规格、编码器参数、驱动器配置、校验、回零和定位验证整理成可复用的工程流程。

本项目为工程经验整理与辅助工具，并非 Servotronix 官方软件或官方技术文档。不同驱动器型号、固件及编码器的兼容性须现场核实。

## 功能

- ServoStudio 2 图形界面配置：通信、电机向导、单位转换、限值、校验、回零、试运行与保存。
- ASCII 串口配置：VarCom 参数读写、`CONFIG`、`SAVE`、`MOTORSETUP`、`HOMECMD` 和 `MOVEABS`。
- BiSS-C 绝对值编码器配置及反馈故障排查。
- 电机规格参数计算：Arms/Apeak、推力常数、极距与分辨率、位置误差和限值。
- Python 参数填写单及比对工具、PowerShell 串口辅助脚本、调试验收清单。
- 记录校验重复性、定位偏差及规则值与实填值的差异。

## 适用范围

| 项目 | 说明 |
| --- | --- |
| 驱动器 | Servotronix CDHD / CDHD2S（原 Skill 包含 CDHD2S-PN） |
| 电机 | 直线电机 |
| 编码器 | 重点为 BiSS-C 绝对值编码器 |
| 软件 | ServoStudio 2 |
| 串口 | 115200 baud，8N1；实际端口按设备管理器确认 |
| 脚本 | Python 3（标准库）；Windows PowerShell 与 .NET SerialPort |
| AI Agent | 支持读取 SKILL.md 的 Agent；实际设备操作还需本地工具、串口权限和人工监护 |

其他编码器、固件、驱动器及总线模式不应直接套用示例。软件参数说明不代表已完成全部型号兼容性验证。

## 目录

```text
servostudio2-linear-motor/
├── README.md
├── SKILL.md
├── assets/
│   ├── config_checklist_template.md
│   └── spec_example.json
├── references/
│   ├── ascii-serial.md
│   ├── parameters.md
│   └── pitfalls.md
└── scripts/
    ├── drive_cli.ps1
    └── validate_params.py
```

## 安装与使用

### 1. 导入 AI Skill

下载或克隆仓库后，将完整 Skill 目录放入所用 Agent 支持的 Skills 目录（或在 Agent 的 Skill 管理界面导入）。保留 `SKILL.md`、`scripts`、`references` 和 `assets` 的相对路径。

WorkBuddy、Codex、Claude Code、Antigravity 等客户端的导入方法与实际工具权限可能因版本而异，本项目未逐一验证这些客户端。若客户端不能自动识别 Skill，可让其读取 `SKILL.md` 及相关引用文档。

建议提示词：

> 使用 servostudio2-linear-motor Skill，根据我提供的电机、编码器和驱动器规格生成配置填写单及验收清单。先只做离线计算，列出缺失项和疑点，不连接驱动器、不写参数、不使能、不运动。

### 2. 离线参数计算（建议先执行）

在 Skill 根目录执行：

```powershell
python scripts/validate_params.py --spec assets/spec_example.json
```

复制样例 JSON 后，将电机、电流、极距、编码器和驱动器数据改成当前设备的已核实规格。电机电流输入字段按原工具的 Arms 约定，驱动器峰值电流按 Apeak 约定；若厂家规格为 Apeak，须先正确换算，不得直接填入 Arms 字段。

若已有界面参数导出的 JSON，可进行比较：

```powershell
python scripts/validate_params.py --spec assets/spec_example.json --config actual.json
```

`actual.json` 由用户准备，支持的字段见 Python 文件顶部说明。退出码：0 正常、1 存在不一致、2 输入错误（脚本未覆盖所有非法输入情形）。缺项不得按其他设备猜测。

### 3. 现场配置

- 优先阅读 [SKILL.md](SKILL.md)，确认型号、规格、编码器和机械安全条件。
- 根据现场条件选择 GUI 或 [ASCII 串口路线](references/ascii-serial.md)。
- 参数修改前备份原有配置，关闭 ServoStudio 的在线串口连接后才能由其他程序独占串口。
- 核对电机类型、单位与反馈配置，逐项读取确认；不要将示例值直接用于实际设备。
- 校验、回零及定位前需现场人员逐次授权；采用安全的低速低加速度试运行。
- 最后填写 [配置验收清单](assets/config_checklist_template.md)，记录实际结果与遗留问题。

## 重要安全限制（使用脚本前必读）

本 Skill 及脚本会涉及真实机械设备，不能替代硬件安全回路、急停、限位、制动及现场监护。垂直轴、悬挂负载或失能可能滑落的轴须有独立防坠措施。

原 `drive_cli.ps1` 存在以下需先评估的限制：

- **即使执行 `status` 或 `read`，脚本的 `finally` 也会发送 `K` 撤使能，不是真正的只读工具。** 不得在生产设备运动中、悬挂负载或需要保持力矩的场合直接执行。
- `setup`、`zero`、`move` 可自动使能或触发运动，原脚本没有交互式人工确认门槛；AI Agent 不得无人值守调用。
- `move` 的软件越界判定基于目标绝对值的对称范围，不等于真实机械软硬限位；故障及到位解析也需针对实机回包复核。
- `zero` 依赖正确的 `HOMETYPE`，原脚本未先验证其为 35；部分失败或超时路径可能继续保存，不能据脚本结束认定操作成功。
- 参数计算示例给出极距 20 mm、分辨率 1 μm 时单位转换分子 20000；串口实例使用 `MENCRES 5000`。两者不能未经核实直接等同，须结合编码器计数定义、固件与实测位移验证。
- 原 `pitfalls.md` 中有关 Apeak 规格直接填 Arms 的表述存在矛盾。以厂家规格单位为准：Apeak 转 Arms 应除以 √2；Arms 转 Apeak 应乘以 √2（在适用的正弦电流定义下）。
- 不得默认忽略温度保护、屏蔽故障或恢复出厂。应先核实传感器、报警原因、型号与现场安全要求；恢复出厂前完成备份。

这些限制已在本 README 标注，原脚本及原 Skill 正文未修改，未进行实机验证。建议先完成脚本安全审查再连接真实设备。

## 参考资料

- [参数与换算](references/parameters.md)
- [ASCII 串口协议及调试经验](references/ascii-serial.md)
- [常见问题与数值口径](references/pitfalls.md)

官方 VarCom 手册未随本压缩包提供。命令、枚举、参数范围及适用性应以当前驱动器对应的官方文档为准。

## 版本与许可

本次整理新增 README，保留原始 Skill 和所有脚本。原包未附许可证；未擅自授予开源许可。对外公开或分发前，请确认有权发布这些内容。
