# ServoStudio2 直线电机配置清单

> 设备 / 工位：{{DEVICE}}
> 电机型号：{{MOTOR_MODEL}}
> 软件版本：{{SOFTWARE_VERSION}}
> 日期：{{DATE}}
> 执行人：{{OPERATOR}}

## 一、本机参数

| 项 | 值 | 单位 |
|---|---|---|
| 编码器类型 | {{ENCODER_TYPE}} | — |
| 编码器位数 | {{ENCODER_BITS}} | bit |
| 分辨率 | {{RESOLUTION}} | μm |
| 极距(N-N) | {{POLE_PITCH}} | mm |
| 峰值推力 | {{PEAK_FORCE}} | N |
| 持续推力 | {{CONT_FORCE}} | N |
| 峰值电流 | {{PEAK_CURRENT}} | A |
| 持续电流 | {{CONT_CURRENT}} | A |
| 相间电阻 | {{RESISTANCE}} | Ω |
| 相间电感 | {{INDUCTANCE}} | mH |
| 动子质量 | {{MASS}} | kg |
| 最大速度 | {{MAX_SPEED}} | mm/s |
| 温度传感器 | {{HAS_TEMP_SENSOR}} | — |

## 二、派生值（由规格算出）

| 项 | 公式 | 值 |
|---|---|---|
| 推力常数 | 峰值推力 ÷ 峰值电流 | {{FORCE_CONSTANT}} N/Arms |
| 单位转换分子 | 极距mm × 1000 ÷ 分辨率μm | {{UNIT_NUM}} |
| 单位转换分母 | 固定 | 1 |
| 最大位置误差 | 极距 ÷ 2 | {{MAX_POS_ERR}} mm |
| 到位位置误差 | 分辨率 × 10 | {{IN_POS_ERR}} mm |
| 用户速度限制 | 电机最大速度 | {{SPEED_LIMIT}} mm/s |
| 用户电流限定 | min(电机峰值, 驱动器峰值) | {{CURRENT_LIMIT}} A |
| 回零类型 | 绝对值编码器 | 35 |

## 三、执行步骤

| # | 步骤 | 关键值 | 判据 | 完成 |
|---|---|---|---|---|
| 1 | 通信连接 | COM{{PORT}} / 115200 / None | 在线 + 连接成功 + 参数置灰 | ☐ |
| 2 | 恢复出厂 | 警告框选「否」→ 切 Comm Mode 0 选「是」 | 命令源为串行命令，连接保持 | ☐ |
| 3 | 定义新电机 | 电机类型：直线电机 | 系列变 User Motors | ☐ |
| 4 | 填电机参数 | 见下方参数表 | 十项齐全，NEXT 转绿 | ☐ |
| 5 | 编码器 | BiSS-C 接口编码器 | Feedback Type 16 / Encoder Type 0 | ☐ |
| 6 | 过温 | 无传感器 → 3-忽略温度反馈输入 | 点「完成」向导结束 | ☐ |
| 7 | 写入驱动器 | — | 回显电流 ×√2、推力常数 ÷√2 | ☐ |
| 8 | 清除故障 | — | 故障列表清空 | ☐ |
| 9 | 运动单位 | 3-mm / 1-mm/s / 1-mm/s^2 | 位置显示变 mm | ☐ |
| 10 | 总线单位 | 分子 {{UNIT_NUM}}，分母 1 | Increment 间距 = 分辨率 | ☐ |
| 11 | 位置限定 | {{MAX_POS_ERR}} / {{IN_POS_ERR}} | — | ☐ |
| 12 | 速度限定 | {{SPEED_LIMIT}} → 点顶部「配置」 | 配置旁指示灯绿 | ☐ |
| 13 | 电流限定 | {{CURRENT_LIMIT}} | 取较小值且填满 | ☐ |
| 14 | 使能和故障 | Fb14 忽略 | — | ☐ |
| 15 | 勾跳过 ML/MR → 校验 | — | 弹窗通过 / 校验失败 | ☐ |
| 16 | 校验结果 | MPHASE {{MPHASE_OLD}} → {{MPHASE_NEW}} | 与上次偏差 ≤ 30° | ☐ |
| 17 | 回零 | 类型 35 → 开始 | 位置变 0 | ☐ |
| 18 | 工作模式 | 串行位置 / 绝对式 | — | ☐ |
| 19 | 试运行 | {{TARGET}} mm / {{VEL}} mm/s / {{ACC}} mm/s² | 先使能后开始 | ☐ |
| 20 | 到位核对 | 实际 {{ACTUAL_POS}} mm | 偏差 ≤ {{IN_POS_ERR}} mm | ☐ |
| 21 | 保存至驱动器 | — | 掉电保持 | ☐ |

## 四、数值口径记录

| 项 | 规则值 | 实填值 | 裁定 |
|---|---|---|---|
| 到位位置误差 | {{IN_POS_ERR}} mm | {{IN_POS_ERR_ACTUAL}} | {{DECISION_1}} |
| 用户电流限定 | {{CURRENT_LIMIT}} A | {{CURRENT_LIMIT_ACTUAL}} | {{DECISION_2}} |

## 五、验证结果

- 校验：{{SETUP_RESULT}}
- 回零：{{HOMING_RESULT}}
- 定位：命令 {{TARGET}} mm，实际 {{ACTUAL_POS}} mm，偏差 {{POS_ERROR}} mm
- 保存：{{SAVE_RESULT}}
- 遗留问题：{{OPEN_ISSUES}}
