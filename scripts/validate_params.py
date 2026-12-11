# -*- coding: utf-8 -*-
"""
ServoStudio2 直线电机配置参数计算 / 校验工具

用法:
  1) 生成填写单（只给电机规格，输出界面该填什么）
     python validate_params.py --spec spec.json

  2) 配置完成后反查（额外传界面实际值，逐项比对）
     python validate_params.py --spec spec.json --config actual.json

spec.json 最小字段:
  {
    "motor": {
      "peak_force_N": 118.4,
      "peak_current_A": 7.5,
      "continuous_current_A": 2.5,
      "phase_resistance_ohm": 2.5,
      "phase_inductance_mH": 5.4,
      "slider_mass_kg": 0.75,
      "pole_pitch_mm": 20,
      "max_speed_mm_s": 1000,
      "has_temp_sensor": false
    },
    "encoder": { "type": "BiSS-C", "resolution_um": 1, "bits": 26 },
    "drive":   { "peak_current_A": 12.728 }
  }

actual.json 可用键（均可选）:
  force_constant_N_per_Arms, unit_conversion_numerator, max_position_error_mm,
  in_position_error_mm, user_speed_limit_mm_s, user_current_limit_A,
  peak_current_Apeak, continuous_current_Apeak, force_constant_N_per_Apeak,
  homing_type

退出码: 0 正常 / 1 存在不一致项 / 2 输入错误
"""
import json
import math
import sys
import os

SQRT2 = math.sqrt(2.0)


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def need(d, key, where):
    if key not in d or d[key] is None:
        raise KeyError("缺少字段 %s.%s" % (where, key))
    return d[key]


def compute(spec):
    m = spec["motor"]
    e = spec["encoder"]
    d = spec.get("drive", {})

    peak_f = float(need(m, "peak_force_N", "motor"))
    peak_i = float(need(m, "peak_current_A", "motor"))
    cont_i = float(need(m, "continuous_current_A", "motor"))
    pitch = float(need(m, "pole_pitch_mm", "motor"))
    max_speed = float(need(m, "max_speed_mm_s", "motor"))
    res_um = float(need(e, "resolution_um", "encoder"))

    out = {}
    out["force_constant_N_per_Arms"] = peak_f / peak_i
    out["unit_conversion_numerator"] = pitch * 1000.0 / res_um
    out["unit_conversion_denominator"] = 1
    out["lpp"] = out["unit_conversion_numerator"] / out["unit_conversion_denominator"]
    out["increment_mm"] = res_um / 1000.0
    out["max_position_error_mm"] = pitch / 2.0
    out["in_position_error_mm"] = res_um * 10.0 / 1000.0
    out["user_speed_limit_mm_s"] = max_speed

    # 驱动器内部换算
    out["peak_current_Apeak"] = peak_i * SQRT2
    out["continuous_current_Apeak"] = cont_i * SQRT2
    out["force_constant_N_per_Apeak"] = out["force_constant_N_per_Arms"] / SQRT2

    drive_peak = d.get("peak_current_A")
    if drive_peak is None:
        out["user_current_limit_A"] = out["peak_current_Apeak"]
        out["current_limit_source"] = "未给驱动器峰值电流，按电机峰值"
    else:
        out["user_current_limit_A"] = min(out["peak_current_Apeak"], float(drive_peak))
        out["current_limit_source"] = ("电机侧封顶" if out["peak_current_Apeak"] < float(drive_peak)
                                       else "驱动器侧封顶")

    out["homing_type"] = 35
    out["over_temp_action"] = "3-忽略温度反馈输入" if not m.get("has_temp_sensor", False) \
        else "按需在 0/4/5 中选择"
    return out


