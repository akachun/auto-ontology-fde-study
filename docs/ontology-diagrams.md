# 한빛정밀 데이터 구조와 온톨로지 다이어그램

원본: `ontology/curated_v1.auto_ontology.yaml` (Auto Ontology 네이티브 export). `scripts/make_diagrams.py`로 생성했습니다.

## 1. 원천 DB 구조 (ERD)

실선은 DB가 선언한 FK(5개), 점선은 DB에 선언되지 않았지만 실제로 쓰이는 관계(13개)입니다. 고객 DB의 스키마만 보면 점선이 보이지 않습니다.

```mermaid
erDiagram
  erp_inv_d["erp.inv_d"] {
    varchar inv_no PK,FK
    smallint line_no PK
    varchar item_cd FK
    integer qty
    numeric amt
    numeric vat_amt
  }
  erp_inv_h["erp.inv_h"] {
    varchar inv_no PK
    varchar so_no FK
    varchar cust_cd FK
    date inv_dt
  }
  erp_rtn["erp.rtn"] {
    varchar rtn_no PK
    varchar inv_no FK
    varchar item_cd FK
    integer rtn_qty
    numeric rtn_amt
    date rtn_dt
    varchar reason_cd
  }
  erp_so_d["erp.so_d"] {
    varchar so_no PK,FK
    smallint line_no PK
    varchar item_cd FK
    integer qty
    numeric unit_prc
    numeric disc_rt
  }
  erp_so_h["erp.so_h"] {
    varchar so_no PK
    varchar cust_cd FK
    date so_dt
    char status
    char cur
  }
  erp_so_h_2023["erp.so_h_2023"] {
    varchar so_no PK,FK
    varchar cust_cd FK
    date so_dt
    char status
    char cur
  }
  mes_dt_log["mes.dt_log"] {
    integer dt_id PK
    varchar eqp_id FK
    timestamp dt_start
    timestamp dt_end
    varchar dt_reason
  }
  mes_eqp["mes.eqp"] {
    varchar eqp_id PK
    varchar eqp_nm
    varchar line_cd
    varchar plant_cd
  }
  mes_prod_rslt["mes.prod_rslt"] {
    varchar wo_no PK,FK
    smallint seq PK
    date rslt_dt
    char shift_cd
    integer good_qty
    integer ng_qty
  }
  mes_wo["mes.wo"] {
    varchar wo_no PK
    varchar item_cd FK
    varchar eqp_id FK
    integer plan_qty
    timestamp start_dt
    timestamp end_dt
    char status
  }
  mst_cust_m["mst.cust_m"] {
    varchar cust_cd PK
    varchar cust_nm
    varchar rgn_cd FK
    varchar cust_grp
    date reg_dt
    char active_yn
  }
  mst_item_m["mst.item_m"] {
    varchar item_cd PK
    varchar item_nm
    varchar item_type
    varchar uom
    numeric std_cost
  }
  mst_rgn["mst.rgn"] {
    varchar rgn_cd PK
    varchar rgn_nm
    char cntry_cd
  }
  qms_defect["qms.defect"] {
    integer defect_id PK
    varchar wo_no FK
    varchar defect_cd FK
    integer defect_qty
    date insp_dt
  }
  qms_defect_code["qms.defect_code"] {
    varchar defect_cd PK
    varchar defect_nm
    varchar category
  }
  mes_wo ||..o{ qms_defect : "wo_no (자동 추론 (값으로 검증))"
  mes_eqp ||--o{ mes_wo : "eqp_id"
  erp_inv_h ||..o{ erp_rtn : "inv_no (자동 추론 (값으로 검증))"
  erp_so_h ||--o{ erp_so_d : "so_no"
  mst_cust_m ||..o{ erp_so_h_2023 : "cust_cd (자동 추론 (값으로 검증))"
  mst_rgn ||--o{ mst_cust_m : "rgn_cd"
  mst_item_m ||..o{ erp_rtn : "item_cd (자동 추론 (값으로 검증))"
  mst_cust_m ||..o{ erp_so_h : "cust_cd (자동 추론 (값으로 검증))"
  mes_eqp ||..o{ mes_dt_log : "eqp_id (자동 추론 (값으로 검증))"
  erp_so_h ||..o{ erp_so_h_2023 : "so_no (검토 필요)"
  mst_item_m ||..o{ mes_wo : "item_cd (자동 추론 (값으로 검증))"
  qms_defect_code ||--o{ qms_defect : "defect_cd"
  mst_cust_m ||..o{ erp_inv_h : "cust_cd (자동 추론 (값으로 검증))"
  mst_item_m ||..o{ erp_so_d : "item_cd (자동 추론 (값으로 검증))"
  mst_item_m ||..o{ erp_inv_d : "item_cd (자동 추론 (값으로 검증))"
  erp_inv_h ||--o{ erp_inv_d : "inv_no"
  mes_wo ||..o{ mes_prod_rslt : "wo_no (사람 추가)"
  erp_so_h ||..o{ erp_inv_h : "so_no (사람 추가)"
```

