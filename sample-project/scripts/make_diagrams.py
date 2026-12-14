"""Draw an Auto Ontology export as Mermaid diagrams (GitHub renders them inline).

  uv run --no-project --with pyyaml python scripts/make_diagrams.py \
      ontology/curated_v1.auto_ontology.yaml --labels ontology/labels_ko.yaml \
      --curation ontology/curation_v1.yaml --out docs/ontology-diagrams.md

Input is the native export (Settings > Import/Export, format "auto_ontology").
Works on any customer's export; --labels and --curation are optional.

Output:
  1. ERD of the source tables. Solid line = FK the database declares.
     Dotted line = relationship the database does NOT declare (found by the ontology).
  2. Ontology map: business terms grouped by schema, each link styled by how it was found.
  3. Term cards: business word -> Term -> table -> certified calculations.
"""

import argparse
import re
from collections import defaultdict

import yaml

SHORT = {"character varying": "varchar", "character": "char", "timestamp without time zone": "timestamp",
         "timestamp with time zone": "timestamptz", "double precision": "float8"}
# How each semantic FK was found -> (label, colour, dashed, colour name for the legend)
KIND = {
    "declared": ("DB 선언", "#6B7280", False, "회색 실선"),
    "inferred": ("자동 추론 (값으로 검증)", "#1F7A55", False, "초록 실선"),
    "human": ("사람 추가", "#C2410C", False, "주황 굵은 실선"),
    "review": ("검토 필요", "#B91C1C", True, "빨간 점선"),
}


def kind_of(fk: dict) -> str:
    m = fk.get("method")
    if m == "declared":
        return "declared"
    if m in ("value_confirmed", "value_match", "llm_pick", "meaning_judged"):
        return "inferred"
    if m is None:
        return "human"
    return "review"  # extension_key etc.: links that need a person to judge


