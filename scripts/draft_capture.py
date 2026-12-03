import os
import sys
import time
import numpy as np

from AnyQt.QtCore import Qt, QTimer, QRectF, QPointF
from AnyQt.QtGui import QFont, QPalette
import pyqtgraph

import Orange
from Orange.data import Table, Domain, ContinuousVariable, DiscreteVariable, StringVariable
from orangecanvas.main import Main
from orangecanvas import config as canvasconfig
from orangecanvas.registry import WidgetRegistry, set_global_registry
from orangecanvas.registry.qt import QtRegistryHandler
from orangecanvas.scheme import SchemeNode, SchemeLink, SchemeTextAnnotation, SchemeArrowAnnotation
from Orange.canvas.__main__ import OMain
from Orange.canvas.mainwindow import MainWindow

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 저장소 맨 위 폴더
DATASET_DIR = os.path.join(BASE_DIR, "public", "datasets")
WORKFLOW_DIR = os.path.join(BASE_DIR, "public", "workflows")
CAPTURE_DIR = os.path.join(BASE_DIR, "public", "assets", "captures")


def create_korean_iris_dataset():
    iris = Table("iris")
    f1 = ContinuousVariable("꽃받침길이(cm)", number_of_decimals=1)
    f2 = ContinuousVariable("꽃받침너비(cm)", number_of_decimals=1)
    f3 = ContinuousVariable("꽃잎길이(cm)", number_of_decimals=1)
    f4 = ContinuousVariable("꽃잎너비(cm)", number_of_decimals=1)
    cls = DiscreteVariable("붓꽃품종", values=["세토사", "버시컬러", "버지니카"])
    meta_cls = StringVariable("관측모둠")

    domain = Domain([f1, f2, f3, f4], cls, metas=[meta_cls])
    X = iris.X.copy()
    Y = iris.Y.copy()
    metas = np.array([[f"{(i % 6) + 1}모둠"] for i in range(len(iris))], dtype=object)

    ko_table = Table.from_numpy(domain, X, Y, metas=metas)
    tab_path = os.path.join(DATASET_DIR, "school_iris_ko.tab")
    csv_path = os.path.join(DATASET_DIR, "school_iris_ko.csv")
    ko_table.save(tab_path)
    ko_table.save(csv_path)
    return tab_path, csv_path


def wait_events(app, ms=800):
    deadline = time.time() + (ms / 1000.0)
    while time.time() < deadline:
        app.processEvents()
        time.sleep(0.03)


def wait_workflow_idle(app, scheme, timeout=15.0):
    sm = scheme.signal_manager
    start = time.time()
    while time.time() - start < timeout:
        app.processEvents()
        pending = sm.has_pending()
        blocking = sm.blocking_nodes()
        if not pending and not blocking:
            # Give async tasks (like Test & Score ThreadExecutor) extra time
            wait_events(app, 600)
            if not sm.has_pending() and not sm.blocking_nodes():
                break
        time.sleep(0.05)
    wait_events(app, 800)