**읽는 법**

- DB 스키마만 보면 테이블 15개 중 대부분이 따로 떨어져 있습니다. 실제 업무 흐름(수주 → 세금계산서 → 반품, 작업지시 → 생산 실적 → 불량)은 점선으로만 이어집니다.
- `erp.so_h_2023.so_no` → `erp.so_h.so_no`: 자동으로 만들어졌지만 의미가 맞는지 사람이 확인해야 하는 관계입니다.
- `mes.prod_rslt.wo_no` → `mes.wo.wo_no`: 자동 추론이 놓쳐서 사람이 추가한 관계입니다.
- `erp.inv_h.so_no` → `erp.so_h.so_no`: 자동 추론이 놓쳐서 사람이 추가한 관계입니다.

## 2. Auto Ontology가 만든 온톨로지

상자 하나가 업무 개념(Term) 하나입니다. 선 색은 그 연결이 어떻게 생겼는지를 뜻합니다. ✓는 사람이 인증한 Term, 둥근 상자는 인증된 계산식(SQL attribute)입니다.

| 선 | 뜻 | 개수 |
| --- | --- | --- |
| 회색 실선 | DB 선언 | 5 |
| 초록 실선 | 자동 추론 (값으로 검증) | 10 |
| 주황 굵은 실선 | 사람 추가 | 2 |
| 빨간 점선 | 검토 필요 | 1 |

```mermaid
flowchart TB
  subgraph mst["기준정보 (mst)"]
    direction LR
    T0["<b>고객 ✓</b><br/>Customer<br/><i>mst.cust_m</i>"]
    T7["<b>품목</b><br/>Item<br/><i>mst.item_m</i>"]
    T9["<b>지역</b><br/>Region<br/><i>mst.rgn</i>"]
  end
  subgraph erp["영업·재무 ERP (erp)"]
    direction LR
    T5["<b>세금계산서 ✓</b><br/>Invoice<br/><i>erp.inv_h</i>"]
    T6["<b>세금계산서 라인 ✓</b><br/>Invoice Line<br/><i>erp.inv_d</i>"]
    T10["<b>반품 ✓</b><br/>Return Transaction<br/><i>erp.rtn</i>"]
    T11["<b>수주 ✓</b><br/>Sales Order<br/><i>erp.so_h</i>"]
    T12["<b>수주 (2023 보관본)</b><br/>Sales Order (hanbit_mfg.erp.so_h_2023)<br/><i>erp.so_h_2023</i>"]
    T13["<b>수주 라인 ✓</b><br/>Sales Order Line<br/><i>erp.so_d</i>"]
  end
  subgraph mes["생산 MES (mes)"]
    direction LR
    T3["<b>설비 정지기록 ✓</b><br/>Downtime Log<br/><i>mes.dt_log</i>"]
    T4["<b>설비 ✓</b><br/>Equipment<br/><i>mes.eqp</i>"]
    T8["<b>생산 실적 ✓</b><br/>Production Result<br/><i>mes.prod_rslt</i>"]
    T14["<b>작업지시 ✓</b><br/>Work Order<br/><i>mes.wo</i>"]
  end
  subgraph qms["품질 QMS (qms)"]
    direction LR
    T1["<b>불량 검사기록</b><br/>Defect<br/><i>qms.defect</i>"]
    T2["<b>불량 코드</b><br/>Defect Code<br/><i>qms.defect_code</i>"]
  end
  T1 -->|"wo_no"| T14
  T14 -->|"eqp_id"| T4
  T10 -->|"inv_no"| T5
  T13 -->|"so_no"| T11
  T12 -->|"cust_cd"| T0
  T0 -->|"rgn_cd"| T9
  T10 -->|"item_cd"| T7
  T11 -->|"cust_cd"| T0
  T3 -->|"eqp_id"| T4
  T12 -.->|"so_no"| T11
  T14 -->|"item_cd"| T7
  T1 -->|"defect_cd"| T2
  T5 -->|"cust_cd"| T0
  T13 -->|"item_cd"| T7
  T6 -->|"item_cd"| T7
  T6 -->|"inv_no"| T5
  T8 -->|"wo_no"| T14
  T5 -->|"so_no"| T11
  M0(["계산식: 고장 정지시간"]) -.- T3
  style M0 fill:#E8F5EE,stroke:#1F7A55
  M1(["계산식: 수주금액"]) -.- T13
  style M1 fill:#E8F5EE,stroke:#1F7A55
  M2(["계산식: 공정 불량률"]) -.- T8
  style M2 fill:#E8F5EE,stroke:#1F7A55
  M3(["계산식: 반품금액"]) -.- T10
  style M3 fill:#E8F5EE,stroke:#1F7A55
  M4(["계산식: 매출"]) -.- T6
  style M4 fill:#E8F5EE,stroke:#1F7A55
  linkStyle 0 stroke:#1F7A55,stroke-width:2px
  linkStyle 1 stroke:#6B7280,stroke-width:2px
  linkStyle 2 stroke:#1F7A55,stroke-width:2px
  linkStyle 3 stroke:#6B7280,stroke-width:2px
  linkStyle 4 stroke:#1F7A55,stroke-width:2px
  linkStyle 5 stroke:#6B7280,stroke-width:2px
  linkStyle 6 stroke:#1F7A55,stroke-width:2px
  linkStyle 7 stroke:#1F7A55,stroke-width:2px
  linkStyle 8 stroke:#1F7A55,stroke-width:2px
  linkStyle 9 stroke:#B91C1C,stroke-width:3px
  linkStyle 10 stroke:#1F7A55,stroke-width:2px
  linkStyle 11 stroke:#6B7280,stroke-width:2px
  linkStyle 12 stroke:#1F7A55,stroke-width:2px
  linkStyle 13 stroke:#1F7A55,stroke-width:2px
  linkStyle 14 stroke:#1F7A55,stroke-width:2px
  linkStyle 15 stroke:#6B7280,stroke-width:2px
  linkStyle 16 stroke:#C2410C,stroke-width:3px
  linkStyle 17 stroke:#C2410C,stroke-width:3px
  linkStyle 18 stroke:#9CA3AF,stroke-width:1px
  linkStyle 19 stroke:#9CA3AF,stroke-width:1px
  linkStyle 20 stroke:#9CA3AF,stroke-width:1px
  linkStyle 21 stroke:#9CA3AF,stroke-width:1px
  linkStyle 22 stroke:#9CA3AF,stroke-width:1px
```

