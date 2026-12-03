# -*- coding: utf-8 -*-
"""
오렌지 3.40.0 실제 실행 기반 12개 교육과정 핵심 실습 워크플로(.ows),
한국어 교육용 데이터셋(.tab/.csv), 고해상도 위젯·캔버스 캡처(49종) 일괄 생성 스크립트.
초안 검증에서 확인된 4가지 품질 개선 사항 전면 적용:
  1) 캔버스 캡처 전 scene.clearSelection() 호출로 노드 라벨 흐림 방지
  2) Test and Score 표 열 너비 자동 조정으로 소수점 줄바꿈(0.\n974) 방지
  3) 모든 위젯 캡처 전 상단 팝업 배너(message_bar) 숨김 처리
  4) 분류 산점도는 회귀선 OFF + 영역 색상 ON, 회귀 산점도는 회귀선 ON 분기
"""
import os
import sys
import time
import numpy as np

from AnyQt.QtCore import Qt
from AnyQt.QtGui import QFont
from AnyQt.QtWidgets import QHeaderView
import pyqtgraph

from Orange.data import Table, Domain, ContinuousVariable, DiscreteVariable, StringVariable
from orangecanvas.registry import WidgetRegistry, set_global_registry
from orangecanvas.registry.qt import QtRegistryHandler
from orangecanvas.scheme import SchemeNode, SchemeLink, SchemeTextAnnotation
from Orange.canvas.__main__ import OMain
from Orange.canvas.mainwindow import MainWindow

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 저장소 맨 위 폴더
DATASET_DIR = os.path.join(BASE_DIR, "public", "datasets")
WORKFLOW_DIR = os.path.join(BASE_DIR, "public", "workflows")
CAPTURE_DIR = os.path.join(BASE_DIR, "public", "assets", "captures")


def save_dataset(table: Table, basename: str):
    tab_path = os.path.join(DATASET_DIR, f"{basename}.tab")
    csv_path = os.path.join(DATASET_DIR, f"{basename}.csv")
    table.save(tab_path)
    table.save(csv_path)
    return tab_path, csv_path