def ident(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--labels", help="YAML: terms: {<Term name>: <Korean name>}")
    ap.add_argument("--curation", help="curation_v1.yaml, for certify_terms")
    ap.add_argument("--out", default="docs/ontology-diagrams.md")
    a = ap.parse_args()

    m = yaml.safe_load(open(a.export))
    ko = (yaml.safe_load(open(a.labels)) or {}).get("terms", {}) if a.labels else {}
    certified = set((yaml.safe_load(open(a.curation)) or {}).get("certify_terms", [])) if a.curation else set()

    tables, cols = {}, {}
    for db in m["data_layer"]["databases"]:
        for sc in db["schemas"]:
            for t in sc["tables"]:
                fq = f"{sc['name']}.{t['name']}"
                tables[t["id"]] = {"fq": fq, "schema": sc["name"], "name": t["name"], "pk": t.get("pk") or [],
                                   "cols": t["columns"]}
                for c in t["columns"]:
                    cols[c["id"]] = (t["id"], c["name"])

    s = m["semantic_layer"]
    terms = {t["id"]: t for t in s["terms"]}
    term_table = {tid: (t.get("represents") or [None])[0] for tid, t in terms.items()}
    attr = {}
    for t in s["terms"]:
        for ca in t.get("columns_attributes", []):
            attr[ca["id"]] = (t["id"], ca)

    edges = []  # (src_table_id, src_col, tgt_term_id, tgt_col, kind)
    for fk in s["semantic_fks"]:
        if fk.get("column_attribute_id") not in attr or fk.get("column_id") not in cols:
            continue
        stab, scol = cols[fk["column_id"]]
        tterm, ca = attr[fk["column_attribute_id"]]
        tcol = cols.get(ca.get("column_id"), (None, "?"))[1]
        edges.append((stab, scol, tterm, tcol, kind_of(fk)))
    fk_cols = {(e[0], e[1]) for e in edges}
    table_term = {v: k for k, v in term_table.items()}

    out = ["# 한빛정밀 데이터 구조와 온톨로지 다이어그램", "",
           f"원본: `{a.export}` (Auto Ontology 네이티브 export). `scripts/make_diagrams.py`로 생성했습니다.", ""]

    # 1. ERD
    n = {k: sum(1 for e in edges if e[4] == k) for k in KIND}
    out += ["## 1. 원천 DB 구조 (ERD)", "",
            f"실선은 DB가 선언한 FK({n['declared']}개), 점선은 DB에 선언되지 않았지만 실제로 쓰이는 관계"
            f"({len(edges) - n['declared']}개)입니다. 고객 DB의 스키마만 보면 점선이 보이지 않습니다.", "",
            "```mermaid", "erDiagram"]
    for tid, t in sorted(tables.items(), key=lambda x: x[1]["fq"]):
        out.append(f'  {ident(t["fq"])}["{t["fq"]}"] {{')
        for c in t["cols"]:
            keys = []
            if c["name"] in t["pk"]:
                keys.append("PK")
            if (tid, c["name"]) in fk_cols:
                keys.append("FK")
            typ = SHORT.get(c.get("type", ""), c.get("type", "text")).replace(" ", "_")
            out.append(f'    {typ} {c["name"]}' + (f' {",".join(keys)}' if keys else ""))
        out.append("  }")
    for stab, scol, tterm, tcol, k in edges:
        tgt = tables.get(term_table.get(tterm))
        if not tgt:
            continue
        line = "||--o{" if k == "declared" else "||..o{"
        label = scol if k == "declared" else f"{scol} ({KIND[k][0]})"
        out.append(f'  {ident(tgt["fq"])} {line} {ident(tables[stab]["fq"])} : "{label}"')
    out += ["```", ""]
    def fq(e):
        tgt = tables.get(term_table.get(e[2]), {}).get("fq", "?")
        return f"`{tables[e[0]]['fq']}.{e[1]}` → `{tgt}.{e[3]}`"
    out += ["**읽는 법**", "",
            f"- DB 스키마만 보면 테이블 {len(tables)}개 중 대부분이 따로 떨어져 있습니다. "
            f"실제 업무 흐름(수주 → 세금계산서 → 반품, 작업지시 → 생산 실적 → 불량)은 점선으로만 이어집니다."]
    for e in edges:
        if e[4] == "human":
            out.append(f"- {fq(e)}: 자동 추론이 놓쳐서 사람이 추가한 관계입니다.")
        elif e[4] == "review":
            out.append(f"- {fq(e)}: 자동으로 만들어졌지만 의미가 맞는지 사람이 확인해야 하는 관계입니다.")
    out.append("")

    # 2. Ontology map
    def tlabel(tid: str) -> str:
        t = terms[tid]
        tb = tables.get(term_table.get(tid), {}).get("fq", "")
        name = ko.get(t["name"], t["name"])
        mark = " ✓" if t["name"] in certified else ""
        sub = t["name"] if name != t["name"] else ""
        return f'"<b>{name}{mark}</b><br/>{sub}<br/><i>{tb}</i>"'.replace("<br/><br/>", "<br/>")

    groups = {"mst": "기준정보 (mst)", "erp": "영업·재무 ERP (erp)", "mes": "생산 MES (mes)", "qms": "품질 QMS (qms)"}
    by_schema = defaultdict(list)
    for tid in terms:
        by_schema[tables.get(term_table.get(tid), {}).get("schema", "?")].append(tid)
    nid = {tid: f"T{i}" for i, tid in enumerate(terms)}
    out += ["## 2. Auto Ontology가 만든 온톨로지", "",
            "상자 하나가 업무 개념(Term) 하나입니다. 선 색은 그 연결이 어떻게 생겼는지를 뜻합니다. "
            "✓는 사람이 인증한 Term, 둥근 상자는 인증된 계산식(SQL attribute)입니다.", "",
            "| 선 | 뜻 | 개수 |", "| --- | --- | --- |"]
    for k, (lab, _c, _d, cname) in KIND.items():
        out.append(f"| {cname} | {lab} | {n[k]} |")
    out += ["", "```mermaid", "flowchart TB"]
    for sc, title in groups.items():
        if sc not in by_schema:
            continue
        out.append(f'  subgraph {sc}["{title}"]')
        out.append('    direction LR')
        for tid in sorted(by_schema[sc], key=lambda x: terms[x]["name"]):
            out.append(f"    {nid[tid]}[{tlabel(tid)}]")
        out.append("  end")
    styles, i = [], 0
    for stab, scol, tterm, tcol, k in edges:
        src = table_term.get(stab)
        if not src:
            continue
        arrow = "-.->" if KIND[k][2] else "-->"
        out.append(f'  {nid[src]} {arrow}|"{scol}"| {nid[tterm]}')
        styles.append(f"  linkStyle {i} stroke:{KIND[k][1]},stroke-width:{3 if k in ('human', 'review') else 2}px")
        i += 1
    for j, sa in enumerate(s.get("sql_attributes", {}).get("manual", [])):
        if sa.get("term_id") not in nid:
            continue
        out.append(f'  M{j}(["계산식: {sa["name"].split(" (")[0]}"]) -.- {nid[sa["term_id"]]}')
        out.append(f"  style M{j} fill:#E8F5EE,stroke:#1F7A55")
        styles.append(f"  linkStyle {i} stroke:#9CA3AF,stroke-width:1px")
        i += 1
    out += styles + ["```", "",
            "**읽는 법**", "",
            "- 에이전트는 질문 속 단어(예: “매출”)를 이 지도의 상자에 연결하고, 선을 따라 조인 경로를 정합니다.",
            "- 계산식 상자는 사람이 인증한 공식 정의입니다. 이 상자가 없는 지표는 에이전트가 매번 스스로 해석합니다.",
            "- ✓가 없는 상자는 아직 사람이 검토하지 않은 자동 초안입니다.", ""]

    # 3. Term cards
    calcs = defaultdict(list)
    for sa in s.get("sql_attributes", {}).get("manual", []):
        calcs[sa.get("term_id")].append(sa["name"])
    out += ["## 3. 용어 카드", "",
            "에이전트가 질문 속 단어를 어디로 연결하는지 한 줄로 본 표입니다.", "",
            "| 업무 용어 | Term | 원천 테이블 | 컬럼 수 | 연결된 개념 | 인증된 계산식 |", "| --- | --- | --- | --- | --- | --- |"]
    for sc in groups:
        for tid in sorted(by_schema.get(sc, []), key=lambda x: terms[x]["name"]):
            t = terms[tid]
            tb = tables.get(term_table.get(tid), {}).get("fq", "")
            linked = sorted({ko.get(terms[e[2]]["name"], terms[e[2]]["name"])
                             for e in edges if table_term.get(e[0]) == tid})
            out.append(f"| {ko.get(t['name'], t['name'])}{' ✓' if t['name'] in certified else ''} | {t['name']} | "
                       f"`{tb}` | {len(t.get('columns_attributes', []))} | {', '.join(linked) or '—'} | "
                       f"{', '.join(calcs.get(tid, [])) or '—'} |")
    out.append("")
    open(a.out, "w").write("\n".join(out))
    print(f"wrote {a.out}: {len(tables)} tables, {len(terms)} terms, {len(edges)} links {n}")


if __name__ == "__main__":
    main()
