# 한빛정밀(가상) — Auto Ontology 실습 프로젝트

가상의 정밀 모터 제조사 DB로 **NVIDIA Auto Ontology**의 온톨로지 생성 → 검증 → 인증 → 에이전트 연결을
처음부터 끝까지 따라 해 보는 샘플입니다. 회사·고객·설비 이름은 모두 가상입니다.

## 왜 이 데이터인가

고객 현장 DB가 보통 이런 모습이라서, 일부러 지저분하게 만들었습니다.

| 함정 | 예시 | Auto Ontology가 해야 할 일 |
|---|---|---|
| 암호 같은 컬럼명 | `cust_cd`, `so_dt`, `ng_qty`, `disc_rt` | 설명·Term 이름 생성 |
| 선언되지 않은 FK | `erp.so_h.cust_cd → mst.cust_m` 등 11개 (+ 레거시 테이블 1개) | 데이터로 검증해 추론 FK 생성 |
| 정의가 갈리는 지표 | 매출 = 수주(so_d) / 청구(inv_d) / 순매출(반품 차감) | 사람이 정의를 확정·인증 |
| 시스템 간 불일치 | 불량수량: MES `ng_qty` ≠ QMS `defect_qty` (검사 누락 ~15%) | 어느 쪽을 쓸지 사람이 결정 |
| 코드값 | `status` 'X'=취소, `dt_reason` 'BRK'=고장 | 샘플값 프로파일링으로 의미 추정 |
| 레거시 복사본 | `erp.so_h_2023` (so_h와 같은 구조) | term family로 묶어 구분 |

스키마 4개(mst, erp, mes, qms), 테이블 15개, 약 1.7만 행.

## 폴더

```
db/schema.sql              스키마 (FK 일부만 선언)
db/generate_data.py        결정적(seed 고정) 데이터 생성기 → db/seed.sql
eval/golden_questions.yaml 골든 질문 10개 + 합의된 정의 + 정답 SQL
eval/gold_answers.txt      정답 SQL 실행 결과
scripts/run_gold.py        골든 SQL 실행
scripts/ask.py             REST로 질문하고 답변·SQL 저장
scripts/grade.py           에이전트 SQL을 실행해 정답 SQL 결과와 비교 (실행 정확도)
scripts/curate.py          curation_*.yaml 을 REST API로 적용 (--fks: 시맨틱 FK 추가)
scripts/make_diagrams.py   export YAML → ERD·온톨로지 지도·용어 카드 (Mermaid)
scripts/set_key.py         macOS 입력창으로 모델 키를 .env 에 저장 (화면 출력 없음)
ontology/labels_ko.yaml    다이어그램용 한국어 Term 이름
ontology/curation_v1.yaml  사람의 큐레이션 1차: 컬럼 설명, SQL attribute, 용어, 인증, FK
ontology/curation_v2.yaml  2차: 판매 용어, 환각 방지 커스텀 프롬프트
ontology/draft_v0.*        자동 초안 export (Ossie / 네이티브)
ontology/curated_v1.*      큐레이션 후 export
eval/run*.json, *.grade.txt  회차별 답변·SQL·채점 결과
docs/vercel-gateway-embed-dimensions.patch  Vercel AI Gateway용 로컬 패치
```

## 실행 순서

사전 준비: Docker Desktop, `uv`, 모델 API 키 (NVIDIA `nvapi-` 또는 OpenAI 호환 게이트웨이).

```bash
# 0) Auto Ontology 클론 (이 폴더 옆)
git clone https://github.com/NVIDIA/auto-ontology.git repo && cd repo
cp .env.example .env    # 아래 "모델 설정" 참고해 수정

# 1) Postgres 기동 + 샘플 DB 적재
docker compose up -d --wait postgres
docker exec postgres psql -U postgres -c "CREATE DATABASE hanbit_mfg"
docker exec -i postgres psql -U postgres -d hanbit_mfg < ../sample-project/db/schema.sql
docker exec -i postgres psql -U postgres -d hanbit_mfg < ../sample-project/db/seed.sql

# .env 에서 소스 DB 지정 (컨테이너 내부 호스트명은 postgres)
# CONNECTION_STRINGS=postgresql://postgres:<POSTGRES_PASSWORD>@postgres:5432/hanbit_mfg

# 2) 전체 스택
docker compose build auto-ontology && docker compose build auto-ontology-frontend
docker compose up -d

# 3) 온톨로지 자동 생성 (시맨틱 컴파일) — 이 단계에서는 질문하지 않음
#    UI: http://localhost:3000 로그인 → Settings → Management → Semantic Compilation ON
#    API (실습 때 쓴 방법, API 토큰: 사용자 메뉴 → API Tokens):
export AUTO_ONTOLOGY_API_TOKEN=...
curl -X PUT http://localhost:3000/api/configurations/semantic-compilation \
  -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" -H 'Content-Type: application/json' -d '{"enabled":true}'
curl http://localhost:3000/api/semantic-compilation/status -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN"   # "running":false 가 될 때까지 (약 4분)
#    끝나면 자동 초안을 파일로 남겨 둔다 (비교·리뷰용)
curl -X POST http://localhost:3000/api/model/export -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" \
  -H 'Content-Type: application/json' -d '{"databases":[],"format":"auto_ontology"}' -o ../sample-project/ontology/draft_v0.auto_ontology.yaml
#    (선택) UI Chat 에서 몇 개 직접 물어보며 감 잡기 — 채점에는 쓰지 않음

# 4) 질의응답 + 채점: 골든 질문 10개를 에이전트(/api/chat/completions)에 보내고 SQL을 실행해 정답과 비교
cd ../sample-project
export AUTO_ONTOLOGY_API_TOKEN=...
uv run --no-project --with pyyaml --with requests python scripts/ask.py --out eval/run1.json
uv run --no-project --with pyyaml python scripts/grade.py eval/run1.json

# 5) 큐레이션 적용 후 재채점
uv run --no-project --with pyyaml --with requests python scripts/curate.py                 # v1 기본
uv run --no-project --with pyyaml --with requests python scripts/curate.py --only-fks      # 누락 FK 2개
uv run --no-project --with pyyaml --with requests python scripts/curate.py --file ontology/curation_v2.yaml
```

