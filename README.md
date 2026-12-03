# orange3-curriculum-130

2022 개정 교육과정 고등학교 〈정보〉(32차시)·〈데이터 과학〉(48차시)·〈인공지능 기초〉(50차시), 모두 130차시를
데이터 분석 프로그램 오렌지3(Orange 3.40.0)로 실습하도록 정리한 수업 자료실입니다. 브라우저에서 차시를 골라
성취기준·탐구 질문·50분 수업 흐름·실습 미션·형성평가 퀴즈·채점 기준을 보고, 실습 파일을 내려받습니다.

## 들어 있는 것

| 폴더·파일 | 내용 |
|---|---|
| `public/index.html`, `app.js`, `styles.css` | 수업 자료실 화면(교사용·학생용·투사 보기, 인쇄) |
| `public/data/curriculum_130.json` | 130차시 자료(성취기준, 탐구 질문, 수업 흐름, 실습, 미션, 루브릭, 퀴즈). `curriculum_130_bundle.js`는 같은 내용의 JS 판 |
| `public/workflows/` | 오렌지3 워크플로(`.ows`) 13개(핵심 실습 12개 + 붓꽃 연습 1개) |
| `public/datasets/` | 한글 열 이름 데이터셋 14종(`.csv`와 `.tab` 짝, 28개). 붓꽃을 빼면 모두 스크립트로 지어낸 합성 자료 |
| `public/assets/captures/` | 실제 Orange 3.40.0을 돌려 찍은 위젯·캔버스 화면 57장 |
| `scripts/build_curriculum_130.py` | 130차시 자료 원본 → `public/data/` 만들기 |
| `scripts/generate_all_captures.py`, `draft_capture.py` | 오렌지3를 직접 띄워 데이터셋·워크플로·캡처를 만드는 스크립트(Orange 3.40 설치 필요) |
| `server.py` | 표준 라이브러리만 쓰는 정적·내려받기 서버 |

## 실행

```bash
python3 server.py                          # http://127.0.0.1:8080/learn/orange3/ (또는 /)
python3 scripts/build_curriculum_130.py    # 수업 자료를 고친 뒤 public/data/ 다시 만들기
```

`.ows` 파일은 오렌지3에서 열고, 같은 이름의 데이터셋을 File 위젯으로 불러옵니다.
캡처 스크립트는 오렌지3에 딸린 파이썬으로 돌립니다(예: 윈도우 `Orange\python.exe scripts\generate_all_captures.py`).

## 라이선스

| 대상 | 라이선스 |
|---|---|
| 코드(`server.py`, `public/app.js`, `public/styles.css`, `scripts/`의 코드, `public/vendor/`) | MIT (`LICENSE`) |
| 수업 자료(`public/data/`, 스크립트 안의 수업 글), 데이터셋, 워크플로, 화면 캡처, `index.html`의 글 | CC BY-NC-SA 4.0 (`LICENSE-CONTENT`) |
| 캡처 속 오렌지3 화면, 붓꽃 자료 | 원 저작자 조건 (`THIRD_PARTY_NOTICES.md`) |

이 저장소는 오렌지3를 포함하지 않습니다. 오렌지3는 https://orangedatamining.com 에서 받습니다.

만든 사람: https://cmhong95.com

---

## English summary

A 130-lesson Korean high-school curriculum (Informatics 32, Data Science 48, AI Basics 50; 2022 national
curriculum) built around the Orange 3.40 data-mining tool. A static web portal shows standards, lesson
flow, missions, quizzes and rubrics per lesson, with 13 Orange workflows (`.ows`), 14 Korean-labelled
datasets (synthetic except Iris) and 57 screenshots taken from a real Orange 3.40.0 run. `server.py` uses the
Python standard library only. Code is MIT; lesson content, datasets, workflows and screenshots are
CC BY-NC-SA 4.0. Orange itself is not included.
