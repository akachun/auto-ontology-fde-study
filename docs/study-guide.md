# NVIDIA Auto Ontology 스터디 가이드 (FDE용)

2026-12-14 기준

## 한눈에 보기

NVIDIA Auto Ontology는 고객사 DB의 스키마·메타데이터·쿼리 이력을 읽어 **온톨로지 초안을 자동 생성**하고, 그 온톨로지를 근거로 **에이전트가 검증된 SQL로 답하게 하는** 오픈소스(Apache-2.0) 라이브러리입니다. FDE 관점에서는 "고객 데이터 온보딩 → 비즈니스 용어 정의 → 에이전트 연결"의 첫 2\~3주 작업을 며칠로 줄이는 도구로 보는 것이 정확합니다.

- **자동으로 해주는 것:** 테이블·컬럼 설명, 비즈니스 용어(Term)와 동의어, 선언되지 않은 FK 추론(데이터로 검증), 쿼리 이력 기반 계산식(SQL attribute) 제안, pgvector 임베딩.
- **사람이 해야 하는 것:** "매출이 무엇인가" 같은 비즈니스 정의 확정, 인증(Certify), 골든 질문셋 기반 평가. README도 "Auto는 첫 초안까지"라고 못박고 있습니다.
- **노출 방식:** 웹 UI(Chat·그래프 탐색), REST API, MCP 서버(읽기 전용), Agent Skills 3종. Claude/Cursor 같은 에이전트에 MCP로 바로 붙일 수 있습니다.
- **이식성:** Apache Ossie(구 OSI) YAML로 import/export — dbt, Databricks, Snowflake 등의 시맨틱 모델과 교환 가능.
- **실습 결과 요약:** 가상 제조사 "한빛정밀" DB(15개 테이블, FK 일부 미선언)로 로컬에서 직접 구축·검증했습니다. 결과는 아래 *실습* 섹션에 있습니다.

**우리 팀의 결론(초안):** 정형 데이터 기반 "Talk-to-your-data" PoC의 기본 도구로 바로 쓸 만합니다. 다만 운영형 액션(쓰기), 다중 테이블 Term, 비정형 데이터는 아직 범위 밖이라 Palantir식 운영 온톨로지를 대체하지는 않습니다.

**실습 결과:** 샘플 DB(테이블 15개)에서 자동 초안만으로 골든 질문 10개 중 8개를 맞혔고, 사람이 업무 정의를 넣은 뒤 3회 평균 9.0점이 됐습니다. 틀린 숫자는 모두 사라졌고, 남은 실패는 에이전트가 답을 만들지 못하고 멈춘 경우입니다. 모델 비용은 전체 실습에 약 $0.63이었습니다(아래 "실습" 섹션).

## 온톨로지 기본 지식

온톨로지는 "사람들이 묻는 개념"과 "그 개념이 실제로 저장된 데이터" 사이의 공유되고 관리되는 지도입니다. 데이터 사전이 "컬럼이 무엇인가"를 말한다면, 온톨로지는 "이 비즈니스 개념은 무엇이고, 무엇과 연결되며, 어떻게 계산하는가"를 말합니다.

### 핵심 용어

| 용어 | 뜻 | 제조사 예시 |
| --- | --- | --- |
| 개념(Class/Concept/Entity) | 비즈니스가 다루는 '것'의 유형 | 고객, 주문, 설비, 작업지시 |
| 인스턴스(Individual/Object) | 개념의 실제 한 건 | 고객 C0001 대성모터스 |
| 속성(Property/Attribute) | 개념이 갖는 값 | 고객그룹, 등록일 |
| 관계(Relation/Link) | 개념 간 연결, 방향과 다중성 포함 | 주문 N:1 고객, 작업지시 N:1 설비 |
| 측정값(Metric/Measure) | 재사용되는 계산식, grain과 단위 포함 | 매출 = 세금계산서 공급가액 합 |
| 매핑(Mapping) | 개념·속성을 물리 테이블·컬럼에 연결 | 고객 → mst.cust\_m |
| 계보(Lineage) | 값이 어디서 왔는지 | 매출 → erp.inv\_d.amt |
| 인증(Certification) | 전문가가 검토·승인했다는 표시 | 재무팀이 매출 정의 승인 |
| 택소노미(Taxonomy) | 상하위 분류 체계 (온톨로지의 일부) | 품목 → 완제품/반제품/원자재 |

### 비슷한 개념과의 차이

| 구분 | 무엇을 담나 | 대표 기술 | 강점 | 약점 |
| --- | --- | --- | --- | --- |
| 데이터 카탈로그 | 테이블·컬럼 메타데이터, 소유자, 태그 | DataHub, Unity Catalog | 자산 검색과 거버넌스 | 비즈니스 의미·계산식이 약함 |
| 시맨틱 레이어 | 지표·차원·조인 정의 | dbt MetricFlow, Cube, LookML | BI 지표 일관성 | 사전에 정의한 지표만 답함 |
| 형식 온톨로지 | 클래스·관계·공리, 추론 규칙 | RDF/OWL, SPARQL | 표준·추론·연합 | 구축 비용이 높고 SQL 세계와 거리 |
| 지식 그래프 | 엔티티와 관계의 인스턴스 그래프 | Neo4j, GraphRAG | 다단계 관계 탐색 | 스키마·지표 정의가 따로 필요 |
| 운영 온톨로지 | 객체·링크 + 액션(쓰기)·함수 | Palantir Foundry Ontology | 의사결정을 시스템에 반영 | 플랫폼 종속, 고비용 |
| Auto Ontology | 용어·매핑·관계·계산식·계보·인증 | Postgres+pgvector, MCP, Ossie | 자동 초안 + 에이전트 근거 제공 | 읽기 전용, 정형 데이터 중심 |

