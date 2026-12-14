"""Generate deterministic sample data for the Hanbit Precision (fictional) DB.

Usage:  python3 generate_data.py > seed.sql
Everything here is synthetic. Company, customers and equipment are fictional.
"""

import random
from datetime import date, datetime, timedelta

R = random.Random(20251214)
out: list[str] = []


def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (date, datetime)):
        return f"'{v.isoformat(sep=' ') if isinstance(v, datetime) else v.isoformat()}'"
    return "'" + str(v).replace("'", "''") + "'"


def insert(table, cols, rows):
    if not rows:
        return
    out.append(f"-- {table}: {len(rows)} rows")
    for i in range(0, len(rows), 500):
        chunk = rows[i : i + 500]
        vals = ",\n".join("(" + ",".join(q(v) for v in r) + ")" for r in chunk)
        out.append(f"INSERT INTO {table} ({','.join(cols)}) VALUES\n{vals};")


# ---------- master ----------
regions = [
    ("R01", "수도권", "KR"), ("R02", "충청권", "KR"), ("R03", "영남권", "KR"),
    ("R04", "호남권", "KR"), ("R10", "North America", "US"), ("R20", "Vietnam", "VN"),
]
insert("mst.rgn", ["rgn_cd", "rgn_nm", "cntry_cd"], regions)

cust_names = [
    "대성모터스", "한결전자", "세진오토텍", "미래로보틱스", "가온정밀", "다온산업", "누리기계", "태평양부품",
    "동방유통", "신일상사", "청운무역", "하나테크", "Apex Motors Inc", "Bluewave Robotics", "Saigon Auto Parts",
    "Hanoi Electronics", "국방조달본부", "한국철도부품", "새솔에너지", "온누리배터리", "케이씨모빌리티",
    "제이엠전장", "에스비정공", "유니온디스트리뷰션", "베스트파츠몰", "Pacific Distribution LLC",
    "그린모빌리티", "에이원오토", "대한로봇", "삼우하이텍",
]
customers = []
for i, nm in enumerate(cust_names, start=1):
    grp = "GOV" if nm in ("국방조달본부", "한국철도부품") else ("DST" if any(k in nm for k in ("유통", "상사", "무역", "Distribution", "디스트리", "몰")) else "OEM")
    rgn = "R10" if nm in ("Apex Motors Inc", "Bluewave Robotics", "Pacific Distribution LLC") else (
        "R20" if nm in ("Saigon Auto Parts", "Hanoi Electronics") else R.choice(["R01", "R01", "R02", "R03", "R03", "R04"]))
    customers.append((f"C{i:04d}", nm, rgn, grp, date(2018, 1, 1) + timedelta(days=R.randint(0, 2200)), "N" if i in (9, 21) else "Y"))
insert("mst.cust_m", ["cust_cd", "cust_nm", "rgn_cd", "cust_grp", "reg_dt", "active_yn"], customers)

items = [
    # finished goods (sold)
    ("FG-100", "서보모터 SM-100", "FG", "EA", 182000), ("FG-150", "서보모터 SM-150", "FG", "EA", 241000),
    ("FG-200", "감속기 RG-200", "FG", "EA", 96000), ("FG-210", "감속기 RG-210 고정밀", "FG", "EA", 154000),
    ("FG-300", "리니어 액추에이터 LA-300", "FG", "EA", 318000), ("FG-400", "로봇 관절모듈 JM-400", "FG", "EA", 655000),
    ("FG-500", "모터 드라이버 MD-500", "FG", "EA", 88000), ("FG-510", "모터 드라이버 MD-510 EtherCAT", "FG", "EA", 121000),
    ("FG-600", "엔코더 EN-600", "FG", "EA", 41000), ("FG-700", "브레이크 유닛 BU-700", "FG", "EA", 57000),
    # semi-finished
    ("SF-110", "로터 어셈블리", "SFG", "EA", 38000), ("SF-120", "스테이터 어셈블리", "SFG", "EA", 46000),
    ("SF-210", "기어 세트", "SFG", "EA", 29000), ("SF-610", "엔코더 PCB", "SFG", "EA", 12000),
    # raw materials
    ("RM-001", "전기강판", "RM", "KG", 2100), ("RM-002", "에나멜 동선", "RM", "KG", 11800),
    ("RM-003", "네오디뮴 자석", "RM", "EA", 3400), ("RM-004", "베어링 6202", "RM", "EA", 1900),
    ("RM-005", "알루미늄 하우징", "RM", "EA", 7600), ("RM-006", "합금강 봉재", "RM", "KG", 3900),
]
insert("mst.item_m", ["item_cd", "item_nm", "item_type", "uom", "std_cost"], items)
fg = [i for i in items if i[2] == "FG"]
list_price = {i[0]: round(i[4] * R.uniform(1.35, 1.7), -2) for i in fg}