def print_fill_sheet(spec, c):
    m = spec["motor"]
    e = spec["encoder"]
    print("=" * 62)
    print("ServoStudio2 直线电机 —— 界面填写单")
    print("=" * 62)
    print("\n[New Motor · 第1页]")
    print("  电机类型            : 直线电机")
    print("  电机峰值电流        : %.4g  Arms" % m["peak_current_A"])
    print("  电机连续电流        : %.4g  Arms" % m["continuous_current_A"])
    print("  电机最大速度        : %.4g  mm/s" % m["max_speed_mm_s"])
    print("  电机线间电感        : %.4g  mH" % m.get("phase_inductance_mH", float("nan")))
    print("  电机线间电阻        : %.4g  ohm" % m.get("phase_resistance_ohm", float("nan")))
    print("  电机极数            : 2 (灰显不可改)")
    print("  直线电机推力常数    : %.4g  N/Ampere RMS" % c["force_constant_N_per_Arms"])
    print("  直线电机动子质量    : %.4g  Kg" % m.get("slider_mass_kg", float("nan")))
    print("  电机磁极距(N-N)     : %.4g  mm" % m["pole_pitch_mm"])

    print("\n[New Motor · 第2页 编码器]")
    print("  编码器类型          : %s" % e.get("type", "BiSS-C 接口编码器"))
    print("  分辨率              : %.4g  um" % e["resolution_um"])
    print("  数据长度            : %s bit" % e.get("bits", "见编码器规格"))
    print("  有效分辨率          : %s bit" % e.get("bits", "见编码器规格"))

    print("\n[New Motor · 第3页 过温]")
    print("  电机过温报警方式    : %s" % c["over_temp_action"])

    print("\n[运动 · 运动单位]")
    print("  直线位置单位        : 3-mm")
    print("  直线速度单位        : 1-mm/s")
    print("  直线加减速度单位    : 1-mm/s^2")
    print("  单位转换分子        : %d" % round(c["unit_conversion_numerator"]))
    print("  单位转换分母        : 1")
    print("  Increment 间距      : %.6g mm (自动)" % c["increment_mm"])

    print("\n[配置 · 限值]")
    print("  最大位置误差        : %.6g mm  (极距/2)" % c["max_position_error_mm"])
    print("  到位位置误差        : %.6g mm  (分辨率x10)" % c["in_position_error_mm"])
    print("  用户速度限制        : %.6g mm/s (电机最大速度)" % c["user_speed_limit_mm_s"])
    print("  用户电流限定        : %.6g A   (%s)" % (c["user_current_limit_A"], c["current_limit_source"]))

    print("\n[运动 · 回零]")
    print("  回零类型            : %d (声明当前位置为零位)" % c["homing_type"])

    print("\n[写入驱动器后应看到的回显值]")
    print("  连续电流            : %.4g A   (输入 %.4g Arms x sqrt2)" % (c["continuous_current_Apeak"], m["continuous_current_A"]))
    print("  峰值电流            : %.4g A   (输入 %.4g Arms x sqrt2)" % (c["peak_current_Apeak"], m["peak_current_A"]))
    print("  推力常数            : %.4g N/A (输入 %.4g N/Arms / sqrt2)" % (c["force_constant_N_per_Apeak"], c["force_constant_N_per_Arms"]))
    print("  每极距线数          : %d LPP" % round(c["lpp"]))


def print_compare(c, actual):
    keys = [
        ("force_constant_N_per_Arms", "推力常数(N/Arms)", 0.01),
        ("unit_conversion_numerator", "单位转换分子", 0.5),
        ("max_position_error_mm", "最大位置误差(mm)", 0.001),
        ("in_position_error_mm", "到位位置误差(mm)", 1e-6),
        ("user_speed_limit_mm_s", "用户速度限制(mm/s)", 0.001),
        ("user_current_limit_A", "用户电流限定(A)", 0.001),
        ("peak_current_Apeak", "峰值电流回显(A)", 0.001),
        ("continuous_current_Apeak", "连续电流回显(A)", 0.001),
        ("force_constant_N_per_Apeak", "推力常数回显(N/A)", 0.001),
        ("homing_type", "回零类型", 0),
    ]
    print("\n" + "=" * 62)
    print("与界面实际值比对")
    print("=" * 62)
    print("%-26s %12s %12s   %s" % ("项目", "期望", "实际", "结果"))
    print("-" * 62)
    fails = 0
    skipped = 0
    for key, label, tol in keys:
        if key not in actual:
            skipped += 1
            continue
        exp = float(c[key])
        act = float(actual[key])
        ok = abs(exp - act) <= tol
        if not ok:
            fails += 1
        print("%-26s %12.5g %12.5g   %s" % (label, exp, act, "PASS" if ok else "FAIL"))
        if not ok and tol <= 0.01:
            print("      ↳ 提示: 差值 %.5g，检查是否误用了 Apeak/Arms 换算或单位未统一" % (act - exp))
    print("-" * 62)
    print("比对完成：失败 %d 项，未提供 %d 项" % (fails, skipped))
    return fails


def main():
    argv = sys.argv[1:]
    if "--spec" not in argv:
        print(__doc__)
        return 2
    spec_path = argv[argv.index("--spec") + 1]
    if not os.path.exists(spec_path):
        print("找不到规格文件: %s" % spec_path)
        return 2
    try:
        spec = load(spec_path)
        c = compute(spec)
    except KeyError as e:
        print("输入错误: %s" % e)
        return 2

    print_fill_sheet(spec, c)

    if "--config" in argv:
        cfg_path = argv[argv.index("--config") + 1]
        actual = load(cfg_path)
        fails = print_compare(c, actual)
        return 0 if fails == 0 else 1

    print("\n提示: 传 --config actual.json 可与界面实际值逐项比对")
    return 0


if __name__ == "__main__":
    sys.exit(main())
