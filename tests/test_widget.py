import json
from importlib import import_module

import pytest
from streamlit.testing.v1 import AppTest

APP_START_TIMEOUT = 30


@pytest.fixture(scope="module", autouse=True)
def load_widget_package():
    import_module("streamlit_table_filter")


def test_native_selection_reset_and_dynamic_options():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import reset_table_filter, table_filter

mode = st.selectbox("Options", ["original", "changed", "empty", "new"])
options = {
    "original": ["DE", "PT"], "changed": ["PT", "FR"],
    "empty": [], "new": ["PT", "ES"],
}
st.button("Reset", on_click=reset_table_filter, args=("countries",))
selected = table_filter(
    options[mode], key="countries", initial_selection=["DE"], select_new_options=False
)
st.text(str(selected))
st.text(str(table_filter(["rock"], key="genres")))
""").run(timeout=APP_START_TIMEOUT)

    assert_selection(app, "['DE']", "['rock']")
    assert_selection(select_rows(app, [1]), "['PT']", "['rock']")
    assert_selection(app.selectbox[0].select("changed").run(), "['PT']", "['rock']")
    assert_selection(app.selectbox[0].select("empty").run(), "[]", "['rock']")
    assert app.caption[0].value == "No options available."
    assert_selection(app.selectbox[0].select("original").run(), "['PT']", "['rock']")
    assert_selection(app.button[0].click().run(), "['DE']", "['rock']")
    assert_selection(app.selectbox[0].select("new").run(), "[]", "['rock']")


def test_native_grid_rebuilds_for_reordered_ids_and_reuses_for_metrics():
    app = AppTest.from_string("""
import pandas as pd
import streamlit as st
from streamlit_table_filter import table_filter

reorder = st.checkbox("Reorder")
metrics = st.checkbox("Update metrics")
frame = pd.DataFrame({"id": [2, 1], "label": ["Rock", "Soul"], "plays": [2, 1]})
if metrics:
    frame["plays"] *= 2
if reorder:
    frame = frame.iloc[::-1]
selected = table_filter(
    frame, key="genres", id_column="id", display_columns=["label", "plays"]
)
st.text(str(selected))
""").run(timeout=APP_START_TIMEOUT)

    assert_selection(app, "[2, 1]")
    assert app.dataframe[0].value.columns.tolist() == ["label", "plays"]
    grid_id = app.dataframe[0].proto.id
    assert_selection(select_rows(app, [1]), "[1]")
    assert_selection(app.checkbox[1].check().run(), "[1]")
    assert app.dataframe[0].proto.id == grid_id
    assert app.dataframe[0].value["plays"].tolist() == [4, 2]
    assert_selection(app.checkbox[0].check().run(), "[1]")
    assert app.dataframe[0].proto.id != grid_id
    assert app.dataframe[0].value["label"].tolist() == ["Soul", "Rock"]
    assert_selection(select_rows(app, [0, 1]), "[1, 2]")


def test_native_dimensions_count_and_new_options_default():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import table_filter

more = st.checkbox("More options")
options = ["DE", "PT", "ES"] if more else ["DE", "PT"]
st.text(str(table_filter(
    options, key="countries", width="content", height=150, row_height=24
)))
""").run(timeout=APP_START_TIMEOUT)
    assert_selection(app, "['DE', 'PT']")
    assert app.caption[0].value == "2 of 2 selected"
    assert_selection(select_rows(app, []), "[]")
    assert app.caption[0].value == "0 of 2 selected"
    assert_selection(app.checkbox[0].check().run(), "['ES']")


@pytest.mark.parametrize("polars", [False, True])
def test_dataframe_with_no_display_columns_retains_raw_ids(polars):
    library = "polars" if polars else "pandas"
    pytest.importorskip(library)
    app = AppTest.from_string(f"""
import {library} as frame_lib
import streamlit as st
from streamlit_table_filter import table_filter

frame = frame_lib.DataFrame({{"id": [7, 2]}})
selected = table_filter(
    frame, key="genres", id_column="id", display_columns=[], initial_selection=[]
)
st.text(str(selected))
""").run(timeout=APP_START_TIMEOUT)
    assert_selection(app, "[]")
    assert app.dataframe[0].value.shape == (2, 1)
    assert_selection(select_rows(app, [1]), "[2]")


def assert_selection(app, *expected):
    assert not app.exception
    assert [element.value for element in app.text] == list(expected)


def select_rows(app, rows):
    # AppTest has no dataframe selection interaction. Send native widget state.
    states = app._tree.get_widget_states()
    state = states.widgets.add(id=app.dataframe[0].proto.id)
    state.string_value = json.dumps(
        {"selection": {"rows": rows, "columns": [], "cells": []}}
    )
    return app._run(states)
