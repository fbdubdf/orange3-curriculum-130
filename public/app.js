// 오렌지3 130차시 수업 자료실 (web-design-kit 공식 Kit API 호환, 인라인 스크립트 없음)
(function () {
  var STORAGE_DONE_KEY = "orange3_edu_130_done";
  var STORAGE_NOTE_PREFIX = "orange3_edu_130_note_";

  var WIDGET_DICTIONARY = [
    { cat: "Data · 데이터", name: "File (파일)", desc: "CSV, TAB, Excel 파일을 불러오고 각 열의 역할(Feature, Target, Meta)을 지정합니다." },
    { cat: "Data · 데이터", name: "Datasets (내장 데이터셋)", desc: "붓꽃(iris), 타이타닉(titanic), 주택가격 등 표준 예제 데이터를 내려받습니다." },
    { cat: "Data · 데이터", name: "Data Table (데이터 테이블)", desc: "행과 열 표로 데이터를 확인하고 정렬·수치 막대 표시·행 선택을 수행합니다." },
    { cat: "Data · 데이터", name: "Column Statistics (기초통계)", desc: "모든 열의 분포 미니 차트, 평균, 중앙값, 분산, 결측치 비율을 요약합니다." },
    { cat: "Data · 데이터", name: "Rank (속성 중요도 순위)", desc: "정보이득(Info. gain), 지니 계수, ReliefF로 핵심 상위 속성을 추출합니다." },
    { cat: "Transform · 전처리", name: "Select Columns / Rows", desc: "분석 특성을 선택·제외하거나 조건을 만족하는 행만 필터링합니다." },
    { cat: "Transform · 전처리", name: "Merge Data / Concatenate", desc: "공통 키 기준으로 열 병합(Merge) 또는 동일 구조 테이블 행 결합(Concatenate)을 수행합니다." },
    { cat: "Transform · 전처리", name: "Pivot Table / Group by", desc: "범주별 평균·합계·빈도 요약 집계표와 교차 피벗 테이블을 생성합니다." },
    { cat: "Transform · 전처리", name: "Impute / Outliers / Preprocess", desc: "결측치 대체, 이상치 탐지·제거, 0~1 정규화·표준화를 수행합니다." },
    { cat: "Transform · 전처리", name: "Formula (파생변수 수식)", desc: "기존 열의 수식 연산으로 도메인 파생변수를 생성합니다." },
    { cat: "Visualize · 시각화", name: "Distributions / Box Plot / Violin", desc: "히스토그램 분포도, 사분위 상자그림, 밀도 바이올린 플롯으로 집단 차이를 비교합니다." },
    { cat: "Visualize · 시각화", name: "Scatter Plot (산점도)", desc: "두 연속형 변수의 관계, 분류 영역, 회귀선 및 최적 투영(VizRank)을 시각화합니다." },
    { cat: "Visualize · 시각화", name: "Mosaic Display / Heat Map", desc: "다중 범주 조건부 면적 비율(Mosaic)과 다변량 색상 행렬(Heat Map)을 표현합니다." },
    { cat: "Visualize · 시각화", name: "Tree Viewer / Nomogram", desc: "의사결정나무 분기 트리와 로지스틱·나이브베이즈 기여 점수표(XAI)를 보여줍니다." },
    { cat: "Model · 지도학습", name: "Tree / Random Forest / Gradient Boosting", desc: "단일 결정나무부터 배깅·부스팅 앙상블 분류·회귀 모델을 학습합니다." },
    { cat: "Model · 지도학습", name: "kNN / SVM / Logistic / Linear Regression", desc: "거리 이웃 투표, 최대 마진 분류기, 로지스틱 확률 분류, 선형회귀 모델을 제공합니다." },
    { cat: "Model · 지도학습", name: "Neural Network (인공신경망)", desc: "다층 퍼셉트론(MLP)의 은닉층 뉴런 구조와 활성화 함수(ReLU 등)를 설정해 학습합니다." },
    { cat: "Evaluate · 모델평가", name: "Test and Score", desc: "K-겹 교차검증과 홀드아웃으로 분류(AUC·CA·F1) 및 회귀(RMSE·R²) 성능을 평가합니다." },
    { cat: "Evaluate · 모델평가", name: "Confusion Matrix / ROC Analysis / Predictions", desc: "오분류 혼동행렬, 민감도-특이도 곡선(ROC), 신규 데이터 예측 결과를 출력합니다." },
    { cat: "Unsupervised · 비지도", name: "k-Means / Hierarchical / DBSCAN / Silhouette", desc: "정답 없이 유사 개체를 군집화하고 실루엣 점수·덴드로그램으로 품질을 진단합니다." },
    { cat: "Unsupervised · 비지도", name: "PCA / t-SNE / MDS / Associate", desc: "고차원 데이터를 2차원으로 압축하거나 장바구니 연관규칙(Lift)을 발굴합니다." }
  ];

  function safeGetStorage(key, fallback) {
    try {
      var v = localStorage.getItem(key);
      return v !== null ? v : fallback;
    } catch (e) {
      return fallback;
    }
  }

  function safeSetStorage(key, val) {
    try {
      localStorage.setItem(key, val);
    } catch (e) {}
  }

  function normRelUrl(u) {
    if (!u) return "";
    return u.charAt(0) === "/" ? "." + u : "./" + u.replace(/^\.\//, "");
  }

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  var DATA = null;
  var state = {
    subject: "all",
    topic: "all",
    search: "",
    currentId: 1,
    activeCapIdx: 0,
    doneSet: new Set(JSON.parse(safeGetStorage(STORAGE_DONE_KEY, "[]")))
  };

  function updateProgressUI() {
    var count = state.doneSet.size;
    var pct = Math.round((count / 130) * 100);
    document.getElementById("progressCountText").textContent = count + " / 130차시 (" + pct + "%)";
    document.getElementById("progressBarFill").style.setProperty("--k-value", pct + "%");
  }

  function saveDoneSet() {
    safeSetStorage(STORAGE_DONE_KEY, JSON.stringify(Array.from(state.doneSet)));
    updateProgressUI();
  }

  function getFilteredLessons() {
    var q = state.search.trim().toLowerCase();
    return DATA.lessons.filter(function (l) {
      if (state.subject !== "all" && l.subject_code !== state.subject) return false;
      if (state.topic !== "all" && l.topic_tag !== state.topic) return false;
      if (q) {
        var hay = (l.id + "차시 " + l.code + " " + l.title + " " + l.standard_code + " " + l.unit + " " + l.topic_tag + " " + l.lab.pipeline.join(" ")).toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function renderSidebar() {
    var listEl = document.getElementById("lessonList");
    var filtered = getFilteredLessons();

    if (!filtered.length) {
      listEl.innerHTML = '<div class="k-empty"><p class="k-empty__title">조건에 맞는 차시가 없어요</p><p>검색어나 영역 필터를 바꾼 뒤 다시 찾아보세요.</p><button class="k-btn k-btn--ghost k-btn--sm" type="button" id="resetFilterBtn">전체 차시 보기</button></div>';
      var rb = document.getElementById("resetFilterBtn");
      if (rb) {
        rb.addEventListener("click", function () {
          state.search = "";
          state.topic = "all";
          document.getElementById("searchInput").value = "";
          document.getElementById("topicSelect").value = "all";
          renderSidebar();
        });
      }
      return;
    }

    var groups = new Map();
    filtered.forEach(function (l) {
      var key = "[" + l.subject + "] " + l.unit;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(l);
    });

    var html = "";
    groups.forEach(function (items, unitTitle) {
      html += '<div class="o3-unit-group"><div class="o3-unit-head"><span>' + esc(unitTitle) + '</span><span>' + items.length + '차시</span></div>';
      items.forEach(function (l) {
        var isDone = state.doneSet.has(l.id);
        var isActive = l.id === state.currentId;
        html += '<button type="button" class="o3-lesson-btn' + (isActive ? ' is-active' : '') + (isDone ? ' is-done' : '') + '" data-lesson-id="' + l.id + '">' +
          '<span class="o3-num">' + (isDone ? '완료 ' : '') + l.id + '차시</span>' +
          '<span><span class="o3-item-title">' + esc(l.title) + '</span><span class="o3-item-sub">' + esc(l.standard_code) + ' · ' + esc(l.topic_tag) + '</span></span>' +
          '</button>';
      });
      html += '</div>';
    });
    listEl.innerHTML = html;

    listEl.querySelectorAll(".o3-lesson-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        selectLesson(Number(btn.getAttribute("data-lesson-id")), true);
      });
    });
  }

  function selectLesson(id, scrollMain) {
    var lesson = DATA.lessons.find(function (x) { return x.id === id; }) || DATA.lessons[0];
    state.currentId = lesson.id;
    state.activeCapIdx = 0;
    history.replaceState(null, "", "#lesson-" + lesson.id);
    renderSidebar();
    renderLessonDetail(lesson);
    if (scrollMain) {
      document.getElementById("lessonDetail").scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function renderLessonDetail(l) {
    var container = document.getElementById("lessonDetail");
    var isDone = state.doneSet.has(l.id);
    var prevLesson = l.id > 1 ? DATA.lessons.find(function (x) { return x.id === l.id - 1; }) : null;
    var nextLesson = l.id < 130 ? DATA.lessons.find(function (x) { return x.id === l.id + 1; }) : null;
    var savedNote = safeGetStorage(STORAGE_NOTE_PREFIX + l.id, "");

    var caps = l.lab.captures || [];
    var curCap = caps[state.activeCapIdx] || caps[0];

    var pipeHtml = l.lab.pipeline.map(function (p, idx) {
      return '<span class="o3-pipe-node">' + esc(p) + '</span>' + (idx < l.lab.pipeline.length - 1 ? '<span class="k-muted" aria-hidden="true">→</span>' : '');
    }).join("");

    var extraCsvBtn = l.lab.csv_extra_url
      ? '<a class="k-btn k-btn--ghost k-btn--sm" href="' + normRelUrl(l.lab.csv_extra_url) + '" download>보조 데이터 B(.csv)</a>'
      : '';

    container.innerHTML =
      '<div class="o3-post-grid">' +
        '<article class="k-stack k-stack--l">' +
          '<section class="k-card k-stack" id="sec-overview">' +
            '<div class="k-cluster k-cluster--between">' +
              '<div class="k-cluster" style="--k-cluster-gap:8px">' +
                '<span class="k-badge k-badge--accent">' + l.id + '차시 / 130차시</span>' +
                '<span class="k-badge k-badge--success">고등학교 ' + esc(l.subject) + '</span>' +
                '<span class="k-badge k-badge--info">' + esc(l.topic_tag) + '</span>' +
                '<span class="k-meta">' + esc(l.standard_code) + '</span>' +
              '</div>' +
              '<button type="button" class="k-btn ' + (isDone ? 'k-btn--ink' : 'k-btn--ghost') + ' k-btn--sm" id="toggleDoneBtn">' +
                (isDone ? '이수 완료됨' : '수업 완료 표시') +
              '</button>' +
            '</div>' +

            '<div class="k-stack k-stack--xs">' +
              '<span class="k-eyebrow">' + esc(l.unit) + '</span>' +
              '<h2 style="font-size:var(--k-step-2);margin:0;letter-spacing:var(--k-tracking-tight)">' + esc(l.title) + '</h2>' +
              '<p class="k-muted" style="margin:0">' + esc(l.summary) + '</p>' +
            '</div>' +

            '<div class="o3-std-box">' +
              '<strong>2022 개정 교육과정 성취기준</strong><br>' + esc(l.standard_full) +
            '</div>' +

            '<div class="k-card k-card--accent" style="padding:14px 18px">' +
              '<span class="k-eyebrow">핵심 탐구 질문</span>' +
              '<p style="margin:4px 0 0;font-weight:700">' + esc(l.essential_question) + '</p>' +
            '</div>' +

            '<div>' +
              '<strong style="display:block;margin-bottom:6px">본 차시 학습 목표</strong>' +
              '<ul style="margin:0;padding-left:20px">' +
                l.objectives.map(function (o) { return '<li style="margin-bottom:4px">' + esc(o) + '</li>'; }).join("") +
              '</ul>' +
            '</div>' +

            '<div class="k-cluster" style="padding-top:6px;border-top:1px solid var(--k-border)">' +
              '<a class="k-btn k-btn--primary k-btn--sm" href="' + normRelUrl(l.lab.ows_url) + '" download>워크플로(.ows) 내려받기</a>' +
              '<a class="k-btn k-btn--ghost k-btn--sm" href="' + normRelUrl(l.lab.csv_url) + '" download>한국어 데이터(.csv)</a>' +
              extraCsvBtn +
              '<a class="k-btn k-btn--ghost k-btn--sm" href="' + normRelUrl(l.lab.tab_url) + '" download>도메인 테이블(.tab)</a>' +
            '</div>' +
          '</section>' +

          '<section class="k-card k-stack" id="sec-orange">' +
            '<div class="k-stack k-stack--xs">' +
              '<span class="k-eyebrow">실제 Orange 3.40 구동·캡처</span>' +
              '<h3 style="margin:0;font-size:var(--k-step-1)">1. 오렌지3 위젯 파이프라인과 실행 화면</h3>' +
              '<p class="k-muted" style="margin:0;font-size:0.9rem">연계 데이터셋: ' + esc(l.lab.dataset_title) + '</p>' +
            '</div>' +

            '<div class="o3-pipe" aria-label="위젯 연결 순서">' + pipeHtml + '</div>' +

            '<div class="k-cluster" style="--k-cluster-gap:6px">' +
              caps.map(function (c, idx) {
                return '<button type="button" class="k-chip" aria-pressed="' + (idx === state.activeCapIdx ? 'true' : 'false') + '" data-cap-idx="' + idx + '">' + (idx + 1) + '. ' + esc(c.title) + '</button>';
              }).join("") +
            '</div>' +

            '<figure class="o3-shot">' +
              '<div class="o3-shot__img" id="mainCaptureZoom" title="누르면 원본 해상도로 크게 봅니다">' +
                '<img id="activeCaptureImg" src="' + normRelUrl(curCap.img) + '" alt="' + esc(curCap.title) + '">' +
              '</div>' +
              '<figcaption>' +
                '<div>' +
                  '<strong id="activeCaptureTitle">' + esc(curCap.title) + '</strong>' +
                  '<div id="activeCaptureDesc" class="k-muted" style="font-size:0.88rem;margin-top:2px">' + esc(curCap.desc) + '</div>' +
                '</div>' +
                '<button type="button" class="k-btn k-btn--ghost k-btn--sm" id="zoomBtn">원본 크게 보기</button>' +
              '</figcaption>' +
            '</figure>' +

            '<div class="o3-thumbs">' +
              caps.map(function (c, idx) {
                return '<button type="button" class="o3-thumb' + (idx === state.activeCapIdx ? ' is-active' : '') + '" data-cap-idx="' + idx + '">' +
                  '<img src="' + normRelUrl(c.img) + '" alt="' + esc(c.title) + '" loading="lazy">' +
                  '<span>' + (idx + 1) + '. ' + esc(c.title) + '</span>' +
                '</button>';
              }).join("") +
            '</div>' +
          '</section>' +

          '<section class="k-card k-stack teacher-only" id="sec-plan">' +
            '<h3 style="margin:0;font-size:var(--k-step-1)">2. 50분 교수·학습 과정안</h3>' +
            '<div class="k-grid" style="--k-grid-min:15rem;--k-grid-gap:var(--k-space-s)">' +
              '<div class="k-card k-card--flat k-stack k-stack--xs">' +
                '<span class="k-badge k-badge--accent">도입 · ' + esc(l.lesson_plan.intro.time) + '</span>' +
                '<strong>' + esc(l.lesson_plan.intro.title) + '</strong>' +
                '<ul style="margin:0;padding-left:18px;font-size:0.88rem">' + l.lesson_plan.intro.activities.map(function (a) { return '<li>' + esc(a) + '</li>'; }).join("") + '</ul>' +
              '</div>' +
              '<div class="k-card k-card--flat k-stack k-stack--xs">' +
                '<span class="k-badge k-badge--accent">전개 · ' + esc(l.lesson_plan.main.time) + '</span>' +
                '<strong>' + esc(l.lesson_plan.main.title) + '</strong>' +
                '<ul style="margin:0;padding-left:18px;font-size:0.88rem">' + l.lesson_plan.main.activities.map(function (a) { return '<li>' + esc(a) + '</li>'; }).join("") + '</ul>' +
              '</div>' +
              '<div class="k-card k-card--flat k-stack k-stack--xs">' +
                '<span class="k-badge k-badge--accent">정리 · ' + esc(l.lesson_plan.wrapup.time) + '</span>' +
                '<strong>' + esc(l.lesson_plan.wrapup.title) + '</strong>' +
                '<ul style="margin:0;padding-left:18px;font-size:0.88rem">' + l.lesson_plan.wrapup.activities.map(function (a) { return '<li>' + esc(a) + '</li>'; }).join("") + '</ul>' +
              '</div>' +
            '</div>' +
          '</section>' +

          '<section class="k-card k-stack" id="sec-mission">' +
            '<h3 style="margin:0;font-size:var(--k-step-1)">3. 따라해 보기 실습 과제</h3>' +
            '<div class="k-grid" style="--k-grid-min:16rem;--k-grid-gap:var(--k-space-s)">' +
              '<div class="k-card k-card--flat k-stack k-stack--xs">' +
                '<span class="k-badge k-badge--success">기본 실습 미션</span>' +
                '<p style="margin:0;font-size:0.92rem">' + esc(l.missions.basic) + '</p>' +
              '</div>' +
              '<div class="k-card k-card--accent k-stack k-stack--xs">' +
                '<span class="k-badge k-badge--accent">심화 탐구 미션</span>' +
                '<p style="margin:0;font-size:0.92rem">' + esc(l.missions.advanced) + '</p>' +
              '</div>' +
            '</div>' +
            '<div class="k-field">' +
              '<label class="k-label" for="studentNoteArea">실험 결과 메모</label>' +
              '<textarea id="studentNoteArea" rows="3" placeholder="위젯 출력 수치나 그래프에서 발견한 점을 기록해 보세요 (현재 브라우저에 자동 저장).">' + esc(savedNote) + '</textarea>' +
              '<span class="k-hint">개인정보(실명·연락처)는 적지 마세요.</span>' +
            '</div>' +
          '</section>' +

          '<section class="k-card k-stack" id="sec-quiz">' +
            '<h3 style="margin:0;font-size:var(--k-step-1)">4. 확인 질문 (형성평가)</h3>' +
            '<p style="margin:0;font-weight:700">' + esc(l.quiz.question) + '</p>' +
            '<div class="k-stack k-stack--xs">' +
              l.quiz.options.map(function (opt, idx) {
                return '<button type="button" class="o3-quiz-opt" data-opt-idx="' + idx + '">' + (idx + 1) + '. ' + esc(opt) + '</button>';
              }).join("") +
            '</div>' +
            '<div id="quizFeedback" class="k-card k-card--soft" hidden></div>' +
          '</section>' +

          '<section class="k-card k-stack teacher-only" id="sec-rubric">' +
            '<h3 style="margin:0;font-size:var(--k-step-1)">5. 과정 중심 수행평가 채점 기준</h3>' +
            '<div class="k-table-wrap">' +
              '<table class="k-table">' +
                '<thead><tr><th scope="col" style="width:130px">성취수준</th><th scope="col">수행평가 관찰·채점 기준</th></tr></thead>' +
                '<tbody>' +
                  l.rubric.map(function (r) { return '<tr><td><strong>' + esc(r.level) + '</strong></td><td>' + esc(r.criteria) + '</td></tr>'; }).join("") +
                '</tbody>' +
              '</table>' +
            '</div>' +
          '</section>' +

          '<nav class="k-cluster k-cluster--between" aria-label="이전 및 다음 차시">' +
            (prevLesson ? '<button type="button" class="k-btn k-btn--ghost" id="prevLessonBtn">← ' + prevLesson.id + '차시: ' + esc(prevLesson.title.slice(0, 22)) + '…</button>' : '<span></span>') +
            (nextLesson ? '<button type="button" class="k-btn k-btn--ghost" id="nextLessonBtn">' + nextLesson.id + '차시: ' + esc(nextLesson.title.slice(0, 22)) + '… →</button>' : '<span></span>') +
          '</nav>' +
        '</article>' +

        '<aside class="o3-toc" aria-label="이 차시의 차례">' +
          '<b>차례</b>' +
          '<ul>' +
            '<li><a href="#sec-overview">무엇을 배우나 · 자료</a></li>' +
            '<li><a href="#sec-orange">1. 오렌지3 실행 화면</a></li>' +
            '<li class="teacher-only"><a href="#sec-plan">2. 50분 수업 흐름</a></li>' +
            '<li><a href="#sec-mission">3. 따라해 보기 과제</a></li>' +
            '<li><a href="#sec-quiz">4. 확인 질문</a></li>' +
            '<li class="teacher-only"><a href="#sec-rubric">5. 수행평가 기준</a></li>' +
          '</ul>' +
        '</aside>' +
      '</div>';

    document.getElementById("toggleDoneBtn").addEventListener("click", function () {
      if (state.doneSet.has(l.id)) state.doneSet.delete(l.id);
      else state.doneSet.add(l.id);
      saveDoneSet();
      renderSidebar();
      renderLessonDetail(l);
      if (window.Kit && window.Kit.toast) {
        window.Kit.toast(state.doneSet.has(l.id) ? l.id + "차시를 완료 표시했어요." : l.id + "차시 완료 표시를 해제했어요.", { type: "success" });
      }
    });

    if (prevLesson) {
      document.getElementById("prevLessonBtn").addEventListener("click", function () { selectLesson(prevLesson.id, true); });
    }
    if (nextLesson) {
      document.getElementById("nextLessonBtn").addEventListener("click", function () { selectLesson(nextLesson.id, true); });
    }

    function switchCapture(idx) {
      state.activeCapIdx = idx;
      var c = caps[idx];
      var imgEl = document.getElementById("activeCaptureImg");
      imgEl.src = normRelUrl(c.img);
      imgEl.alt = c.title;
      document.getElementById("activeCaptureTitle").textContent = c.title;
      document.getElementById("activeCaptureDesc").textContent = c.desc;
      container.querySelectorAll(".k-chip[data-cap-idx]").forEach(function (b, i) {
        b.setAttribute("aria-pressed", i === idx ? "true" : "false");
      });
      container.querySelectorAll(".o3-thumb").forEach(function (b, i) {
        b.classList.toggle("is-active", i === idx);
      });
    }

    container.querySelectorAll("[data-cap-idx]").forEach(function (el) {
      el.addEventListener("click", function () { switchCapture(Number(el.getAttribute("data-cap-idx"))); });
    });

    function openZoom() {
      var c = caps[state.activeCapIdx] || caps[0];
      document.getElementById("lightboxImg").src = normRelUrl(c.img);
      document.getElementById("lightboxTitle").textContent = c.title;
      document.getElementById("lightboxDesc").textContent = c.desc || "";
      if (window.Kit && window.Kit.openDialog) {
        window.Kit.openDialog("zoom-dialog");
      } else {
        document.getElementById("zoom-dialog").hidden = false;
      }
    }
    document.getElementById("mainCaptureZoom").addEventListener("click", openZoom);
    document.getElementById("zoomBtn").addEventListener("click", openZoom);

    document.getElementById("studentNoteArea").addEventListener("input", function (e) {
      safeSetStorage(STORAGE_NOTE_PREFIX + l.id, e.target.value);
    });

    container.querySelectorAll(".o3-quiz-opt").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var chosen = Number(btn.getAttribute("data-opt-idx"));
        var ans = l.quiz.answer;
        container.querySelectorAll(".o3-quiz-opt").forEach(function (b, i) {
          b.classList.remove("is-correct", "is-wrong");
          if (i === ans) b.classList.add("is-correct");
          else if (i === chosen) b.classList.add("is-wrong");
        });
        var fb = document.getElementById("quizFeedback");
        fb.hidden = false;
        fb.innerHTML = chosen === ans
          ? '<strong>정답이에요!</strong> ' + esc(l.quiz.explanation)
          : '<strong>다시 확인해 보세요.</strong> 정답은 <strong>' + (ans + 1) + '번</strong>이에요. ' + esc(l.quiz.explanation);
      });
    });
  }

  function populateDialogs() {
    var labsBody = document.getElementById("labsModalBody");
    var labs = Object.entries(DATA.meta.labs);
    labsBody.innerHTML = '<div class="k-grid" style="--k-grid-min:17rem;--k-grid-gap:var(--k-space-s)">' + labs.map(function (entry, idx) {
      var lab = entry[1];
      return '<div class="k-card k-stack k-stack--xs">' +
        '<img src="' + normRelUrl(lab.canvas_img) + '" alt="' + esc(lab.name) + '" loading="lazy" style="width:100%;height:140px;object-fit:cover;object-position:top left;border-radius:8px;border:1px solid var(--k-border)">' +
        '<span class="k-badge k-badge--accent">실습 ' + String(idx + 1).padStart(2, "0") + '</span>' +
        '<strong>' + esc(lab.name) + '</strong>' +
        '<span class="k-muted" style="font-size:0.84rem">' + esc(lab.dataset_title) + '</span>' +
        '<div class="k-cluster" style="margin-top:auto;padding-top:6px">' +
          '<a class="k-btn k-btn--primary k-btn--sm" href="' + normRelUrl(lab.ows) + '" download>.ows 내려받기</a>' +
          '<a class="k-btn k-btn--ghost k-btn--sm" href="' + normRelUrl(lab.csv) + '" download>.csv 데이터</a>' +
        '</div>' +
      '</div>';
    }).join("") + '</div>';

    var wBody = document.getElementById("widgetsModalBody");
    wBody.innerHTML = '<div class="k-grid" style="--k-grid-min:16rem;--k-grid-gap:var(--k-space-s)">' + WIDGET_DICTIONARY.map(function (w) {
      return '<div class="k-card k-card--flat k-stack k-stack--xs">' +
        '<span class="k-eyebrow">' + esc(w.cat) + '</span>' +
        '<strong>' + esc(w.name) + '</strong>' +
        '<p class="k-muted" style="margin:0;font-size:0.86rem">' + esc(w.desc) + '</p>' +
      '</div>';
    }).join("") + '</div>';
  }

  function init() {
    DATA = window.CURRICULUM_DATA;
    if (!DATA) return;

    updateProgressUI();
    populateDialogs();

    var match = window.location.hash.match(/lesson-(\d+)/);
    if (match) {
      var hid = Number(match[1]);
      if (hid >= 1 && hid <= 130) state.currentId = hid;
    }

    renderSidebar();
    var initialLesson = DATA.lessons.find(function (x) { return x.id === state.currentId; }) || DATA.lessons[0];
    renderLessonDetail(initialLesson);

    // 과목 탭 전환 (web-design-kit k-tab-change 이벤트 + 직접 클릭 호환)
    var tabList = document.getElementById("subjectTabList");
    tabList.addEventListener("k-tab-change", function (e) {
      state.subject = e.detail.tab.getAttribute("data-subject");
      var list = getFilteredLessons();
      renderSidebar();
      if (list.length && !list.some(function (x) { return x.id === state.currentId; })) {
        selectLesson(list[0].id, false);
      }
    });

    document.querySelectorAll("[data-jump-subject]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var subj = btn.getAttribute("data-jump-subject");
        var tab = tabList.querySelector('[data-subject="' + subj + '"]');
        if (tab) tab.click();
        document.getElementById("lessonDetail").scrollIntoView({ behavior: "smooth" });
      });
    });

    document.querySelectorAll('input[name="view-mode"]').forEach(function (radio) {
      radio.addEventListener("change", function () {
        if (radio.checked) document.body.setAttribute("data-view-mode", radio.value);
      });
    });

    document.getElementById("topicSelect").addEventListener("change", function (e) {
      state.topic = e.target.value;
      renderSidebar();
    });

    document.getElementById("searchInput").addEventListener("input", function (e) {
      state.search = e.target.value;
      renderSidebar();
    });

    document.getElementById("toggleOverviewBtn").addEventListener("click", function (e) {
      var banner = document.getElementById("overviewBanner");
      var collapsed = banner.classList.toggle("is-collapsed");
      e.target.textContent = collapsed ? "요약 펼치기" : "요약 접기";
    });

    document.getElementById("brandHomeBtn").addEventListener("click", function (e) {
      e.preventDefault();
      state.subject = "all";
      state.topic = "all";
      state.search = "";
      document.getElementById("searchInput").value = "";
      document.getElementById("topicSelect").value = "all";
      var allTab = tabList.querySelector('[data-subject="all"]');
      if (allTab) allTab.click();
      selectLesson(1, false);
    });

    document.getElementById("printLessonBtn").addEventListener("click", function () {
      window.print();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