# ---------- ERP sales ----------
def sales_orders(year, n, prefix):
    hdr, lines = [], []
    for k in range(1, n + 1):
        so_no = f"{prefix}{year % 100:02d}{k:05d}"
        c = R.choice(customers[:-2] if year == 2025 else customers)
        d = date(year, 1, 1) + timedelta(days=R.randint(0, 364))
        st = R.choices(["C", "S", "O", "X"], [70, 15, 8, 7])[0]
        if year == 2025 and d > date(2025, 12, 1):
            st = R.choice(["O", "S"])
        hdr.append((so_no, c[0], d, st, "USD" if c[2] == "R10" else "KRW"))
        for ln in range(1, R.randint(1, 4) + 1):
            it = R.choice(fg)
            qty = R.choice([5, 10, 20, 50, 100, 200]) if c[3] != "GOV" else R.choice([100, 300, 500])
            disc = {"OEM": 0.05, "DST": 0.12, "GOV": 0.0}[c[3]] + R.choice([0, 0, 0.02])
            lines.append((so_no, ln, it[0], qty, list_price[it[0]], round(disc, 4)))
    return hdr, lines


so_h_23, _ = sales_orders(2023, 300, "SO")
insert("erp.so_h_2023", ["so_no", "cust_cd", "so_dt", "status", "cur"], so_h_23)
so_h, so_d = sales_orders(2025, 1400, "SO")
insert("erp.so_h", ["so_no", "cust_cd", "so_dt", "status", "cur"], so_h)
insert("erp.so_d", ["so_no", "line_no", "item_cd", "qty", "unit_prc", "disc_rt"], so_d)

lines_by_so: dict[str, list] = {}
for ln in so_d:
    lines_by_so.setdefault(ln[0], []).append(ln)