def build_all_datasets():
    rng = np.random.default_rng(2026)
    paths = {}

    # 1. 학교급식 만족도 및 잔반량 (탐색적 데이터 분석 입문)
    n = 180
    menu_idx = rng.integers(0, 3, size=n)  # 0:한식, 1:양식, 2:일품
    temp = np.round(rng.normal(58, 6, size=n) + (menu_idx == 0) * 3, 1)
    sodium = np.round(rng.normal(720, 130, size=n) + (menu_idx == 2) * 80, 0)
    pref = np.clip(np.round(rng.normal(74, 14, size=n) + (menu_idx == 1) * 6, 1), 30, 99)
    eat_min = np.clip(np.round(rng.normal(19, 4, size=n), 1), 8, 35)
    leftover = np.clip(np.round(210 - 1.5 * pref - 0.8 * (temp - 45) + rng.normal(0, 16, size=n), 1), 15, 220)
    sat = np.where(leftover < 65, 0, np.where(leftover < 115, 1, 2))
    dom1 = Domain(
        [
            ContinuousVariable("배식온도(℃)", 1),
            ContinuousVariable("나트륨함량(mg)", 0),
            ContinuousVariable("선호메뉴비율(%)", 1),
            ContinuousVariable("식사시간(분)", 1),
            ContinuousVariable("1인당잔반량(g)", 1),
            DiscreteVariable("메뉴유형", ["한식", "양식", "일품"]),
        ],
        DiscreteVariable("만족도등급", ["높음", "보통", "낮음"]),
        metas=[StringVariable("조사일자")],
    )
    X1 = np.column_stack([temp, sodium, pref, eat_min, leftover, menu_idx])
    M1 = np.array([[f"2026-{(i // 30) + 3:02d}-{(i % 28) + 1:02d}"] for i in range(n)], dtype=object)
    paths["01_school_lunch"] = save_dataset(Table.from_numpy(dom1, X1, sat, metas=M1), "01_school_lunch")[0]

    # 2. 우리동네 미세먼지·기상 관측 (정보 기계학습 입문: 지도 vs 비지도)
    n = 160
    air_cls = rng.choice([0, 1, 2], size=n, p=[0.4, 0.35, 0.25])
    pm25 = np.clip(np.round(np.where(air_cls == 0, rng.normal(11, 3, n), np.where(air_cls == 1, rng.normal(26, 5, n), rng.normal(54, 10, n))), 1), 3, 95)
    wind = np.clip(np.round(np.where(air_cls == 2, rng.normal(1.4, 0.5, n), rng.normal(3.2, 0.9, n)), 1), 0.3, 7.0)
    humid = np.clip(np.round(rng.normal(55, 15, n) + air_cls * 6, 1), 20, 95)
    air_temp = np.round(rng.normal(16, 7, n), 1)
    ozone = np.clip(np.round(0.025 + 0.0012 * air_temp + rng.normal(0, 0.012, n), 3), 0.005, 0.12)
    dom2 = Domain(
        [
            ContinuousVariable("초미세먼지(PM2.5)", 1),
            ContinuousVariable("풍속(m/s)", 1),
            ContinuousVariable("습도(%)", 1),
            ContinuousVariable("기온(℃)", 1),
            ContinuousVariable("오존농도(ppm)", 3),
        ],
        DiscreteVariable("대기질등급", ["좋음", "보통", "나쁨"]),
    )
    paths["02_air_quality"] = save_dataset(Table.from_numpy(dom2, np.column_stack([pm25, wind, humid, air_temp, ozone]), air_cls), "02_air_quality")[0]

    # 3. 대중교통 이용현황 A + 자치구 환경지표 B (데이터 통합 Merge & Pivot)
    districts = [f"자치구_{i:02d}" for i in range(1, 26)]
    zones = ["도심권", "동북권", "서북권", "서남권", "동남권"]
    z_idx = np.array([i % 5 for i in range(25)])
    transit_cnt = np.round(rng.normal(85000, 24000, 25) + (z_idx == 0) * 35000, 0)
    transfer_rate = np.clip(np.round(rng.normal(28, 6, 25), 1), 12, 48)
    dom3a = Domain(
        [
            ContinuousVariable("일평균승하차(명)", 0),
            ContinuousVariable("환승비율(%)", 1),
            DiscreteVariable("권역구분", zones),
        ],
        None,
        metas=[StringVariable("자치구명")],
    )
    t3a = Table.from_numpy(dom3a, np.column_stack([transit_cnt, transfer_rate, z_idx]), metas=np.array([[d] for d in districts], dtype=object))
    paths["03_transit_a"] = save_dataset(t3a, "03_transit_usage_A")[0]

    bike_km = np.clip(np.round(rng.normal(34, 12, 25) + (z_idx == 4) * 14, 1), 8, 75)
    green_rate = np.clip(np.round(rng.normal(38, 11, 25), 1), 15, 70)
    sat_grade = np.where(transit_cnt > 90000, 0, np.where(bike_km > 35, 0, 1))
    dom3b = Domain(
        [
            ContinuousVariable("자전거도로(km)", 1),
            ContinuousVariable("녹지비율(%)", 1),
            DiscreteVariable("교통복지수준", ["우수", "보통"]),
        ],
        None,
        metas=[StringVariable("자치구명")],
    )
    t3b = Table.from_numpy(dom3b, np.column_stack([bike_km, green_rate, sat_grade]), metas=np.array([[d] for d in districts], dtype=object))
    paths["03_transit_b"] = save_dataset(t3b, "03_district_env_B")[0]

    # 4. 고교생 신체활동·수면건강 (결측치·이상치·정규화 전처리용)
    n = 150
    sleep_h = np.round(rng.normal(6.4, 1.1, n), 1)
    phone_h = np.clip(np.round(rng.normal(3.6, 1.4, n), 1), 0.5, 9.0)
    exercise_m = np.clip(np.round(rng.normal(145, 55, n), 0), 10, 360)
    stress = np.clip(np.round(78 - 5.2 * sleep_h + 4.1 * phone_h - 0.06 * exercise_m + rng.normal(0, 7, n), 1), 15, 98)
    focus_cls = np.where(stress < 52, 0, np.where(stress < 70, 1, 2))
    # Inject realistic outliers & missing values
    sleep_h[3] = 14.8
    phone_h[11] = 16.5
    exercise_m[25] = 680
    X4 = np.column_stack([sleep_h, phone_h, exercise_m, stress]).astype(float)
    X4[5, 0] = np.nan
    X4[18, 0] = np.nan
    X4[9, 1] = np.nan
    X4[27, 2] = np.nan
    X4[42, 2] = np.nan
    X4[63, 3] = np.nan
    dom4 = Domain(
        [
            ContinuousVariable("일일수면시간(h)", 1),
            ContinuousVariable("스마트폰사용(h)", 1),
            ContinuousVariable("주간운동시간(분)", 0),
            ContinuousVariable("스트레스지수", 1),
        ],
        DiscreteVariable("수업집중도", ["높음", "보통", "낮음"]),
    )
    paths["04_health_preprocess"] = save_dataset(Table.from_numpy(dom4, X4, focus_cls), "04_student_health_raw")[0]

    # 5. 청소년 디지털습관 및 학업몰입 다변량 EDA
    n = 200
    m_type = rng.choice([0, 1, 2], size=n, p=[0.38, 0.37, 0.25])
    read_m = np.clip(np.round(rng.normal(45, 18, n) + (m_type == 0) * 28 - (m_type == 2) * 18, 0), 0, 130)
    video_h = np.clip(np.round(rng.normal(2.5, 1.0, n) - (m_type == 0) * 0.9 + (m_type == 2) * 1.6, 1), 0.2, 7.5)
    sleep_reg = np.clip(np.round(62 + 0.35 * read_m - 5.5 * video_h + rng.normal(0, 8, n), 1), 20, 99)
    efficacy = np.clip(np.round(48 + 0.42 * sleep_reg + 0.18 * read_m + rng.normal(0, 7, n), 1), 25, 99)
    grade_band = np.where(efficacy >= 78, 0, np.where(efficacy >= 62, 1, 2))
    gender_sim = rng.integers(0, 2, size=n)
    dom5 = Domain(
        [
            ContinuousVariable("일일독서(분)", 0),
            ContinuousVariable("영상시청(시간)", 1),
            ContinuousVariable("수면규칙성점수", 1),
            ContinuousVariable("자기효능감점수", 1),
            DiscreteVariable("학습선호방식", ["자기주도형", "협력토의형"]),
            DiscreteVariable("성취수준구간", ["상위", "중위", "기초"]),
        ],
        DiscreteVariable("학습몰입유형", ["균형성장형", "탐구집중형", "휴식필요형"]),
    )
    X5 = np.column_stack([read_m, video_h, sleep_reg, efficacy, gender_sim, grade_band])
    paths["05_multivariate_eda"] = save_dataset(Table.from_numpy(dom5, X5, m_type), "05_digital_habit_eda")[0]

    # 6. 공공자전거 시간당 대여 수요 예측 (지도학습 회귀)
    n = 180
    b_temp = np.round(rng.uniform(-2, 33, n), 1)
    b_humid = np.round(rng.uniform(25, 90, n), 1)
    b_wind = np.round(rng.uniform(0.5, 6.0, n), 1)
    b_solar = np.clip(np.round(0.8 + 0.07 * b_temp - 0.015 * b_humid + rng.normal(0, 0.35, n), 2), 0.0, 3.5)
    rentals = np.clip(np.round(120 + 18.5 * b_temp - 2.4 * b_humid - 14.0 * b_wind + 65 * b_solar + rng.normal(0, 38, n), 0), 15, 950)
    dom6 = Domain(
        [
            ContinuousVariable("기온(℃)", 1),
            ContinuousVariable("습도(%)", 1),
            ContinuousVariable("풍속(m/s)", 1),
            ContinuousVariable("일사량(MJ/m2)", 2),
        ],
        ContinuousVariable("시간당대여량(대)", 0),
    )
    paths["06_bike_regression"] = save_dataset(Table.from_numpy(dom6, np.column_stack([b_temp, b_humid, b_wind, b_solar]), rentals), "06_public_bike_demand")[0]

    # 7. 학교매점 장바구니 구매이력 (연관규칙 분석)
    n = 220
    items = ["흰우유", "초코우유", "샌드위치", "삼각김밥", "컵라면", "과일주스", "견과류바"]
    basket = np.zeros((n, len(items)), dtype=float)
    for i in range(n):
        pattern = rng.random()
        if pattern < 0.36:  # 삼각김밥 + 컵라면 + 과일주스 세트 경향
            basket[i, 3] = 1
            basket[i, 4] = 1 if rng.random() < 0.82 else 0
            basket[i, 5] = 1 if rng.random() < 0.65 else 0
        elif pattern < 0.72:  # 샌드위치 + 흰우유 + 견과류바 아침식사 경향
            basket[i, 2] = 1
            basket[i, 0] = 1 if rng.random() < 0.80 else 0
            basket[i, 6] = 1 if rng.random() < 0.58 else 0
        else:
            basket[i, 1] = 1 if rng.random() < 0.70 else 0
            basket[i, 6] = 1 if rng.random() < 0.55 else 0
        # Random extra item
        for j in range(len(items)):
            if basket[i, j] == 0 and rng.random() < 0.12:
                basket[i, j] = 1
    # DiscreteVariable("구매", ...) where 0=미구매(NaN for basket or T/F? In orangecontrib.associate, DiscreteVariable with 1 value or NaN for absent makes clean 1-item rules!)
    # Wait: in Orange Associate, market-basket format uses Continuous/Discrete with NaN for absent or Discrete("1")! Let's use DiscreteVariable(item, values=["구매"]) where 0 -> 구매 and absent -> np.nan!
    X7 = np.where(basket == 1, 0.0, np.nan)
    dom7 = Domain([DiscreteVariable(name, values=["구매"]) for name in items])
    paths["07_market_basket"] = save_dataset(Table.from_numpy(dom7, X7), "07_school_store_basket")[0]

    # 8. 스마트팜 식물생장 센서 데이터 (핵심 속성 추출 Rank & Select Columns)
    n = 160
    grow_cls = rng.choice([0, 1, 2], size=n, p=[0.4, 0.35, 0.25])
    lux = np.round(np.where(grow_cls == 0, rng.normal(18500, 2200, n), np.where(grow_cls == 1, rng.normal(12500, 2400, n), rng.normal(6800, 1800, n))), 0)
    soil = np.clip(np.round(np.where(grow_cls == 0, rng.normal(64, 5, n), np.where(grow_cls == 1, rng.normal(48, 7, n), rng.normal(29, 6, n))), 1), 12, 88)
    co2 = np.round(np.where(grow_cls == 0, rng.normal(780, 75, n), rng.normal(520, 95, n)), 0)
    night_t = np.round(rng.normal(18.5, 2.2, n), 1)
    noise1 = np.round(rng.uniform(0, 100, n), 1)
    noise2 = np.round(rng.normal(50, 20, n), 1)
    dom8 = Domain(
        [
            ContinuousVariable("광량(lux)", 0),
            ContinuousVariable("토양수분(%)", 1),
            ContinuousVariable("CO2농도(ppm)", 0),
            ContinuousVariable("야간온도(℃)", 1),
            ContinuousVariable("외부진동센서(무관)", 1),
            ContinuousVariable("용기번호난수(무관)", 1),
        ],
        DiscreteVariable("생육상태", ["최적생장", "보통생장", "생육부진"]),
    )
    paths["08_smartfarm_rank"] = save_dataset(Table.from_numpy(dom8, np.column_stack([lux, soil, co2, night_t, noise1, noise2]), grow_cls), "08_smartfarm_sensors")[0]

    # 9. 학교생태정원 붓꽃 관측 한국어판 (지도학습 분류 대표 실습)
    iris = Table("iris")
    dom9 = Domain(
        [
            ContinuousVariable("꽃받침길이(cm)", 1),
            ContinuousVariable("꽃받침너비(cm)", 1),
            ContinuousVariable("꽃잎길이(cm)", 1),
            ContinuousVariable("꽃잎너비(cm)", 1),
        ],
        DiscreteVariable("붓꽃품종", ["세토사", "버시컬러", "버지니카"]),
        metas=[StringVariable("관측모둠")],
    )
    M9 = np.array([[f"{(i % 6) + 1}모둠"] for i in range(len(iris))], dtype=object)
    paths["09_iris_ko"] = save_dataset(Table.from_numpy(dom9, iris.X.copy(), iris.Y.copy(), metas=M9), "09_school_iris_ko")[0]

    # 10. 전국 시군구 에너지·탄소배출 유형 (비지도학습 군집화 k-Means & 계층적 군집)
    n = 45
    c_true = np.repeat([0, 1, 2], 15)  # 3 clear regional archetypes
    elec = np.round(np.where(c_true == 0, rng.normal(4200, 450, n), np.where(c_true == 1, rng.normal(9800, 900, n), rng.normal(5600, 500, n))), 0)
    renew = np.clip(np.round(np.where(c_true == 0, rng.normal(14, 4, n), np.where(c_true == 1, rng.normal(9, 3, n), rng.normal(34, 5, n))), 1), 2, 55)
    green = np.clip(np.round(np.where(c_true == 0, rng.normal(28, 6, n), np.where(c_true == 1, rng.normal(35, 7, n), rng.normal(68, 7, n))), 1), 10, 88)
    transit_s = np.clip(np.round(np.where(c_true == 0, rng.normal(54, 7, n), np.where(c_true == 1, rng.normal(24, 5, n), rng.normal(18, 4, n))), 1), 8, 75)
    dom10 = Domain(
        [
            ContinuousVariable("1인당전력(kWh)", 0),
            ContinuousVariable("신재생보급률(%)", 1),
            ContinuousVariable("산림녹지율(%)", 1),
            ContinuousVariable("대중교통분담률(%)", 1),
        ],
        None,
        metas=[StringVariable("지자체코드")],
    )
    city_names = [f"도심지자체_{i+1:02d}" for i in range(15)] + [f"산단지자체_{i+1:02d}" for i in range(15)] + [f"생태지자체_{i+1:02d}" for i in range(15)]
    paths["10_carbon_cluster"] = save_dataset(Table.from_numpy(dom10, np.column_stack([elec, renew, green, transit_s]), metas=np.array([[c] for c in city_names], dtype=object)), "10_city_carbon_clustering")[0]

    # 11. 국악·서양음악 8차원 음향특성 (비지도 차원축소 PCA·t-SNE·MDS)
    n = 140
    g_cls = np.repeat([0, 1, 2, 3], 35)  # 국악정악, 판소리, 클래식현악, 모던재즈
    centers = np.array([
        [62, 0.25, 1150, 0.18, 0.82, 0.15, 42, 0.30],
        [96, 0.68, 2350, 0.62, 0.55, 0.48, 68, 0.72],
        [78, 0.35, 1680, 0.28, 0.88, 0.22, 54, 0.40],
        [118, 0.74, 2620, 0.55, 0.48, 0.78, 74, 0.80],
    ])
    scales = np.array([9, 0.08, 220, 0.07, 0.07, 0.08, 6, 0.08])
    X11 = np.round(centers[g_cls] + rng.normal(0, scales, size=(n, 8)), 2)
    dom11 = Domain(
        [
            ContinuousVariable("템포(BPM)", 1),
            ContinuousVariable("리듬역동성", 2),
            ContinuousVariable("스펙트럼중심(Hz)", 0),
            ContinuousVariable("거칠기지수", 2),
            ContinuousVariable("화성안정도", 2),
            ContinuousVariable("싱코페이션", 2),
            ContinuousVariable("평균음압(dB)", 1),
            ContinuousVariable("고주파에너지비", 2),
        ],
        DiscreteVariable("음악장르", ["국악정악", "판소리", "클래식현악", "모던재즈"]),
    )
    paths["11_music_dimred"] = save_dataset(Table.from_numpy(dom11, X11, g_cls), "11_music_acoustics_8d")[0]

    # 12. SDGs 해양수질·적조 예측 캡스톤 (인공신경망 MLP & 설명가능 AI Nomogram)
    n = 180
    sea_t = np.round(rng.normal(23.5, 3.2, n), 1)
    do_mg = np.clip(np.round(rng.normal(6.8, 1.4, n), 2), 2.5, 10.5)
    salinity = np.round(rng.normal(32.0, 1.6, n), 1)
    nutr = np.clip(np.round(rng.normal(48, 18, n), 1), 10, 95)
    chl_a = np.clip(np.round(1.5 + 0.45 * (sea_t - 18) + 0.12 * nutr - 0.8 * do_mg + rng.normal(0, 1.8, n), 2), 0.2, 22.0)
    logit = -7.5 + 0.32 * sea_t + 0.06 * nutr + 0.35 * chl_a - 0.55 * do_mg
    prob = 1 / (1 + np.exp(-logit))
    red_tide = (prob + rng.normal(0, 0.08, n) > 0.52).astype(int)
    dom12 = Domain(
        [
            ContinuousVariable("해수온도(℃)", 1),
            ContinuousVariable("용존산소(mg/L)", 2),
            ContinuousVariable("염분농도(psu)", 1),
            ContinuousVariable("영양염류지수", 1),
            ContinuousVariable("클로로필a(ug/L)", 2),
        ],
        DiscreteVariable("적조경보여부", ["정상해역", "적조주의보"]),
    )
    paths["12_sdg_ocean"] = save_dataset(Table.from_numpy(dom12, np.column_stack([sea_t, do_mg, salinity, nutr, chl_a]), red_tide), "12_sdg_ocean_redtide")[0]

    return paths


