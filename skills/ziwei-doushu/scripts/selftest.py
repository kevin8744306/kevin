# -*- coding: utf-8 -*-
"""自检：农历换算、紫微起例、命宫与大限顺逆。

运行：python scripts/selftest.py
"""

import sys
from datetime import date

import ziwei_core as C
import ziwei_chart as Z
import ziwei_timing as T

FAIL = []


def check(name, got, want):
    if got != want:
        FAIL.append("%s: got %r want %r" % (name, got, want))


def main():
    # 农历换算（对照权威历法数据）
    for solar, lunar in [
        ((1990, 5, 17), (1990, 4, 23)),
        ((1961, 4, 19), (1961, 3, 5)),
        ((1947, 7, 21), (1947, 6, 4)),
        ((2023, 3, 22), (2023, -2, 1)),
        ((2024, 2, 10), (2024, 1, 1)),
        ((2000, 1, 1), (1999, 11, 25)),
        ((2100, 12, 31), (2100, 12, 1)),
        ((1900, 2, 1), (1900, 1, 2)),
    ]:
        d = date(*solar)
        check("solar_to_lunar %s" % (solar,), C.solar_to_lunar(d), lunar)
        check("lunar_to_solar %s" % (lunar,), C.lunar_to_solar(*lunar), d)

    # 紫微起例：书内简索表若干格
    cases = [
        ((1, 2), 1), ((2, 2), 2), ((3, 2), 2), ((16, 2), 9),
        ((1, 3), 4), ((2, 3), 1), ((28, 3), 1),
        ((1, 4), 11), ((2, 4), 4), ((18, 4), 8),
        ((1, 5), 6), ((30, 5), 7),
        ((1, 6), 9), ((2, 6), 6), ((13, 6), 11), ((30, 6), 6),
    ]
    for (day, ju), want in cases:
        check("ziwei day=%d ju=%d" % (day, ju), C.ziwei_index(day, ju), want)

    # 天府 = (4 - 紫微) mod 12
    check("tianfu(0)", C.tianfu_index(0), 4)
    check("tianfu(2)", C.tianfu_index(2), 2)
    check("tianfu(8)", C.tianfu_index(8), 8)

    # 《天纪》紫微19：1961 辛丑年三月初五 戌时 阴女
    ch = Z.build(lunar_known=True, year=1961, month=3, day=5, hour=20, gender="女")
    check("case19 命宫", C.ZHI[ch["ming"]], "午")
    check("case19 身宫", C.ZHI[ch["shen"]], "寅")
    check("case19 局", ch["ju"], 4)
    check("case19 紫微", C.ZHI[ch["ziwei_index"]], "子")
    check("case19 命宫星", [x for x in ch["stars"][ch["ming"]] if x in ("贪狼", "左辅", "天魁")],
           ["贪狼", "左辅", "天魁"])
    check("case19 大限逆行", ch["limits_forward"], True)
    check("case19 首限", (ch["limits"][0]["start_age"], ch["limits"][0]["end_age"]), (4, 13))

    # 《天纪》紫微22：1947 丁亥年六月初四 巳时 阴男
    ch2 = Z.build(lunar_known=True, year=1947, month=6, day=4, hour=10, gender="男")
    check("case22 命宫", C.ZHI[ch2["ming"]], "寅")
    check("case22 局", ch2["ju"], 4)
    check("case22 紫微", C.ZHI[ch2["ziwei_index"]], "寅")
    check("case22 命宫星", [x for x in ch2["stars"][ch2["ming"]]
                            if x in ("紫微", "天府", "火星", "天刑", "孤辰")],
           ["紫微", "天府", "火星", "天刑", "孤辰"])
    check("case22 大限逆行", ch2["limits_forward"], False)

    # 真太阳时：成都应比标准时早约 64 分钟
    from datetime import datetime
    tst, corr = Z.true_solar(datetime(1990, 5, 17, 12, 0), 104.1)
    check("成都经度校正范围", -70 < corr < -55, True)
    check("成都真太阳时小时", tst.hour, 11)

    SP = set(C.SUIQIAN) | set(C.JIANGQIAN) | set(C.BOSHI) | set(C.CHANGSHENG)
    c61 = Z.build(lunar_known=True, year=1961, month=3, day=5, hour=20, gender="女")
    for zhi, want in {"午": "沐浴", "未": "冠带", "申": "临官", "酉": "帝旺"}.items():
        check("长生1961 %s" % zhi, want in [x for x in c61["stars"][C.ZHI.index(zhi)] if x in SP], True)
    for zhi, want in {"午": "大耗", "未": "伏兵", "申": "官府", "酉": "博士"}.items():
        check("博士1961 %s" % zhi, want in [x for x in c61["stars"][C.ZHI.index(zhi)] if x in SP], True)
    for zhi, want in {"午": "咸池", "丑": "华盖"}.items():
        check("将前1961 %s" % zhi, want in [x for x in c61["stars"][C.ZHI.index(zhi)] if x in SP], True)
    c47 = Z.build(lunar_known=True, year=1947, month=6, day=4, hour=10, gender="男")
    for zhi, want in {"寅": "临官", "丑": "帝旺", "子": "衰"}.items():
        check("长生1947 %s" % zhi, want in [x for x in c47["stars"][C.ZHI.index(zhi)] if x in SP], True)

    # 夏令时：1988-06-15 07:30 北京，夏令时先减 1 小时，真太阳时约 06:15 -> 卯时
    ch_dst = Z.build(lunar_known=False, year=1988, month=6, day=15, hour=7, minute=30,
                     gender="男", longitude=116.4)
    check("DST 生效", ch_dst["dst_applied"], True)
    check("DST 后时支", ch_dst["hour_zhi"], 3)

    # 立春分界：1990-02-03 12:00 仍在己巳年（立春 02-04 10:12）
    c_lunar = Z.build(lunar_known=False, year=1990, month=2, day=3, hour=12, gender="男",
                      longitude=120, solar_correction=False)
    c_lichun = Z.build(lunar_known=False, year=1990, month=2, day=3, hour=12, gender="男",
                       longitude=120, solar_correction=False, year_boundary="lichun")
    check("农历年分界", C.ZHI[c_lunar["year_zhi"]], "午")
    check("立春分界", C.ZHI[c_lichun["year_zhi"]], "巳")

    # 流年十二神按流年支重起：2027 丁未，岁建在未、官符在亥
    sm = T.year_spirit_map(c_lunar, 2027)
    check("2027 岁建", sm["岁前"]["岁建"], 7)
    check("2027 官符", sm["岁前"]["官符"], 11)

    # 生育判据（r9）：大限落本命子女宫 + 流年夫妻宫踏喜星；男方 2010 应排在高分位
    import ziwei_eval as E
    his = Z.build(lunar_known=False, year=1975, month=7, day=14, hour=8, gender="男",
                  longitude=108.2)
    check("2010 生子分位", E.rank(his, 2010, "子", "流年") >= 0.9, True)

    # r10 三条：创业本命视角、官非地劫、合婚离婚项
    check("2005 创业分位", E.rank(his, 2005, "创业", "流年") >= 0.7, True)
    check("2023 官非分位", E.rank(his, 2023, "官非", "流年") >= 0.5, True)
    her2 = Z.build(lunar_known=False, year=1978, month=7, day=23, hour=8, gender="女",
                   longitude=120)
    check("她 2020 离婚（合婚）", E.rank(her2, 2020, "离婚", "流年", partner=his) >= 0.8, True)

    # r11：父丧候选年 1988 应排最高，1989 应排除；丧判据按流年命宫入本命父母＋丧星
    check("1988 父丧分位", E.rank(her2, 1988, "丧", "流年") >= 0.9, True)
    check("1989 排除", E.rank(her2, 1989, "丧", "流年") <= 0.3, True)

    if FAIL:
        print("FAILED %d" % len(FAIL))
        for f in FAIL:
            print(" -", f)
        return 1
    print("ALL OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