def main():
    os.makedirs(DATASET_DIR, exist_ok=True)
    os.makedirs(WORKFLOW_DIR, exist_ok=True)
    os.makedirs(CAPTURE_DIR, exist_ok=True)

    tab_path, csv_path = create_korean_iris_dataset()
    print("Created dataset:", tab_path)

    omain = OMain()
    omain.parse_arguments(["orange-canvas", "--no-splash", "--no-welcome"])
    omain.activate_default_config()
    pyqtgraph.setConfigOption("exitCleanup", False)
    omain.setup_application()

    app = omain.application
    # Ensure clean Korean font across Qt and PyQtGraph
    ko_font = QFont("Malgun Gothic", 9)
    app.setFont(ko_font)

    registry = WidgetRegistry()
    handler = QtRegistryHandler(registry=registry)
    wd = omain.config.widget_discovery(handler)
    wd.run(omain.config.widgets_entry_points())
    set_global_registry(registry)

    win = MainWindow()
    win.set_widget_registry(registry)
    win.resize(1380, 820)
    win.setWindowTitle("Orange 3 - [초안 검증] 탐색적 데이터 분석과 의사결정나무 분류 실습")
    win.show()
    wait_events(app, 600)

    doc = win.current_document()
    scheme = doc.scheme()
    scheme.title = "붓꽃 데이터 탐색적 분석 및 의사결정나무 지도학습"
    scheme.description = "2022 개정 교육과정 정보·인공지능 기초·데이터 과학 대표 실습 워크플로"

    def add_node(qname, title, pos):
        desc = registry.widget(qname)
        node = SchemeNode(desc, title=title, position=pos)
        scheme.add_node(node)
        return node

    n_file = add_node("Orange.widgets.data.owfile.OWFile", "파일 (붓꽃 데이터)", (110, 240))
    n_table = add_node("Orange.widgets.data.owtable.OWTable", "데이터 테이블", (310, 110))
    n_scatter = add_node("Orange.widgets.visualize.owscatterplot.OWScatterPlot", "산점도 (탐색적 분석)", (310, 250))
    n_tree = add_node("Orange.widgets.model.owtree.OWTreeLearner", "의사결정나무 (모델)", (310, 410))
    n_tree_view = add_node("Orange.widgets.visualize.owtreeviewer.OWTreeGraph", "나무 시각화 (규칙 해석)", (540, 350))
    n_eval = add_node("Orange.widgets.evaluate.owtestandscore.OWTestAndScore", "교차검증 성능평가", (540, 500))
    n_cm = add_node("Orange.widgets.evaluate.owconfusionmatrix.OWConfusionMatrix", "혼동행렬 (오분류 확인)", (760, 500))

    # Add annotations in Korean
    ann1 = SchemeTextAnnotation(
        (70, 40, 220, 55),
        "① 데이터 준비\n학교 생태정원 붓꽃 관측 데이터(150건)",
        content_type="text/plain",
        font={"family": "Malgun Gothic", "size": 12}
    )
    ann2 = SchemeTextAnnotation(
        (260, 20, 230, 55),
        "② 탐색적 데이터 분석 (EDA)\n속성 분포와 품종별 군집 경향 확인",
        content_type="text/plain",
        font={"family": "Malgun Gothic", "size": 12}
    )
    ann3 = SchemeTextAnnotation(
        (490, 255, 290, 60),
        "③ 지도학습 분류 모델링 및 평가\n의사결정나무 분기 규칙 해석 및 교차검증",
        content_type="text/plain",
        font={"family": "Malgun Gothic", "size": 12}
    )
    scheme.add_annotation(ann1)
    scheme.add_annotation(ann2)
    scheme.add_annotation(ann3)

    # Links
    scheme.add_link(SchemeLink(n_file, "Data", n_table, "Data"))
    scheme.add_link(SchemeLink(n_file, "Data", n_scatter, "Data"))
    scheme.add_link(SchemeLink(n_file, "Data", n_tree, "Data"))
    scheme.add_link(SchemeLink(n_tree, "Model", n_tree_view, "Tree"))
    scheme.add_link(SchemeLink(n_file, "Data", n_eval, "Data"))
    scheme.add_link(SchemeLink(n_tree, "Learner", n_eval, "Learner"))
    scheme.add_link(SchemeLink(n_eval, "Evaluation Results", n_cm, "Evaluation Results"))

    wait_events(app, 500)

    # Configure File widget to load Korean dataset
    w_file = scheme.widget_for_node(n_file)
    w_file.add_path(tab_path)
    w_file.source = w_file.LOCAL_FILE
    w_file.load_data()

    wait_workflow_idle(app, scheme)

    # Configure Scatter Plot axes to petal length vs petal width for clear visual separation
    w_scatter = scheme.widget_for_node(n_scatter)
    w_scatter.resize(980, 660)
    w_scatter.show()
    w_scatter.raise_()
    wait_events(app, 600)
    if w_scatter.data is not None:
        dom = w_scatter.data.domain
        w_scatter.attr_x = dom["꽃잎길이(cm)"]
        w_scatter.attr_y = dom["꽃잎너비(cm)"]
        w_scatter.attr_color = dom.class_var
        w_scatter.set_attr_from_combo()
    wait_events(app, 800)
    w_scatter.grab().save(os.path.join(CAPTURE_DIR, "draft_scatter.png"))
    w_scatter.hide()

    # Capture Data Table
    w_table = scheme.widget_for_node(n_table)
    w_table.resize(940, 600)
    w_table.show()
    w_table.raise_()
    wait_events(app, 700)
    w_table.grab().save(os.path.join(CAPTURE_DIR, "draft_table.png"))
    w_table.hide()

    # Capture Tree Viewer
    w_tree_view = scheme.widget_for_node(n_tree_view)
    w_tree_view.resize(1060, 680)
    w_tree_view.show()
    w_tree_view.raise_()
    wait_events(app, 900)
    w_tree_view.grab().save(os.path.join(CAPTURE_DIR, "draft_tree_viewer.png"))
    w_tree_view.hide()

    # Capture Test and Score (wait extra for cross validation thread)
    w_eval = scheme.widget_for_node(n_eval)
    w_eval.resize(980, 560)
    w_eval.show()
    w_eval.raise_()
    for _ in range(30):
        wait_events(app, 200)
    w_eval.grab().save(os.path.join(CAPTURE_DIR, "draft_test_score.png"))
    w_eval.hide()

    # Capture Confusion Matrix
    w_cm = scheme.widget_for_node(n_cm)
    w_cm.resize(860, 580)
    w_cm.show()
    w_cm.raise_()
    wait_events(app, 800)
    w_cm.grab().save(os.path.join(CAPTURE_DIR, "draft_confusion_matrix.png"))
    w_cm.hide()

    # Capture Main Canvas Window
    win.raise_()
    wait_events(app, 800)
    win.grab().save(os.path.join(CAPTURE_DIR, "draft_canvas.png"))

    # Save workflow .ows
    scheme.sync_node_properties()
    ows_path = os.path.join(WORKFLOW_DIR, "draft_iris_eda_tree.ows")
    with open(ows_path, "wb") as f:
        scheme.save_to(f, pretty=True, pickle_fallback=True)
    print("Saved workflow:", ows_path)
    print("All draft captures completed successfully!")

    win.setWindowModified(False)
    scheme.clear()
    wait_events(app, 200)
    os._exit(0)


if __name__ == "__main__":
    main()