def wait_events(app, ms=600):
    deadline = time.time() + (ms / 1000.0)
    while time.time() < deadline:
        app.processEvents()
        time.sleep(0.025)


def wait_idle(app, scheme, timeout=15.0):
    sm = scheme.signal_manager
    start = time.time()
    while time.time() - start < timeout:
        app.processEvents()
        if not sm.has_pending() and not sm.blocking_nodes():
            wait_events(app, 450)
            if not sm.has_pending() and not sm.blocking_nodes():
                break
        time.sleep(0.04)
    wait_events(app, 550)


def grab_widget(app, scheme, node, filename, size=(960, 620), setup_fn=None, extra_wait_ms=700):
    w = scheme.widget_for_node(node)
    if hasattr(w, "message_bar") and w.message_bar is not None:
        w.message_bar.hide()
    w.resize(*size)
    w.show()
    w.raise_()
    wait_events(app, 450)
    if setup_fn is not None:
        setup_fn(w)
    if hasattr(w, "message_bar") and w.message_bar is not None:
        w.message_bar.hide()
    wait_events(app, extra_wait_ms)
    out_path = os.path.join(CAPTURE_DIR, filename)
    w.grab().save(out_path)
    w.hide()
    print("  [캡처 완료]", filename)
    return w


def grab_canvas_and_save_ows(app, win, doc, scheme, canvas_png, ows_name):
    doc.scene().clearSelection()
    win.raise_()
    wait_events(app, 550)
    doc.scene().clearSelection()
    wait_events(app, 200)
    win.grab().save(os.path.join(CAPTURE_DIR, canvas_png))
    print("  [캔버스 캡처 완료]", canvas_png)
    scheme.sync_node_properties()
    ows_path = os.path.join(WORKFLOW_DIR, ows_name)
    with open(ows_path, "wb") as f:
        scheme.save_to(f, pretty=True, pickle_fallback=True)
    print("  [워크플로 저장]", ows_name)


