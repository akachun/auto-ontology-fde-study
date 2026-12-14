# Auto Ontology FDE 스터디

[NVIDIA Auto Ontology](https://github.com/NVIDIA/auto-ontology)를 FDE(Forward Deployed Engineer) 관점에서 공부하고,
가상 제조사 DB로 온톨로지를 직접 만들고 채점해 본 기록입니다. NVIDIA와는 관계없는 개인 스터디 자료입니다.

> **바로 보기:** https://akachun.github.io/auto-ontology-fde-study/ (슬라이드·가이드·다이어그램 모음)
> - 스터디 가이드: https://akachun.github.io/auto-ontology-fde-study/study-guide.html
> - 발표 슬라이드: https://akachun.github.io/auto-ontology-fde-study/slides.html

## 결론

- 자동 초안만으로 골든 질문 10개 중 **8개**를 맞혔습니다. 조인, 코드 테이블, 기간 필터 같은 구조 질문은 사람 손 없이 통과했습니다.
- 틀린 2개는 모두 “우리 회사에서 그 단어가 무엇을 뜻하나”였습니다(매출, 판매수량). SQL은 실행되고 숫자도 그럴듯해서 화면만 보고는 알 수 없습니다.
- 사람이 업무 정의를 넣은 뒤 3회 평균 **9.0점**, 틀린 숫자는 **0**이 됐습니다. 남은 실패는 에이전트가 도구 호출 한도를 다 쓰고 멈춘 경우뿐입니다.
- 모델 비용은 전체 실습에 약 **$0.63**였습니다. 실제 비용은 정의를 합의하는 사람의 시간입니다.

## 구성

| 경로 | 내용 |
|---|---|
| [`docs/study-guide.md`](docs/study-guide.md) · [HTML](https://akachun.github.io/auto-ontology-fde-study/study-guide.html) | 스터디 가이드: 온톨로지 기초, Auto Ontology 구조와 동작, 외부 리서치, FDE 활용 수준, 실습 결과, 한계와 리스크, 4주 로드맵 |
| [`docs/ontology-diagrams.md`](docs/ontology-diagrams.md) | 다이어그램: 원천 DB ERD(선언 FK vs 숨은 관계), 생성된 온톨로지 지도, 용어 카드 |
| [`docs/slides.html`](https://akachun.github.io/auto-ontology-fde-study/slides.html) | 발표 슬라이드 14장 (HTML, 브라우저에서 바로 보기) |
| [`docs/fde-study-slides.pdf`](docs/fde-study-slides.pdf) | 같은 슬라이드의 PDF (인쇄·배포용) |
| [`sample-project/`](sample-project/) | 한빛정밀(가상) 샘플: DB 생성기, 골든 질문, 채점기, 큐레이션 파일, 회차별 결과 |

## 빠른 시작

Docker Desktop, [`uv`](https://docs.astral.sh/uv/), 모델 API 키(NVIDIA `nvapi-` 키 또는 OpenAI 호환 게이트웨이)가 필요합니다.
순서는 [`sample-project/README.md`](sample-project/README.md)에 있습니다.

## 주의

- 샘플 데이터의 회사·고객·설비 이름은 모두 가상입니다.
- Auto Ontology는 컴파일 중 샘플 행과 스키마를 모델 엔드포인트로 보냅니다. 실제 고객 데이터에 쓰기 전에 데이터 반출 범위를 확인하세요.
- `sample-project/docs/vercel-gateway-embed-dimensions.patch`는 Apache-2.0인 NVIDIA/auto-ontology 코드에 대한 로컬 수정입니다.

가이드 HTML 다시 만들기: `uv run --no-project --with markdown python tools/build_guide_html.py` (docs/study-guide.md 수정 후)