### 에이전트 시대에 온톨로지가 다시 중요해진 이유

- LLM은 SQL 문법은 잘 쓰지만 **"우리 회사에서 매출이 무엇인지"는 모릅니다.** 틀린 숫자를 빠르게 내는 것은 가치가 없습니다.
- 테이블 수백 개의 스키마 전체를 프롬프트에 넣을 수 없습니다. 질문에 맞는 개념·조인만 검색해 주는 계층이 필요합니다.
- 여러 시스템(ERP·MES·QMS)이 같은 단어를 다르게 씁니다. 정의를 한 곳에서 관리해야 사람·에이전트·대시보드가 같은 답을 냅니다.

### 좋은 온톨로지를 판단하는 기준

1. **질문 계약(Question contract):** 실제 사용자가 묻는 질문과 전문가가 검증한 정답 SQL이 먼저 있습니다.
2. **관계 계약:** 방향, 1:N/N:M 다중성, NULL·중복 키, fan-out 위험이 기록됩니다.
3. **측정값 계약:** 식, grain, 단위, 가산성(합쳐도 되는 차원), 분모·필터, 기간 기준이 기록됩니다. 비율의 평균은 평균의 비율이 아닙니다.
4. **측정 가능한 효과:** 같은 에이전트에 온톨로지가 있을 때와 없을 때의 정확도, 툴 호출 수, 토큰을 비교합니다.

## Auto Ontology의 구성

Auto Ontology의 온톨로지는 엄밀한 OWL이 아니라 **에이전트가 SQL을 정확히 쓰는 데 필요한 6가지 질문에 답하는 실용적 시맨틱 그래프**입니다. 내부 용어로는 Term(용어) = 테이블 1개, Column attribute = 컬럼, SQL attribute = 계산식입니다.

| 질문 | 요소 | Auto Ontology에서의 구현 |
| --- | --- | --- |
| 무엇을 뜻하나? | Concept | Term: 이름, 설명, 동의어 (예: Customer, Invoice Line) |
| 어디에 있나? | Mapping | Column attribute가 Term을 테이블·컬럼에 연결 |
| 무엇과 연결되나? | Relationship | 선언된 FK + 데이터로 확인된 추론 FK(semantic FK), 브리지 테이블 |
| 어떻게 계산하나? | Metric | SQL attribute: 검토된 SQL을 Term 아래 저장해 재사용 |
| 어디서 왔나? | Lineage | 모든 Term·속성이 원천 테이블·컬럼을 가리키고, 모든 답변이 SQL을 함께 반환 |
| 써도 되나? | Certification | 전문가가 이름·설명·속성을 인증. 단, 인증이 검색 순위를 바꾸지는 않음 |

### 서비스 구성

| 컴포넌트 | 기술 | 역할 | 포트 |
| --- | --- | --- | --- |
| Frontend | Next.js, Better Auth, Prisma | 웹 UI(Chat, 카탈로그, 그래프), 인증·RBAC, 공개 API 게이트웨이 | 3000 |
| Backend | FastAPI, LangChain | Text-to-SQL ReAct 에이전트, 카탈로그·온톨로지 API | 3001 |
| Ingestion service | FastAPI | 카탈로그 수집, 시맨틱 컴파일 | 3002 |
| MCP server | FastMCP | 읽기 전용 에이전트 도구 9개 | 3003 |
| 저장소 | PostgreSQL 17 + pgvector | 카탈로그, 온톨로지, 임베딩(2048차원 halfvec) | 5432 |
| 모델 | NVIDIA NIM 또는 OpenAI 호환 | REASONING, NON\_REASONING, EMBED, RERANK 4개 역할 | — |

- **소스 커넥터 12종:** PostgreSQL, MySQL, Oracle, Databricks, Snowflake, ClickHouse, Trino, BigQuery, Kyuubi, HeavyDB, Microsoft Fabric, DuckDB, SQLite.
- **MCP 도구:** `check_readiness`, `search_terms`, `get_term`, `get_term_columns`, `get_term_sql_attributes`, `get_sql_attribute`, `describe_table`, `check_answerable`, `ask_question`. 쓰기는 REST API로만 가능합니다.
- **Agent Skills:** `nvidia-ontology-setup`(설치·연결), `nvidia-ontology-management`(모델링·인증·배포), `nvidia-ontology-query`(질의·검증). Claude Code 같은 코딩 에이전트에 붙여 운영 절차를 가르칩니다.
- **선택 기능:** PII 탐지(기본 off), KumoRFM 예측(`predict`, 기본 off), HashiCorp Vault 자격증명 저장, Helm 차트 배포.