inv_h, inv_d, rtn = [], [], []
ik = rk = 0
for so in so_h:
    if so[3] not in ("S", "C"):
        continue
    ik += 1
    inv_no = f"IV25{ik:06d}"
    inv_dt = so[2] + timedelta(days=R.randint(3, 20))
    if inv_dt.year > 2025:
        inv_dt = date(2025, 12, 31)
    inv_h.append((inv_no, so[0], so[1], inv_dt))
    for ln in lines_by_so[so[0]]:
        amt = round(ln[3] * ln[4] * (1 - ln[5]), 2)
        inv_d.append((inv_no, ln[1], ln[2], ln[3], amt, round(amt * 0.1, 2)))
        if R.random() < 0.035:
            rk += 1
            rq = max(1, ln[3] // R.choice([5, 10, 20]))
            reason = R.choices(["DEF", "WRG", "LAT"], [60, 25, 15])[0]
            rdt = min(inv_dt + timedelta(days=R.randint(5, 40)), date(2025, 12, 31))
            rtn.append((f"RT25{rk:05d}", inv_no, ln[2], rq, round(rq * ln[4] * (1 - ln[5]), 2), rdt, reason))
insert("erp.inv_h", ["inv_no", "so_no", "cust_cd", "inv_dt"], inv_h)
insert("erp.inv_d", ["inv_no", "line_no", "item_cd", "qty", "amt", "vat_amt"], inv_d)
insert("erp.rtn", ["rtn_no", "inv_no", "item_cd", "rtn_qty", "rtn_amt", "rtn_dt", "reason_cd"], rtn)

# ---------- MES ----------
eqps = []
for p, pnm in (("P100", "평택"), ("P200", "구미")):
    for line in ("L1", "L2", "L3"):
        for m in (1, 2):
            eqps.append((f"{p[1]}{line}M{m}", f"{pnm} {line} {'권선기' if m == 1 else '조립기'} #{m}", line, p))
insert("mes.eqp", ["eqp_id", "eqp_nm", "line_cd", "plant_cd"], eqps)
eqp_quality = {e[0]: R.uniform(0.008, 0.045) for e in eqps}
eqp_quality["2L3M2"] = 0.075  # one problematic machine — good for diagnostic questions

wo, prod, defects = [], [], []
defect_codes = [
    ("D01", "권선 단선", "전기"), ("D02", "절연 불량", "전기"), ("D03", "치수 불량", "기구"),
    ("D04", "소음/진동", "기구"), ("D05", "외관 스크래치", "외관"), ("D06", "엔코더 신호 이상", "전기"),
]
insert("qms.defect_code", ["defect_cd", "defect_nm", "category"], defect_codes)
for k in range(1, 901):
    it = R.choice(fg + [i for i in items if i[2] == "SFG"])
    e = R.choice(eqps)
    st_dt = datetime(2025, 1, 2, 8) + timedelta(hours=R.randint(0, 24 * 360))
    plan = R.choice([100, 200, 300, 500])
    status = "D" if st_dt < datetime(2025, 12, 5) else R.choice(["R", "P"])
    end = st_dt + timedelta(hours=R.randint(8, 72)) if status == "D" else None
    wo_no = f"WO25{k:06d}"
    wo.append((wo_no, it[0], e[0], plan, st_dt, end, status))
    if status == "P":
        continue
    remaining, seq = plan, 0
    while remaining > 0:
        seq += 1
        made = min(remaining, R.choice([60, 80, 100, 150]))
        ng = sum(1 for _ in range(made) if R.random() < eqp_quality[e[0]])
        prod.append((wo_no, seq, (st_dt + timedelta(hours=12 * (seq - 1))).date(), "D" if seq % 2 else "N", made - ng, ng))
        remaining -= made
        # QMS records only what inspection found; it misses ~15% of NG units (realistic mismatch)
        left = int(round(ng * R.uniform(0.8, 0.95)))
        while left > 0:
            dq = min(left, R.randint(1, 4))
            dc = R.choices([d[0] for d in defect_codes], [25, 15, 20, 15, 15, 10])[0]
            if e[0] == "2L3M2":
                dc = R.choice(["D01", "D01", "D02"])
            defects.append((wo_no, dc, dq, (st_dt + timedelta(days=1)).date()))
            left -= dq
insert("mes.wo", ["wo_no", "item_cd", "eqp_id", "plan_qty", "start_dt", "end_dt", "status"], wo)
insert("mes.prod_rslt", ["wo_no", "seq", "rslt_dt", "shift_cd", "good_qty", "ng_qty"], prod)
insert("qms.defect", ["wo_no", "defect_cd", "defect_qty", "insp_dt"], defects)

dts = []
for e in eqps:
    for _ in range(R.randint(20, 45) + (25 if e[0] == "2L3M2" else 0)):
        s = datetime(2025, 1, 2) + timedelta(minutes=R.randint(0, 360 * 24 * 60))
        reason = R.choices(["PM", "BRK", "CHG", "MAT"], [30, 25 if e[0] != "2L3M2" else 60, 30, 15])[0]
        dur = {"PM": (60, 240), "BRK": (30, 600), "CHG": (20, 90), "MAT": (30, 300)}[reason]
        dts.append((e[0], s, s + timedelta(minutes=R.randint(*dur)), reason))
insert("mes.dt_log", ["eqp_id", "dt_start", "dt_end", "dt_reason"], dts)

print("BEGIN;")
print("\n".join(out))
print("COMMIT;")