**읽는 법**

- 에이전트는 질문 속 단어(예: “매출”)를 이 지도의 상자에 연결하고, 선을 따라 조인 경로를 정합니다.
- 계산식 상자는 사람이 인증한 공식 정의입니다. 이 상자가 없는 지표는 에이전트가 매번 스스로 해석합니다.
- ✓가 없는 상자는 아직 사람이 검토하지 않은 자동 초안입니다.

## 3. 용어 카드

에이전트가 질문 속 단어를 어디로 연결하는지 한 줄로 본 표입니다.

| 업무 용어 | Term | 원천 테이블 | 컬럼 수 | 연결된 개념 | 인증된 계산식 |
| --- | --- | --- | --- | --- | --- |
| 고객 ✓ | Customer | `mst.cust_m` | 5 | 지역 | — |
| 품목 | Item | `mst.item_m` | 5 | — | — |
| 지역 | Region | `mst.rgn` | 3 | — | — |
| 세금계산서 ✓ | Invoice | `erp.inv_h` | 3 | 고객, 수주 | — |
| 세금계산서 라인 ✓ | Invoice Line | `erp.inv_d` | 4 | 세금계산서, 품목 | 매출 (Revenue) |
| 반품 ✓ | Return Transaction | `erp.rtn` | 5 | 세금계산서, 품목 | 반품금액 (Return Amount) |
| 수주 ✓ | Sales Order | `erp.so_h` | 4 | 고객 | — |
| 수주 (2023 보관본) | Sales Order (hanbit_mfg.erp.so_h_2023) | `erp.so_h_2023` | 3 | 고객, 수주 | — |
| 수주 라인 ✓ | Sales Order Line | `erp.so_d` | 4 | 수주, 품목 | 수주금액 (Order Amount) |
| 설비 정지기록 ✓ | Downtime Log | `mes.dt_log` | 4 | 설비 | 고장 정지시간 (Breakdown Hours) |
| 설비 ✓ | Equipment | `mes.eqp` | 4 | — | — |
| 생산 실적 ✓ | Production Result | `mes.prod_rslt` | 6 | 작업지시 | 공정 불량률 (Process Defect Rate) |
| 작업지시 ✓ | Work Order | `mes.wo` | 5 | 설비, 품목 | — |
| 불량 검사기록 | Defect | `qms.defect` | 3 | 불량 코드, 작업지시 | — |
| 불량 코드 | Defect Code | `qms.defect_code` | 3 | — | — |