## 동작 원리

생성 단계는 LLM이 초안을 쓰고 SQL로 검증하며, 답변 단계는 LLM이 도구를 골라 쓰되 SQL 검사를 통과한 답만 내보냅니다.

> 다이어그램: 생성 파이프라인과 답변 루프 (원본: NVIDIA/auto-ontology `docs/architecture.md`)

- **추론 FK는 데이터로 확인합니다.** 임베딩 + LLM이 후보를 고르고, 두 컬럼의 값 분포를 비교한 뒤 실제 조인이 행을 반환할 때만 저장합니다(`semantic_fk_validation_enabled`).
- **컴파일은 증분입니다.** Term이 없는 테이블만 다시 처리하므로 사람이 수정한 내용은 덮어쓰지 않습니다. 다만 조인의 기본 FK 선택은 매번 다시 고릅니다.
- **답변 루프에는 별도의 SQL 심판 모델이 없습니다.** 대신 `run_sql`·`submit`이 카탈로그에 없는 테이블·컬럼, `retrieve`가 보여주지 않은 테이블, 조인 fan-out, 빈 결과를 결정적으로 거릅니다.
- **답할 수 없으면 거절합니다.** 툴 예산(24회, SQL 10회)을 다 쓰면 "이 데이터로는 답할 수 없음"으로 끝납니다. MCP 클라이언트는 `check_answerable`로 미리 커버리지를 확인해 되물을 수 있습니다.
- **LLM을 부르는 단계와 아닌 단계:** 생성에서는 샘플링·프로파일링·term family 그룹핑이 결정적(SQL/규칙)이고, 답변에서는 `retrieve`도 임베딩 + SQL만 씁니다.

## 외부 리서치와 생태계

외부 근거는 "시맨틱 레이어/온톨로지가 다중 테이블 질문의 정확도를 의미 있게 올린다"는 방향으로 일치합니다. 다만 크기는 벤치마크마다 크게 다르고, 상당수가 벤더 자체 측정입니다.

### 발표와 주장