def fix_test_score_columns(w_eval):
    if hasattr(w_eval, "view"):
        header = w_eval.view.horizontalHeader()
        header.setMinimumSectionSize(72)
        w_eval.view.resizeColumnsToContents()
        w_eval.view.setColumnWidth(0, 175)


def reset_scheme(app, win):
    doc = win.current_document()
    scheme = doc.scheme()
    scheme.clear()
    win.setWindowModified(False)
    wait_events(app, 350)
    return doc, scheme


def main():
    os.makedirs(DATASET_DIR, exist_ok=True)
    os.makedirs(WORKFLOW_DIR, exist_ok=True)
    os.makedirs(CAPTURE_DIR, exist_ok=True)

    print("1) 12종 한국어 교육 데이터셋 생성 중...")
    ds = build_all_datasets()

    omain = OMain()
    omain.parse_arguments(["orange-canvas", "--no-splash", "--no-welcome"])
    omain.activate_default_config()
    pyqtgraph.setConfigOption("exitCleanup", False)
    omain.setup_application()
    app = omain.application
    app.setFont(QFont("Malgun Gothic", 9))

    registry = WidgetRegistry()
    handler = QtRegistryHandler(registry=registry)
    wd = omain.config.widget_discovery(handler)
    wd.run(omain.config.widgets_entry_points())
    set_global_registry(registry)

    win = MainWindow()
    win.set_widget_registry(registry)
    win.resize(1360, 800)
    win.show()
    wait_events(app, 500)

    def node(scheme, qname, title, pos):
        n = SchemeNode(registry.widget(qname), title=title, position=pos)
        scheme.add_node(n)
        return n

    def note(scheme, rect, text):
        scheme.add_annotation(
            SchemeTextAnnotation(rect, text, content_type="text/plain", font={"family": "Malgun Gothic", "size": 11})
        )

    def load_file_node(scheme, n_file, path):
        wf = scheme.widget_for_node(n_file)
        wf.add_path(path)
        wf.source = wf.LOCAL_FILE
        wf.load_data()

    # =========================================================================
    # 실습 01: 학교급식 만족도 탐색적 데이터 분석 입문
    # =========================================================================
    print("2-01) 실습 01 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "학교급식 데이터 탐색과 기초 시각화"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (학교급식 데이터)", (120, 250))
    n_t = node(scheme, "Orange.widgets.data.owtable.OWTable", "데이터 테이블", (360, 110))
    n_d = node(scheme, "Orange.widgets.visualize.owdistributions.OWDistributions", "분포도 (만족도별 잔반량)", (360, 250))
    n_b = node(scheme, "Orange.widgets.visualize.owboxplot.OWBoxPlot", "상자그림 (메뉴유형 비교)", (360, 400))
    note(scheme, (80, 40, 230, 50), "① 공공·학교 데이터 불러오기\n학교급식 만족도·잔반량 180건")
    note(scheme, (310, 30, 260, 50), "② 일변량·집단별 탐색적 시각화\n히스토그램 분포도와 사분위 상자그림")
    scheme.add_link(SchemeLink(n_f, "Data", n_t, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_d, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_b, "Data"))
    load_file_node(scheme, n_f, ds["01_school_lunch"])
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_f, "01_file.png", size=(760, 580))
    grab_widget(app, scheme, n_t, "01_table.png", size=(960, 560))
    grab_widget(app, scheme, n_d, "01_distributions.png", size=(960, 580))
    grab_widget(app, scheme, n_b, "01_boxplot.png", size=(920, 560))
    grab_canvas_and_save_ows(app, win, doc, scheme, "01_canvas.png", "01_school_lunch_eda.ows")

    # =========================================================================
    # 실습 02: 미세먼지 데이터로 배우는 지도학습 vs 비지도학습
    # =========================================================================
    print("2-02) 실습 02 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "미세먼지 데이터 지도학습과 비지도학습 비교"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (미세먼지·기상)", (110, 250))
    n_sc = node(scheme, "Orange.widgets.visualize.owscatterplot.OWScatterPlot", "산점도 (정답 라벨 탐색)", (330, 120))
    n_knn = node(scheme, "Orange.widgets.model.owknn.OWKNNLearner", "k-최근접이웃 (지도학습)", (330, 260))
    n_pred = node(scheme, "Orange.widgets.evaluate.owpredictions.OWPredictions", "대기질 예측결과", (560, 240))
    n_km = node(scheme, "Orange.widgets.unsupervised.owkmeans.OWKMeans", "k-평균 군집화 (비지도)", (330, 410))
    n_sc2 = node(scheme, "Orange.widgets.visualize.owscatterplot.OWScatterPlot", "군집 결과 산점도", (560, 410))
    note(scheme, (280, 35, 340, 50), "지도학습(정답 '대기질등급' 학습) vs 비지도학습(정답 없이 유사도 군집)")
    scheme.add_link(SchemeLink(n_f, "Data", n_sc, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_knn, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_pred, "Data"))
    scheme.add_link(SchemeLink(n_knn, "Model", n_pred, "Predictors"))
    scheme.add_link(SchemeLink(n_f, "Data", n_km, "Data"))
    scheme.add_link(SchemeLink(n_km, "Data", n_sc2, "Data"))
    load_file_node(scheme, n_f, ds["02_air_quality"])
    wait_idle(app, scheme)

    def setup_sc2(w):
        if w.data is not None:
            d = w.data.domain
            w.attr_x = d["초미세먼지(PM2.5)"]
            w.attr_y = d["풍속(m/s)"]
            w.attr_color = d.class_var
            w.set_attr_from_combo()
            w.graph.show_reg_line = False
            w.graph.update_regression_line()

    def setup_sc_cluster(w):
        if w.data is not None:
            d = w.data.domain
            w.attr_x = d["초미세먼지(PM2.5)"]
            w.attr_y = d["풍속(m/s)"]
            for v in list(d.variables) + list(d.metas):
                if "Cluster" in v.name:
                    w.attr_color = v
                    break
            w.set_attr_from_combo()
            w.graph.show_reg_line = False
            w.graph.update_regression_line()

    grab_widget(app, scheme, n_sc, "02_scatter.png", size=(960, 600), setup_fn=setup_sc2)
    grab_widget(app, scheme, n_pred, "02_predictions.png", size=(960, 560))
    grab_widget(app, scheme, n_sc2, "02_kmeans_compare.png", size=(960, 600), setup_fn=setup_sc_cluster)
    grab_canvas_and_save_ows(app, win, doc, scheme, "02_canvas.png", "02_air_quality_ml_intro.ows")

    # =========================================================================
    # 실습 03: 데이터 통합(Merge Data), 기초통계량, 피벗 테이블
    # =========================================================================
    print("2-03) 실습 03 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "서로 다른 데이터셋 통합과 요약 집계"
    n_fa = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 A (대중교통 이용)", (110, 170))
    n_fb = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 B (자치구 환경지표)", (110, 340))
    n_mg = node(scheme, "Orange.widgets.data.owmergedata.OWMergeData", "데이터 병합 (자치구명 기준)", (340, 255))
    n_fs = node(scheme, "Orange.widgets.data.owfeaturestatistics.OWFeatureStatistics", "컬럼 기초통계량", (580, 170))
    n_pv = node(scheme, "Orange.widgets.data.owpivot.OWPivot", "피벗 테이블 (권역별 집계)", (580, 340))
    note(scheme, (80, 60, 520, 50), "[12데과01-03] 공통 키(자치구명)를 기준으로 다중 테이블을 병합하고 권역별 지표를 집계")
    scheme.add_link(SchemeLink(n_fa, "Data", n_mg, "Data"))
    scheme.add_link(SchemeLink(n_fb, "Data", n_mg, "Extra Data"))
    scheme.add_link(SchemeLink(n_mg, "Data", n_fs, "Data"))
    scheme.add_link(SchemeLink(n_mg, "Data", n_pv, "Data"))
    load_file_node(scheme, n_fa, ds["03_transit_a"])
    load_file_node(scheme, n_fb, ds["03_transit_b"])
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_mg, "03_merge.png", size=(760, 480))
    grab_widget(app, scheme, n_fs, "03_feature_stats.png", size=(1020, 560))
    grab_widget(app, scheme, n_pv, "03_pivot.png", size=(920, 560))
    grab_canvas_and_save_ows(app, win, doc, scheme, "03_canvas.png", "03_public_transit_merge_pivot.ows")

    # =========================================================================
    # 실습 04: 결측치 대체(Impute), 이상치 탐지(Outliers), 정규화(Preprocess)
    # =========================================================================
    print("2-04) 실습 04 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "결측치·이상치 탐색 및 데이터 정규화 전처리"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (수면·건강 원시데이터)", (100, 250))
    n_fs = node(scheme, "Orange.widgets.data.owfeaturestatistics.OWFeatureStatistics", "결측치 점검 (통계)", (300, 110))
    n_imp = node(scheme, "Orange.widgets.data.owimpute.OWImpute", "결측치 대체 (평균/빈도)", (300, 250))
    n_out = node(scheme, "Orange.widgets.data.owoutliers.OWOutliers", "이상치 탐지 (Outliers)", (520, 250))
    n_pre = node(scheme, "Orange.widgets.data.owpreprocess.OWPreprocess", "정규화 전처리 (0~1 스케일)", (730, 250))
    n_tbl = node(scheme, "Orange.widgets.data.owtable.OWTable", "정제 완료 데이터 확인", (930, 250))
    note(scheme, (80, 35, 620, 50), "[12데과02-02] 결측치 대체 → 이상치 제거(Inliers) → 정규화 파이프라인 구축")
    scheme.add_link(SchemeLink(n_f, "Data", n_fs, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_imp, "Data"))
    scheme.add_link(SchemeLink(n_imp, "Data", n_out, "Data"))
    scheme.add_link(SchemeLink(n_out, "Inliers", n_pre, "Data"))
    scheme.add_link(SchemeLink(n_pre, "Preprocessed Data", n_tbl, "Data"))
    load_file_node(scheme, n_f, ds["04_health_preprocess"])
    wait_idle(app, scheme)

    def setup_impute(w):
        # Select Average/Most frequent method (index 1 or 2) so output has 0 missing values
        if hasattr(w, "default_method_index"):
            w.default_method_index = 1
            if hasattr(w, "commit"):
                try:
                    w.commit.now()
                except Exception:
                    pass

    grab_widget(app, scheme, n_imp, "04_impute.png", size=(820, 540), setup_fn=setup_impute, extra_wait_ms=900)
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_out, "04_outliers.png", size=(760, 480), extra_wait_ms=1100)
    grab_widget(app, scheme, n_pre, "04_preprocess.png", size=(860, 540))
    grab_canvas_and_save_ows(app, win, doc, scheme, "04_canvas.png", "04_health_preprocess_outliers.ows")

    # =========================================================================
    # 실습 05: 다변량 탐색적 데이터 분석(EDA) 심화
    # =========================================================================
    print("2-05) 실습 05 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "다변량 탐색적 데이터 분석(EDA) 심화"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (디지털습관·몰입)", (110, 260))
    n_cor = node(scheme, "Orange.widgets.data.owcorrelations.OWCorrelations", "상관계수 분석", (350, 100))
    n_vio = node(scheme, "Orange.widgets.visualize.owviolinplot.OWViolinPlot", "바이올린 플롯 (밀도·분포)", (350, 220))
    n_mos = node(scheme, "Orange.widgets.visualize.owmosaic.OWMosaicDisplay", "모자이크 디스플레이", (350, 340))
    n_hm = node(scheme, "Orange.widgets.visualize.owheatmap.OWHeatMap", "히트맵 (군집 패턴)", (350, 460))
    note(scheme, (90, 25, 480, 50), "[12데과02-03 / 12데과04-02] 연속형 상관관계와 다차원 범주 교차 분포 탐색")
    scheme.add_link(SchemeLink(n_f, "Data", n_cor, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_vio, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_mos, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_hm, "Data"))
    load_file_node(scheme, n_f, ds["05_multivariate_eda"])
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_cor, "05_correlations.png", size=(820, 540))
    grab_widget(app, scheme, n_vio, "05_violin.png", size=(960, 580))
    grab_widget(app, scheme, n_mos, "05_mosaic.png", size=(920, 580))
    grab_widget(app, scheme, n_hm, "05_heatmap.png", size=(960, 600))
    grab_canvas_and_save_ows(app, win, doc, scheme, "05_canvas.png", "05_multivariate_eda.ows")

    # =========================================================================
    # 실습 06: 통계적 선형회귀 vs 기계학습 회귀 비교
    # =========================================================================
    print("2-06) 실습 06 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "공공자전거 수요 예측 회귀 모델 비교"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (공공자전거 수요)", (110, 260))
    n_sc = node(scheme, "Orange.widgets.visualize.owscatterplot.OWScatterPlot", "회귀선 산점도 탐색", (330, 100))
    n_lr = node(scheme, "Orange.widgets.model.owlinearregression.OWLinearRegression", "선형회귀 모델", (330, 230))
    n_rf = node(scheme, "Orange.widgets.model.owrandomforest.OWRandomForest", "랜덤포레스트 회귀", (330, 350))
    n_knn = node(scheme, "Orange.widgets.model.owknn.OWKNNLearner", "kNN 회귀", (330, 470))
    n_coef = node(scheme, "Orange.widgets.data.owtable.OWTable", "회귀계수 확인 (Coefficients)", (570, 180))
    n_ev = node(scheme, "Orange.widgets.evaluate.owtestandscore.OWTestAndScore", "회귀 평가지표 (RMSE·R²)", (580, 350))
    note(scheme, (90, 25, 560, 50), "[12데과03-02] 통계적 선형회귀 계수 해석과 기계학습 회귀 모델 성능(RMSE, MAE, R²) 비교")
    scheme.add_link(SchemeLink(n_f, "Data", n_sc, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_lr, "Data"))
    scheme.add_link(SchemeLink(n_lr, "Coefficients", n_coef, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_ev, "Data"))
    scheme.add_link(SchemeLink(n_lr, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_rf, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_knn, "Learner", n_ev, "Learner"))
    load_file_node(scheme, n_f, ds["06_bike_regression"])
    wait_idle(app, scheme)

    def setup_reg_scatter(w):
        if w.data is not None:
            d = w.data.domain
            w.attr_x = d["기온(℃)"]
            w.attr_y = d["시간당대여량(대)"]
            w.attr_color = d["일사량(MJ/m2)"]
            w.set_attr_from_combo()
            w.graph.show_reg_line = True
            w.graph.update_regression_line()

    grab_widget(app, scheme, n_sc, "06_reg_scatter.png", size=(960, 580), setup_fn=setup_reg_scatter)
    grab_widget(app, scheme, n_coef, "06_linear_reg.png", size=(760, 420))
    grab_widget(app, scheme, n_ev, "06_reg_eval.png", size=(980, 540), setup_fn=fix_test_score_columns, extra_wait_ms=2500)
    grab_canvas_and_save_ows(app, win, doc, scheme, "06_canvas.png", "06_regression_bike_demand.ows")

    # =========================================================================
    # 실습 07: 장바구니 연관규칙 분석 (Frequent Itemsets & Association Rules)
    # =========================================================================
    print("2-07) 실습 07 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "학교매점 장바구니 연관규칙 마이닝"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (매점 구매이력)", (120, 240))
    n_fi = node(scheme, "orangecontrib.associate.widgets.owitemsets.OWItemsets", "빈발 항목집합 탐색", (370, 160))
    n_ar = node(scheme, "orangecontrib.associate.widgets.owassociate.OWAssociate", "연관규칙 (지지도·신뢰도·향상도)", (370, 320))
    note(scheme, (90, 45, 500, 50), "[12데과03-04] 품목 간 동시 구매 빈도와 연관규칙(Support, Confidence, Lift) 해석")
    scheme.add_link(SchemeLink(n_f, "Data", n_fi, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_ar, "Data"))
    load_file_node(scheme, n_f, ds["07_market_basket"])
    wait_idle(app, scheme)

    def trigger_assoc(w):
        if hasattr(w, "minSupport"):
            w.minSupport = 10
        if hasattr(w, "autoSend"):
            w.autoSend = True
        for mname in ("find_rules", "find_itemsets", "commit"):
            if hasattr(w, mname):
                fn = getattr(w, mname)
                try:
                    if hasattr(fn, "now"):
                        fn.now()
                    else:
                        fn()
                except Exception:
                    pass

    grab_widget(app, scheme, n_fi, "07_itemsets.png", size=(940, 560), setup_fn=trigger_assoc, extra_wait_ms=1200)
    grab_widget(app, scheme, n_ar, "07_assoc_rules.png", size=(1020, 580), setup_fn=trigger_assoc, extra_wait_ms=1200)
    grab_canvas_and_save_ows(app, win, doc, scheme, "07_canvas.png", "07_association_rules.ows")

    # =========================================================================
    # 실습 08: 스마트팜 핵심 속성 추출 (Rank & Select Columns)
    # =========================================================================
    print("2-08) 실습 08 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "스마트팜 데이터 핵심 속성(Feature) 추출"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (스마트팜 센서 6종)", (110, 240))
    n_rk = node(scheme, "Orange.widgets.data.owrank.OWRank", "속성 중요도 순위 (Rank)", (340, 160))
    n_sc = node(scheme, "Orange.widgets.data.owselectcolumns.OWSelectAttributes", "핵심 속성 선택", (340, 330))
    n_tr = node(scheme, "Orange.widgets.model.owtree.OWTreeLearner", "경량 의사결정나무", (570, 240))
    n_tv = node(scheme, "Orange.widgets.visualize.owtreeviewer.OWTreeGraph", "핵심 속성 분기 확인", (780, 240))
    note(scheme, (85, 45, 560, 50), "[12인기02-02] 정보이득(Info. gain)과 지니 감소량으로 불필요한 잡음 센서 변수를 제거")
    scheme.add_link(SchemeLink(n_f, "Data", n_rk, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_sc, "Data"))
    scheme.add_link(SchemeLink(n_rk, "Reduced Data", n_tr, "Data"))
    scheme.add_link(SchemeLink(n_tr, "Model", n_tv, "Tree"))
    load_file_node(scheme, n_f, ds["08_smartfarm_rank"])
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_rk, "08_rank.png", size=(880, 520), extra_wait_ms=1000)
    grab_widget(app, scheme, n_sc, "08_select_cols.png", size=(780, 520))
    grab_canvas_and_save_ows(app, win, doc, scheme, "08_canvas.png", "08_feature_ranking.ows")

    # =========================================================================
    # 실습 09: 지도학습 분류 4대 알고리즘 비교 및 정밀 평가 (대표 완성본)
    # =========================================================================
    print("2-09) 실습 09 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "지도학습 분류 알고리즘 비교와 모델 성능 평가"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (붓꽃 관측 데이터)", (95, 270))
    n_sp = node(scheme, "Orange.widgets.visualize.owscatterplot.OWScatterPlot", "산점도 (품종 분포)", (300, 95))
    n_tr = node(scheme, "Orange.widgets.model.owtree.OWTreeLearner", "의사결정나무", (300, 215))
    n_rf = node(scheme, "Orange.widgets.model.owrandomforest.OWRandomForest", "랜덤 포레스트", (300, 325))
    n_kn = node(scheme, "Orange.widgets.model.owknn.OWKNNLearner", "k-최근접 이웃(kNN)", (300, 435))
    n_sv = node(scheme, "Orange.widgets.model.owsvm.OWSVM", "서포트 벡터 머신(SVM)", (300, 545))
    n_tv = node(scheme, "Orange.widgets.visualize.owtreeviewer.OWTreeGraph", "나무 시각화 (규칙 해석)", (550, 175))
    n_ev = node(scheme, "Orange.widgets.evaluate.owtestandscore.OWTestAndScore", "교차검증 성능 비교", (555, 365))
    n_cm = node(scheme, "Orange.widgets.evaluate.owconfusionmatrix.OWConfusionMatrix", "혼동행렬 (오분류 분석)", (795, 290))
    n_rc = node(scheme, "Orange.widgets.evaluate.owrocanalysis.OWROCAnalysis", "ROC 곡선 분석", (795, 445))
    note(scheme, (75, 20, 650, 50), "[12인기02-03 / 12인기02-04] 4종 분류 알고리즘의 교차검증(AUC·CA·F1) 비교 및 혼동행렬·ROC 평가")
    scheme.add_link(SchemeLink(n_f, "Data", n_sp, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_tr, "Data"))
    scheme.add_link(SchemeLink(n_tr, "Model", n_tv, "Tree"))
    scheme.add_link(SchemeLink(n_f, "Data", n_ev, "Data"))
    scheme.add_link(SchemeLink(n_tr, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_rf, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_kn, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_sv, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_ev, "Evaluation Results", n_cm, "Evaluation Results"))
    scheme.add_link(SchemeLink(n_ev, "Evaluation Results", n_rc, "Evaluation Results"))
    load_file_node(scheme, n_f, ds["09_iris_ko"])
    wait_idle(app, scheme)

    def setup_iris_sp(w):
        if w.data is not None:
            d = w.data.domain
            w.attr_x = d["꽃잎길이(cm)"]
            w.attr_y = d["꽃잎너비(cm)"]
            w.attr_color = d.class_var
            w.set_attr_from_combo()
            w.graph.show_reg_line = False
            w.graph.update_regression_line()

    grab_widget(app, scheme, n_sp, "09_scatter.png", size=(980, 620), setup_fn=setup_iris_sp)
    grab_widget(app, scheme, n_tv, "09_tree_viewer.png", size=(1040, 640))
    grab_widget(app, scheme, n_ev, "09_test_score.png", size=(980, 580), setup_fn=fix_test_score_columns, extra_wait_ms=2800)
    grab_widget(app, scheme, n_cm, "09_confusion_matrix.png", size=(760, 480))
    grab_widget(app, scheme, n_rc, "09_roc.png", size=(880, 580))
    grab_canvas_and_save_ows(app, win, doc, scheme, "09_canvas.png", "09_supervised_classification.ows")

    # =========================================================================
    # 실습 10: 비지도학습 군집화 (k-Means 실루엣 & 계층적 군집 덴드로그램)
    # =========================================================================
    print("2-10) 실습 10 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "지자체 에너지·탄소배출 비지도 군집 분석"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (시군구 탄소·에너지)", (110, 250))
    n_km = node(scheme, "Orange.widgets.unsupervised.owkmeans.OWKMeans", "k-평균 군집화 (실루엣 k탐색)", (350, 160))
    n_sil = node(scheme, "Orange.widgets.visualize.owsilhouetteplot.OWSilhouettePlot", "실루엣 플롯 (군집 응집도)", (600, 160))
    n_dst = node(scheme, "Orange.widgets.unsupervised.owdistances.OWDistances", "유클리드 거리 행렬", (350, 350))
    n_hc = node(scheme, "Orange.widgets.unsupervised.owhierarchicalclustering.OWHierarchicalClustering", "계층적 군집 (덴드로그램)", (600, 350))
    note(scheme, (85, 40, 600, 50), "[12데과03-03 / 12인기02-03] 정답 라벨 없이 유사도를 측정하여 최적 군집 수(k=3) 도출")
    scheme.add_link(SchemeLink(n_f, "Data", n_km, "Data"))
    scheme.add_link(SchemeLink(n_km, "Data", n_sil, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_dst, "Data"))
    scheme.add_link(SchemeLink(n_dst, "Distances", n_hc, "Distances"))
    load_file_node(scheme, n_f, ds["10_carbon_cluster"])
    wait_idle(app, scheme)

    def setup_kmeans_range(w):
        if hasattr(w, "auto_clusters"):
            w.auto_clusters = True
            if hasattr(w, "run"):
                try:
                    w.run()
                except Exception:
                    pass

    grab_widget(app, scheme, n_km, "10_kmeans.png", size=(760, 540), setup_fn=setup_kmeans_range, extra_wait_ms=1400)
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_sil, "10_silhouette.png", size=(900, 620), extra_wait_ms=900)
    grab_widget(app, scheme, n_hc, "10_dendrogram.png", size=(960, 620), extra_wait_ms=900)
    grab_canvas_and_save_ows(app, win, doc, scheme, "10_canvas.png", "10_unsupervised_clustering.ows")

    # =========================================================================
    # 실습 11: 비지도 차원축소 (PCA, t-SNE, MDS)
    # =========================================================================
    print("2-11) 실습 11 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "고차원 음향 데이터의 비지도 차원축소 시각화"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (8차원 음향특성)", (110, 250))
    n_pca = node(scheme, "Orange.widgets.unsupervised.owpca.OWPCA", "주성분 분석 (PCA)", (350, 120))
    n_psp = node(scheme, "Orange.widgets.visualize.owscatterplot.OWScatterPlot", "PCA 주성분 평면(PC1·PC2)", (600, 120))
    n_tsn = node(scheme, "Orange.widgets.unsupervised.owtsne.OWtSNE", "t-SNE 비선형 임베딩", (350, 260))
    n_dst = node(scheme, "Orange.widgets.unsupervised.owdistances.OWDistances", "특성 거리 계산", (350, 400))
    n_mds = node(scheme, "Orange.widgets.unsupervised.owmds.OWMDS", "다차원 척도법 (MDS)", (600, 400))
    note(scheme, (85, 30, 580, 50), "8개의 음향 변수를 정보 손실을 최소화하며 2차원으로 압축해 장르 군집을 시각적으로 발견")
    scheme.add_link(SchemeLink(n_f, "Data", n_pca, "Data"))
    scheme.add_link(SchemeLink(n_pca, "Transformed Data", n_psp, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_tsn, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_dst, "Data"))
    scheme.add_link(SchemeLink(n_dst, "Distances", n_mds, "Distances"))
    load_file_node(scheme, n_f, ds["11_music_dimred"])
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_pca, "11_pca.png", size=(920, 580), extra_wait_ms=900)
    grab_widget(app, scheme, n_tsn, "11_tsne.png", size=(940, 600), extra_wait_ms=2600)
    grab_widget(app, scheme, n_mds, "11_mds.png", size=(940, 600), extra_wait_ms=2200)
    grab_canvas_and_save_ows(app, win, doc, scheme, "11_canvas.png", "11_dimensionality_reduction.ows")

    # =========================================================================
    # 실습 12: 인공신경망(MLP)과 설명가능 AI·SDGs 적조 예측 프로젝트
    # =========================================================================
    print("2-12) 실습 12 캡처 실행 중...")
    doc, scheme = reset_scheme(app, win)
    scheme.title = "SDGs 해양 생태계 보호를 위한 인공신경망 적조 예측"
    n_f = node(scheme, "Orange.widgets.data.owfile.OWFile", "파일 (해양수질·적조 데이터)", (105, 255))
    n_nn = node(scheme, "Orange.widgets.model.owneuralnetwork.OWNNLearner", "인공신경망 (다층 퍼셉트론)", (340, 150))
    n_lg = node(scheme, "Orange.widgets.model.owlogisticregression.OWLogisticRegression", "로지스틱 회귀", (340, 290))
    n_nm = node(scheme, "Orange.widgets.visualize.ownomogram.OWNomogram", "노모그램 (설명가능 AI)", (580, 180))
    n_ev = node(scheme, "Orange.widgets.evaluate.owtestandscore.OWTestAndScore", "신경망 성능 검증", (580, 320))
    n_pr = node(scheme, "Orange.widgets.evaluate.owpredictions.OWPredictions", "적조 발생 확률 예측", (580, 455))
    note(scheme, (80, 30, 620, 50), "[12인기02-05 / 12인기04-01] 은닉층 인공신경망(MLP) 학습과 노모그램 기반 변수 영향력 해석")
    scheme.add_link(SchemeLink(n_f, "Data", n_nn, "Data"))
    scheme.add_link(SchemeLink(n_f, "Data", n_lg, "Data"))
    scheme.add_link(SchemeLink(n_lg, "Model", n_nm, "Classifier"))
    scheme.add_link(SchemeLink(n_f, "Data", n_ev, "Data"))
    scheme.add_link(SchemeLink(n_nn, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_lg, "Learner", n_ev, "Learner"))
    scheme.add_link(SchemeLink(n_f, "Data", n_pr, "Data"))
    scheme.add_link(SchemeLink(n_nn, "Model", n_pr, "Predictors"))
    load_file_node(scheme, n_f, ds["12_sdg_ocean"])
    wait_idle(app, scheme)
    grab_widget(app, scheme, n_nn, "12_mlp_config.png", size=(520, 480))
    grab_widget(app, scheme, n_nm, "12_nomogram.png", size=(940, 600), extra_wait_ms=1000)
    grab_widget(app, scheme, n_ev, "12_nn_eval.png", size=(960, 520), setup_fn=fix_test_score_columns, extra_wait_ms=2600)
    grab_widget(app, scheme, n_pr, "12_sdg_predictions.png", size=(980, 560))
    grab_canvas_and_save_ows(app, win, doc, scheme, "12_canvas.png", "12_neural_net_xai_sdgs.ows")

    print("\n=== 총 12개 워크플로 및 전체 위젯·캔버스 캡처 완료! ===")
    win.setWindowModified(False)
    scheme.clear()
    wait_events(app, 200)
    os._exit(0)


if __name__ == "__main__":
    main()