`curate.py --only-fks`는 네이티브 YAML을 export → `semantic_fks`에 추가 → import → 다시 export해 확인합니다.
import 전 백업(`ontology/backup_before_fks.yaml`)을 남깁니다.

### 모델 설정

**NVIDIA build.nvidia.com (기본):** `.env.example` 그대로 두고 `nvapi-` 키만 넣으면 됩니다.

**Vercel AI Gateway (OpenAI 호환):** 아래처럼 설정하고 `docs/vercel-gateway-embed-dimensions.patch`를 적용합니다.

```dotenv
DEFAULT_MODELS_API_KEY=<AI Gateway 키>
DEFAULT_MODELS_ENDPOINT=https://ai-gateway.vercel.sh/v1
REASONING_MODEL=openai/gpt-5-mini        # 'openai/' 접두사 → ChatOpenAI 경로(structured output)
NON_REASONING_MODEL=openai/gpt-5-mini
EMBED_ENDPOINT=https://ai-gateway.vercel.sh/v1
EMBED_MODEL=openai/text-embedding-3-large
EMBED_DIMENSIONS=2048                    # 패치가 읽는 변수. pgvector 컬럼이 2048 고정
RERANK_ENDPOINT=https://ai-gateway.vercel.sh/v1/rerank   # Cohere 형식, 코드가 그대로 지원
RERANK_MODEL=cohere/rerank-v3.5
```

왜 패치가 필요한가: `auto_ontology/vdb/postgres.py`는 임베딩 차원을 2048로 가정하는데,
`auto_ontology/utils/embedding.py`는 `dimensions` 파라미터를 보내지 않습니다. NVIDIA 임베딩은 원래 2048이라
문제가 없지만, 다른 모델은 차원이 달라 pgvector 오류가 납니다.

## 실습 과제 (스터디용)

1. 컴파일 결과 그래프에서 **미선언 FK 11개**가 모두 잡혔는지 확인한다. 틀린 FK가 있는가?
2. `erp.inv_d`, `mes.prod_rslt` Term의 설명이 맞는지 검토하고 수정·Certify 한다.
3. Chat에서 Q01 "2025년 매출 총액"을 물어본다. 에이전트는 수주(so_d)와 청구(inv_d) 중 무엇을 골랐나?
4. "매출" SQL attribute를 재무팀 정의(청구 공급가액, VAT 제외)로 등록하고 다시 물어본다.
5. Q04 불량률: MES 기준과 QMS 기준 답이 다르다. 어떤 정의를 인증할지 토론한다.
6. Q10(영업사원별 매출)은 데이터가 없다. 에이전트가 숫자를 지어내지 않고 거절하는지 본다.
7. Settings → Import/Export 에서 Ossie YAML로 내보내고, 사람이 읽을 수 있는지 확인한다.

## 우리가 돌린 결과 (gpt-5-mini, 2026-12)

| 단계 | 점수 | 메모 |
|---|---|---|
| 자동 초안 | 8/10 | Q01(매출을 순매출로), Q08(판매를 수주로) 틀림 |
| v1 큐레이션 | 7/10 | Q01 고쳐짐. Q04 도구 한도 초과로 멈춤, Q10 고객코드를 영업사원으로 쓰는 환각 |
| v2 큐레이션 | 10 · 8 · 9 (3회 평균 9.0) | 틀린 숫자 0. 남은 실패는 모두 도구 한도(24회) 초과로 멈춘 경우 |

모델 비용은 수집·컴파일·큐레이션·질문 50회 채점까지 약 $0.63였습니다. 해석은 상위 폴더의 `docs/study-guide.md` 실습 섹션에 있습니다.

## 다이어그램 다시 그리기

고객 DB로 돌린 뒤에도 같은 방식으로 그릴 수 있습니다. Settings → Import/Export에서 네이티브 형식(`auto_ontology`)으로 내보낸 파일을 넣습니다.

```bash
uv run --no-project --with pyyaml python scripts/make_diagrams.py ontology/curated_v1.auto_ontology.yaml \
  --labels ontology/labels_ko.yaml --curation ontology/curation_v1.yaml --out ../docs/ontology-diagrams.md
```

결과는 [`docs/ontology-diagrams.md`](../docs/ontology-diagrams.md)에 있습니다(GitHub에서 바로 그려짐).