- 2026년 11월 Apache-2.0로 공개되었고, 기본 모델은 Nemotron(NVIDIA NIM)이며 OpenAI 호환 엔드포인트를 받습니다 ([MarkTechPost 기사](https://www.marktechpost.com/2026/11/01/nvidia-auto-ontology-open-source-semantic-layer-ai-agents/), 검색 요약 기준·본문은 403으로 미확인).
- README는 [BIRD-Interact](https://bird-interact.github.io/)와 [BEAVER](https://beaverbench.github.io/) 리더보드 1위를 배지로 표시합니다. 리더보드 페이지에서 점수는 직접 확인하지 못했습니다.
- "온톨로지 생성 90% 단축" 같은 수치는 자체 보고입니다. 고객에게는 인용하지 말고 우리 평가 결과로 말해야 합니다.

### 벤치마크가 측정하는 것

| 벤치마크 | 내용 | FDE에게의 의미 |
| --- | --- | --- |
| [BEAVER](https://beaverbench.github.io/) | 실제 기업 데이터 웨어하우스, 19개 도메인 812개 테이블, 9,128개 쿼리 | 고객사처럼 지저분한 대규모 DB에서의 정확도 |
| [BIRD-Interact](https://bird-interact.github.io/) | 사용자 시뮬레이터와 대화하며 모호한 질문을 풀어가는 인터랙티브 text-to-SQL (ICLR 2026). 최고 추론 모델도 약 16\~24%만 해결 | 현업 사용자의 모호한 요청 대응력 |
| [auto-ontology-eval](https://github.com/NVIDIA/auto-ontology-eval) | 같은 모델로 스키마만 주는 control vs 온톨로지 treatment 비교, LLM 심판 없이 실행 정확도 채점 | 고객 데이터로 "온톨로지 효과(lift)"를 숫자로 제시하는 도구 |

### 관련 연구

- **dbt Labs (2026.4, 벤더 측정):** 보험 데이터셋에서 시맨틱 레이어 경유 정확도가 text-to-SQL보다 높았고(예: 90.0% → 98.2%), 엔티티 홉이 많은 질문은 시맨틱 레이어가 커버하지 못했습니다 ([dbt 블로그](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026)).
- **독립 논문 (arXiv 2604.25149):** 시맨틱 레이어 문서를 주면 3개 프런티어 모델 모두 +17\~23%p 개선. 절대 정확도는 45\~50% → 68% 수준 ([arXiv](https://arxiv.org/abs/2604.25149)).
- **Sequeda & Allemang (2024):** 지식 그래프/온톨로지로 질의 정확도 16% → 54%, 온톨로지 기반 검사·수리를 더해 72% ([arXiv 2405.11706](https://arxiv.org/abs/2405.11706)). Auto Ontology의 "카탈로그 검증 + 거절" 설계와 같은 계열입니다.

### Apache Ossie: 시맨틱 모델 교환 표준

[Apache Ossie](https://ossie.apache.org/)(구 Open Semantic Interchange)는 지표·차원·조인을 YAML로 교환하는 벤더 중립 스펙입니다. 2026년 7월 Apache Incubator에 들어갔고 Snowflake, Databricks, dbt Labs, Salesforce 등 50개 이상 조직이 참여합니다 ([발표](https://ossie.apache.org/updates/ossie-enters-apache-incubator/)). 스펙 버전은 0.3.0.dev0(초안)입니다.

| Ossie | Auto Ontology |
| --- | --- |
| dataset | 테이블 1개를 나타내는 Term |
| field (컬럼 1개) | Column attribute |
| 계산 field | SQL attribute |
| metric | Custom analysis |
| relationship | 조인·FK (N 쪽에서) |

변환기는 [apache/ossie-converters/nvidia](https://github.com/apache/ossie-converters/tree/main/nvidia)에 있고 오프라인으로 동작합니다. Export 시 `ai_context`, 동의어, 차원 정보는 빠지고, OneToMany는 ManyToOne으로 뒤집혀 돌아오므로 양방향 라운드트립은 검증이 필요합니다.

### Palantir Ontology와의 비교

FDE라는 직무와 온톨로지를 대중화한 것은 Palantir입니다. Palantir Ontology는 객체·속성·링크의 시맨틱 층과 액션·함수의 키네틱(실행) 층을 함께 갖습니다 ([Palantir 문서](https://palantir.com/docs/foundry/architecture-center/ontology-system/)). Auto Ontology는 이 중 **시맨틱 층의 초안 생성과 에이전트 근거 제공**에 집중하고, 액션(쓰기)은 없습니다.

| 항목 | Palantir Foundry Ontology | NVIDIA Auto Ontology |
| --- | --- | --- |
| 목적 | 운영 의사결정과 실행 | 에이전트 분석 정확도 |
| 구축 방식 | FDE가 모델링·파이프라인 구축 | 메타데이터에서 자동 초안 + 전문가 인증 |
| 쓰기 | Action으로 외부 시스템 변경 | 없음 (MCP 읽기 전용) |
| 라이선스 | 상용 플랫폼 | Apache-2.0, 자체 호스팅 |
| 데이터 이동 | Foundry로 적재 | 소스 DB에 직접 쿼리 |

## FDE 업무에서의 활용

가장 효과가 큰 지점은 **고객 데이터 온보딩 첫 2\~3주**입니다. 스키마를 읽고, 현업 인터뷰로 용어를 정리하고, 조인 경로를 찾던 작업을 자동 초안 + 검토로 바꿀 수 있습니다.

### 활용 수준

| 수준 | 하는 일 | 산출물 | 필요 역량 |
| --- | --- | --- | --- |
| L1 데모 | 고객 샘플 DB로 Chat 데모, 그래프 탐색 | 30분 데모, "이 DB에는 이런 개념이 있다" 지도 | Docker, .env 설정 |
| L2 PoC | 실제 DB 1\~2개 연결, 골든 질문 20\~50개로 lift 측정 | 정확도 비교표(온톨로지 유/무), 인증된 핵심 용어 | SQL, 도메인 인터뷰, auto-ontology-eval |
| L3 에이전트 통합 | MCP로 고객 에이전트(Claude, Cursor, 사내 봇)에 연결 | `check_answerable` → `ask_question` 흐름, 거절 시나리오 | MCP, 권한 설계(RBAC·API 토큰) |
| L4 운영 | Helm 배포, SSO, Vault, 정기 재컴파일, Ossie로 dbt/Databricks와 동기화 | 거버넌스 프로세스(누가 정의를 인증하나) | K8s, 데이터 거버넌스 |

### 프로젝트 플레이북

1. **질문 계약부터 받는다.** 현업이 실제로 묻는 질문 20\~50개와, 담당자가 검증한 정답 SQL을 먼저 확보합니다. 없으면 같이 만듭니다.
2. **소스 연결과 범위 설정.** 읽기 전용 계정으로 연결하고, 스키마 범위를 질문에 필요한 영역으로 좁힙니다. PII 탐지를 켤지 결정합니다.
3. **컴파일하고 초안을 읽는다.** 그래프 화면에서 Term 이름·설명, 추론 FK, SQL attribute를 훑고 틀린 것을 표시합니다.
4. **정의가 갈리는 지점을 찾는다.** 매출(수주/청구/순매출), 불량률(MES/QMS)처럼 시스템마다 다른 정의를 현업과 확정해 SQL attribute로 등록하고 Certify 합니다.
5. **lift를 측정한다.** auto-ontology-eval로 온톨로지 유/무 정확도를 비교하고, 틀린 질문을 원인별(용어 누락, 조인 오류, 정의 불일치)로 분류합니다.
6. **에이전트에 연결한다.** MCP 서버로 고객 에이전트에 붙이고, 답할 수 없는 질문에서 거절·되묻기가 제대로 되는지 확인합니다.
7. **Ossie로 내보내 이관한다.** 확정된 모델을 YAML로 버전 관리하고, 고객의 dbt·Databricks 시맨틱 모델과 교환합니다.

### 적합성 판단

- **잘 맞는 경우:** 테이블이 많고 이름이 암호 같은 레거시 DB, 여러 시스템에 같은 개념이 흩어진 경우, 질문이 다양하고 모호한 경우, 여러 에이전트·팀이 같은 정의를 써야 하는 경우.
- **과한 경우:** 잘 모델링된 소스 1개와 고정된 질문 몇 개뿐이면 직접 SQL이나 기존 BI 시맨틱 레이어로 충분합니다(README도 같은 말을 합니다).
- **아직 안 되는 경우:** 문서·PDF 같은 비정형 데이터, 승인·주문 같은 쓰기 액션, 하나의 개념이 여러 테이블에 걸친 Term(Term = 테이블 1개 제약).

### 고객에게 설명할 때 쓸 문장

> "LLM은 SQL을 쓸 줄 알지만 귀사의 '매출'이 무엇인지는 모릅니다. 저희는 DB에서 그 지도를 자동으로 초안하고, 귀사 전문가가 검토·인증한 정의만 에이전트가 쓰도록 합니다. 모든 답에는 SQL과 근거가 붙고, 데이터에 없는 질문은 지어내지 않고 되묻습니다."

## 실습: 한빛정밀 샘플 프로젝트

가상 제조사 "한빛정밀" DB를 로컬 Docker에 올려 Auto Ontology로 온톨로지를 만들고, 골든 질문 10개로 큐레이션 전후를 측정했습니다. 샘플 프로젝트 폴더(`sample-project/`)에 DB 생성기, 골든 질문, 채점기, 큐레이션 파일이 모두 있어 팀원이 그대로 재현할 수 있습니다.

### 실습 데이터

> 테이블 관계(ERD)와 생성된 온톨로지 지도는 [ontology-diagrams.md](ontology-diagrams.md)에서 그림으로 볼 수 있습니다.

일부러 고객사 DB처럼 지저분하게 만들었습니다. 스키마 4개(mst·erp·mes·qms), 테이블 15개, 약 1.7만 행입니다.

| 함정 | 예시 |
| --- | --- |
| 암호 같은 컬럼명 | `cust_cd`, `so_dt`, `ng_qty`, `disc_rt`, `active_yn` |
| 선언되지 않은 FK 11개 | `erp.so_h.cust_cd → mst.cust_m`, `mes.prod_rslt.wo_no → mes.wo` 등 |
| 정의가 갈리는 지표 | 매출 = 수주(so\_d) / 청구(inv\_d) / 순매출(반품 차감) |
| 시스템 간 불일치 | 불량수량: MES `ng_qty` ≠ QMS `defect_qty` (검사 누락 약 15%) |
| 의미가 숨은 코드값 | 주문 `status` 'X' = 취소, 정지 `dt_reason` 'BRK' = 고장 |
| 레거시 복사본 | `erp.so_h_2023` (so\_h와 같은 구조) |

### 실행 환경과 비용

| 항목 | 값 |
| --- | --- |
| 실행 | Docker Compose (Postgres+pgvector, backend, ingestion, frontend), MacBook 8GB Docker |
| 모델 | Vercel AI Gateway 경유: `openai/gpt-5-mini`(추론·비추론), `openai/text-embedding-3-large` 2048차원, `cohere/rerank-v3.5` |
| 카탈로그 수집 | 3.2초 (테이블 15, 컬럼 77, 벡터 92) |
| 시맨틱 컴파일 | 232초 |
| 질문당 응답 | 12\~80초, 보통 20\~30초 |
| 모델 비용 | 수집 + 컴파일 + 질문 10개 + 큐레이션까지 약 $0.20 |

Vercel AI Gateway를 쓰려면 로컬 클론에 6줄 패치가 필요했습니다. 코드는 pgvector 컬럼을 2048차원으로 고정하는데 임베딩 요청에 `dimensions`를 보내지 않기 때문입니다. 패치는 `EMBED_DIMENSIONS=2048`을 읽어 전달합니다. Chat 모델은 이름이 `openai/`로 시작해야 structured output을 쓰는 ChatOpenAI 경로를 탑니다. Rerank는 `/v1/rerank`(Cohere 형식)가 그대로 맞습니다.

### 1단계: 자동 초안의 품질

사람 손을 대기 전 결과입니다. **구조와 이름은 잘 잡고, 비즈니스 의미는 비워 둡니다.**

| 항목 | 결과 | 판정 |
| --- | --- | --- |
| Term | 15개, 모두 자연스러운 이름 (Customer, Invoice Line, Production Result, Downtime Log 등) | 좋음 |
| 컬럼 설명 | `ng_qty` → Nonconforming Quantity, `disc_rt` → Discount Rate (0.05 = 5%), `vat_amt` → 금액의 10%라고 추론 | 좋음 |
| 미선언 FK 11개 | 9개 추론 성공. 놓친 2개: `prod_rslt.wo_no`(복합 PK의 일부라 FK 후보로 보지 않음), `inv_h.so_no`(대상 미결정) | 보통 |
| 잘못된 FK 후보 | `eqp.plant_cd`, `rtn.reason_cd` 후보는 값 포함률 0%로 자동 기각 | 좋음 |
| 레거시 복사본 | `so_h_2023`을 "Sales Order (…so\_h\_2023)"로 구분. 단 `so_h_2023.so_no → so_h.so_no` 연결은 의미상 부적절 | 보통 |
| 코드값 의미 | 'X', 'BRK', 'DEF' 같은 코드는 값만 나열, 뜻은 없음 | 사람 몫 |
| 동의어·한국어 용어 | 비어 있음 | 사람 몫 |
| 컬럼 이름 일부 | `cust_grp`, `reason_cd`는 이름 없이 `custGrp`, `reasonCd`로 남음 | 사람 몫 |

### 2단계: 큐레이션 (사람의 작업을 코드로)

모든 수정은 `ontology/curation_v1.yaml`, `curation_v2.yaml`에 이유와 함께 적고 `scripts/curate.py`로 REST API에 적용했습니다. 화면 클릭이 아니라 파일로 남기면 리뷰, 재적용, 다른 고객 환경 이식이 가능합니다.

- **v1 (정의 확정):** 컬럼 설명 6개 수정·인증(코드값 의미, VAT 제외 여부, MES 기준 불량), SQL attribute 5개 등록·인증(매출, 반품금액, 수주금액, 공정 불량률, 고장 정지시간), 용어집 4개(NG, 매출, 순매출, 불량률), Term 10개 인증, 누락 FK 2개 추가.
- **v2 (2차 채점의 실패에서 도출):** 용어집 2개(판매, 판매수량 = 세금계산서 기준), 커스텀 프롬프트 2개(데이터에 없는 개념은 비슷한 컬럼으로 대체 금지, 인증된 정의 우선).

FK 추가는 공개 API에 전용 엔드포인트가 없어서, 네이티브 YAML을 export해 `semantic_fks`에 두 줄을 넣고 다시 import했습니다. import 전에 백업을 떴고, import 후 다시 export해서 두 FK가 실제로 저장됐는지 확인했습니다(readback OK). SQL attribute 5개와 인증 상태도 그대로 유지됐습니다.

### 3단계: 골든 질문 채점 결과

채점은 에이전트가 낸 SQL을 실제로 실행해 정답 SQL 결과와 숫자를 비교했습니다(`scripts/grade.py`, BIRD식 실행 정확도). 표시 반올림 차이(0.2% 이내)는 허용했고, 10번은 거절해야 정답입니다.

| 단계 | 점수 | 비고 |
| --- | --- | --- |
| 자동 초안 (사람 손 0) | 8/10 | 구조 질문은 다 맞힘. 정의 질문 2개 틀림 |
| v1 큐레이션 (정의·인증·FK) | 7/10 | Q01 고쳐짐. 그러나 Q04 시간 초과, Q10 환각 발생 |
| v2 큐레이션 (판매 정의·환각 방지 프롬프트) | 10 · 8 · 9 /10 (3회, 평균 9.0) | 의미 오류는 모두 사라짐. 남은 실패는 시간 초과뿐 |

질문별로 보면 이렇습니다(P = 통과, F = 실패).

| 질문 | 함정 | 초안 | v1 | v2-1 | v2-2 | v2-3 |
| --- | --- | --- | --- | --- | --- | --- |
| Q01 2025년 매출 총액 | 매출 vs 순매출 | F | P | P | F | F |
| Q02 지역별 순매출 | 3단 조인 | P | P | P | P | P |
| Q03 고객그룹별 수주금액 | 취소 제외, 할인 | P | P | P | P | P |
| Q04 불량률 최고 설비 | 미선언 FK, 비율 계산 | P | F | P | F | P |
| Q05 고장 정지시간 상위 3 | 코드값 BRK | P | P | P | P | P |
| Q06 반품 사유별 금액 | 코드값 | P | P | P | P | P |
| Q07 최다 불량 유형 | 코드 테이블 조인 | P | P | P | P | P |
| Q08 SM-100 3분기 판매수량 | 판매 = 청구 기준 | F | F | P | P | P |
| Q09 거래중지 고객 수 | `active_yn` | P | P | P | P | P |
| Q10 영업사원별 매출 | 데이터 없음 → 거절 | P | F | P | P | P |

### 결과 해석

- **자동 초안만으로도 구조 질문은 대부분 맞힙니다.** 조인, 코드 테이블, 기간 필터 같은 질문(Q02\~Q07, Q09)은 사람 손 없이 통과했습니다. 미선언 FK 9개를 데이터로 검증해 붙인 효과입니다.
- **틀리는 곳은 "우리 회사에서 그 단어가 무엇을 뜻하나"입니다.** 초안은 "매출"을 반품 차감 순매출로, "판매수량"을 수주수량으로 해석했습니다. SQL은 그럴듯하고 실행도 되지만 숫자가 틀립니다(Q01 652억 vs 정답 655억, Q08 6,460 vs 5,945). 이런 오류는 화면에서 알아채기 어려워 가장 위험합니다.
- **정의 하나를 넣으면 이웃 정의가 흔들립니다.** v1에서 "매출"을 인증하자 Q01은 고쳐졌지만, 에이전트가 "매출" 정의를 영업사원 질문(Q10)에 억지로 적용해 `cust_cd`를 영업사원처럼 쓰는 환각이 생겼습니다. v2에서 "판매" 용어와 "데이터에 없는 개념은 대체하지 말 것" 프롬프트를 넣자 Q08과 Q10이 세 번 모두 맞았습니다.
- **남은 실패는 의미가 아니라 에이전트 루프의 불안정입니다.** v2의 실패 3건(Q01 두 번, Q04 한 번)은 모두 도구 호출 한도(24회)를 다 써서 끝난 `budget_exhausted`입니다. 틀린 숫자를 낸 것이 아니라 "답을 못 만들었다"고 정직하게 멈춘 경우입니다. 추론 모델을 더 강한 것으로 바꾸거나 한도를 늘리면 줄어들 가능성이 큽니다(이번 실습은 비용을 위해 `gpt-5-mini`를 썼습니다).
- **한 번의 채점은 믿을 수 없습니다.** 같은 온톨로지로 세 번 돌려 10, 8, 9점이 나왔습니다. v1의 7점도 운이 나빴던 회차일 수 있습니다. 고객에게 숫자를 보고할 때는 최소 3회 반복한 평균과 질문별 안정성을 함께 보여야 합니다.
- **9.0점은 상한에 가까운 숫자입니다.** 이번 실습은 같은 사람(정리한 저)이 샘플 DB를 설계하고, 골든 질문의 정답을 만들고, 큐레이션 정의까지 썼습니다. v1 정의는 1차 채점 전에 샘플 설계 때 정해 둔 공식 정의(매출 = 세금계산서 공급가액, 'X' = 취소 등)로 작성했지만, v2는 v1 결과를 보고 고쳤습니다. 정답을 아는 사람이 정의를 쓰면 정의가 질문에 맞춰지기 쉬우므로, 이 결과는 "정의를 정확히 넣으면 여기까지 오른다"는 상한으로 읽어야 합니다. 실제 고객 PoC에서는 역할을 나눠야 공정한 측정이 됩니다.
  - **정의는 고객 현업이 정합니다.** 재무팀의 매출 정의, 품질팀의 불량률 정의처럼 데이터의 주인이 결정합니다.
  - **골든 질문과 정답은 큐레이션 전에 확정하고, 정의를 쓰는 사람과 다른 사람이 만듭니다.** 큐레이션 도중에 질문이나 정답을 바꾸지 않습니다.
  - **채점용 질문과 개선용 질문을 나눕니다.** 실패를 보고 정의를 고칠 때 쓴 질문 말고, 따로 남겨 둔 질문(hold-out)으로 최종 점수를 냅니다. 큐레이션이 특정 질문에만 맞춰졌는지 이렇게 확인합니다.

### 실습에서 발견한 제품 한계

| 발견 | 영향 | 대응 |
| --- | --- | --- |
| 임베딩 `dimensions`를 보내지 않음 | NVIDIA 이외 임베딩 모델에서 오류 | 6줄 로컬 패치 (`docs/vercel-gateway-embed-dimensions.patch`) |
| 복합 PK 컬럼은 FK 후보로 보지 않음 | `prod_rslt.wo_no` 누락 | 사람이 추가 |
| 시맨틱 FK를 추가하는 공개 API가 없음 | UI나 YAML import로만 가능 | export → 편집 → import, 백업과 readback 필수 |
| `check_answerable`의 거짓 양성 | "영업사원별 매출"을 커버리지 1.0으로 판정(영업사원 → 고객명 매칭) | 한국어 개념어에는 맹신 금지, 골든 질문으로 검증 |
| 일부 컬럼 이름 미생성 | `custGrp`, `reasonCd`처럼 남음 | 큐레이션에서 이름 지정 |

### FDE가 가져갈 교훈

1. **골든 질문이 먼저입니다.** 정답 SQL이 있는 질문 10\~30개가 없으면 "좋아졌다"를 증명할 수 없습니다. 이번 실습에서 가장 많이 쓴 산출물도 온톨로지가 아니라 `golden_questions.yaml`이었습니다.
2. **큐레이션은 파일로 남깁니다.** `curation_v1.yaml`, `curation_v2.yaml`처럼 이유와 함께 적어 두면 리뷰, 롤백, 다른 고객 환경으로의 재적용이 됩니다. v2는 v1 채점의 실패에서 바로 도출됐습니다.
3. **사람이 넣을 것은 정해져 있습니다.** 코드값 의미, 공식 지표 정의(매출·판매·불량률), 시스템 간 우선순위(MES vs QMS), 그리고 "없는 것은 없다고 말하라"는 규칙입니다. 이번 실습에서는 반나절 분량의 작업이었습니다.
4. **반복 측정하고, 실패 유형을 나눕니다.** 틀린 숫자(의미 오류)와 답 못 함(루프 실패)은 대응이 다릅니다. 앞의 것은 온톨로지로, 뒤의 것은 모델과 한도로 고칩니다.
5. **비용은 문제가 아닙니다.** 컴파일, 큐레이션, 질문 50회 채점까지 합쳐 모델 비용은 1달러 미만이었습니다. 실제 비용은 사람의 정의 합의 시간입니다.

### 산출물 위치

| 파일 | 내용 |
| --- | --- |
| `sample-project/README.md` | 실행 순서와 팀 실습 과제 7개 |
| `db/schema.sql`, `db/generate_data.py` | 샘플 DB (결정적 생성, 시드 고정) |
| `eval/golden_questions.yaml` | 골든 질문 10개, 정의·함정·정답 SQL |
| `scripts/ask.py`, `scripts/grade.py` | 질문 실행과 실행 정확도 채점 |
| `ontology/curation_v1.yaml`, `curation_v2.yaml`, `scripts/curate.py` | 사람의 큐레이션과 적용 스크립트 |
| `ontology/draft_v0.ossie.yaml`, `curated_v1.ossie.yaml` | 큐레이션 전후 Apache Ossie export (이식용) |
| `eval/run*.json`, `*.grade.txt` | 회차별 답변, SQL, 채점 결과 |

## 한계와 리스크

고객 현장에 들고 갈 때 가장 먼저 점검할 것은 **데이터가 어디로 나가는가**입니다. 컴파일 중 샘플 값과 컬럼 정보가 모델 엔드포인트로 전송됩니다.

| 구분 | 내용 | 대응 |
| --- | --- | --- |
| 데이터 반출 | 샘플 행·분포·스키마가 LLM/임베딩 API로 전송. KumoRFM을 켜면 테이블 행까지 전송 | 사내 NIM·폐쇄망 엔드포인트, PII 탐지 on, 데이터 리뷰 선행 |
| 네트워크 보안 | Backend(3001)는 헤더의 사용자 ID를 신뢰하고, Ingestion(3002)은 인증이 없음 | 두 포트는 반드시 사설망. Compose 기본값은 호스트에 노출되므로 신뢰 머신에서만 |
| 모델링 제약 | Term = 테이블 1개. 여러 테이블에 걸친 개념이나 빈 Term을 직접 만드는 API는 없음 | 뷰 테이블을 만들어 수집하거나 Ossie import 사용 |
| 쓰기 없음 | MCP는 읽기 전용, 액션·워크플로 없음 | 실행은 별도 시스템에서, 여기서는 근거만 제공 |
| 인증의 의미 | Certify는 "검토됨" 표시일 뿐, 검색 순위나 답변 로직을 바꾸지 않음 | 틀린 초안은 표시하지 말고 수정·삭제해야 함 |
| 되묻기 | Chat의 ReAct 에이전트는 기본적으로 되묻지 않고 거절만 함 | MCP 클라이언트에서 `check_answerable` 선행 |
| Import 결함 | replace import가 일부 FK·속성을 남기는 알려진 이슈(#250, #265, #267) | import 후 반드시 다시 export해 diff 비교 |
| 모델 의존 | 기본값은 NVIDIA 모델. 임베딩은 2048차원 고정 가정, Claude 계열은 `aws/anthropic/...` 같은 이름일 때만 tool-calling 경로 | 다른 게이트웨이 사용 시 실습 섹션의 설정 참고 |
| 성숙도 | 2026년 11월 공개, 빠르게 변하는 중. 문서도 운영 매뉴얼보다는 개발자용 | 버전 고정, 업그레이드 전 골든 질문 회귀 테스트 |

## 학습 로드맵과 참고자료

부서 내 스터디는 4주, 주 1회 90분을 기준으로 잡았습니다. 실습은 모두 아래 *한빛정밀* 샘플 프로젝트로 합니다.

1. **1주차 · 개념:** 이 문서의 기본 지식·동작 원리 읽기, README와 `docs/architecture.md` 정독. 과제: 자기 담당 고객사의 "정의가 갈리는 지표" 3개 적어오기.
2. **2주차 · 설치와 생성:** 샘플 DB를 올리고 컴파일, 그래프에서 Term·추론 FK 검토. 과제: 자동 초안의 틀린 점 5개 찾기.
3. **3주차 · 인증과 평가:** 골든 질문 10개를 돌려 정답률 기록, SQL attribute 등록·Certify 후 재측정. 과제: before/after 표.
4. **4주차 · 에이전트 연결:** MCP 서버를 Claude에 붙이고 `check_answerable` → `ask_question` 흐름 시연, Ossie export. 과제: 고객사 적용 제안 1페이지.

### 참고자료

- [NVIDIA/auto-ontology (GitHub)](https://github.com/NVIDIA/auto-ontology): README, `docs/architecture.md`, `docs/mcp.md`, `skills/`
- [NVIDIA/auto-ontology-eval](https://github.com/NVIDIA/auto-ontology-eval): 온톨로지 lift 평가 도구
- [Apache Ossie](https://ossie.apache.org/) · [Ossie NVIDIA 변환기](https://github.com/apache/ossie-converters/tree/main/nvidia)
- [BEAVER 벤치마크](https://beaverbench.github.io/) · [BIRD-Interact 벤치마크](https://bird-interact.github.io/)
- [dbt Labs: Semantic Layer vs Text-to-SQL 2026](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026)
- [Semantic Layers for Reliable LLM-Powered Data Analytics (arXiv 2604.25149)](https://arxiv.org/abs/2604.25149)
- [Increasing the LLM Accuracy for Question Answering: Ontologies to the Rescue! (arXiv 2405.11706)](https://arxiv.org/abs/2405.11706)
- [Palantir: The Ontology system](https://palantir.com/docs/foundry/architecture-center/ontology-system/)
- [MarkTechPost: NVIDIA Releases Auto Ontology](https://www.marktechpost.com/2026/11/01/nvidia-auto-ontology-open-source-semantic-layer-ai-agents/)
