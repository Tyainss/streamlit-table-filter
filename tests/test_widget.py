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
    app.checkbox[1].check()
    assert_selection(select_rows(app, [1]), "[1]")
    assert app.dataframe[0].proto.id == grid_id
    assert app.dataframe[0].proto.selection_default == ""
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


@pytest.mark.parametrize("hidden_column", ["secret", 3])
def test_search_matches_displayed_values_and_preserves_hidden_selection(hidden_column):
    column_config = {hidden_column: None}
    app = AppTest.from_string(f"""
import pandas as pd
import streamlit as st
from streamlit_table_filter import table_filter

frame = pd.DataFrame({{
    "id": ["hidden", "b", "c"], "name": ["Zed", "a[1", "C"],
    "metric": [42, 3, 42], "secret": ["private"] * 3,
}})
selected = table_filter(
    frame, key="countries", id_column="id", display_columns=["name", "metric", "secret"],
    column_config={column_config!r}, initial_selection=["hidden", "b"], search=True,
)
st.text(str(selected))
""").run(timeout=APP_START_TIMEOUT)
    search = app.text_input[0]
    assert_selection(search.set_value("  A[  ").run(), "['hidden', 'b']")
    assert app.dataframe[0].value["name"].tolist() == ["a[1"]
    assert app.caption[-1].value == "1 of 1 matches selected"
    assert_selection(select_rows(app, []), "['hidden']")
    assert_selection(app.text_input[0].set_value("42").run(), "['hidden']")
    assert app.dataframe[0].value["name"].tolist() == ["Zed", "C"]
    assert_selection(select_rows(app, [0, 1]), "['hidden', 'c']")
    for query in ("hidden", "private", "missing"):
        assert_selection(app.text_input[0].set_value(query).run(), "['hidden', 'c']")
        assert not app.dataframe
        assert app.caption[-1].value == "0 of 0 matches selected"
    assert_selection(app.text_input[0].set_value("").run(), "['hidden', 'c']")
    assert app.caption[-1].value == "2 of 3 selected"


def test_formatted_list_search_returns_ids_and_count_flags_are_independent():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import table_filter

global_count = st.checkbox("Global count")
match_count = st.checkbox("Match count", value=True)
st.text(str(table_filter(
    [2, 1], key="values", search=True, format_func=lambda value: f"Item #{value}",
    show_selection_count=global_count, show_search_count=match_count,
)))
""").run(timeout=APP_START_TIMEOUT)
    assert not app.caption
    assert_selection(app.text_input[0].set_value("ITEM #1").run(), "[2, 1]")
    assert app.dataframe[0].value["Value"].tolist() == ["Item #1"]
    assert [caption.value for caption in app.caption] == ["1 of 1 matches selected"]
    assert_selection(select_rows(app, []), "[2]")
    app.checkbox[0].check().run()
    app.checkbox[1].uncheck().run()
    assert [caption.value for caption in app.caption] == ["1 of 2 selected"]


def test_setter_before_render_and_replacement_of_remembered_ids():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import (
    get_table_filter_selection, reset_table_filter, set_table_filter_selection, table_filter,
)

if "seeded" not in st.session_state:
    set_table_filter_selection("cities", ["B", "D"])
    st.session_state.seeded = True
st.text(str(get_table_filter_selection("cities")))
mode = st.selectbox("Options", ["base", "expanded", "empty"])
options = {"base": ["A", "B"], "expanded": ["A", "D", "E"], "empty": []}
st.button("Preset", on_click=set_table_filter_selection, args=("cities", ["B", "F"]))
st.button("Clear", on_click=set_table_filter_selection, args=("cities", []))
st.button("Reset", on_click=reset_table_filter, args=("cities",))
st.text(str(table_filter(options[mode], key="cities", initial_selection=["A"])))
""").run(timeout=APP_START_TIMEOUT)
    assert_selection(app, "None", "['B']")
    assert_selection(app.selectbox[0].select("expanded").run(), "['B']", "['D', 'E']")
    assert_selection(app.button[0].click().run(), "[]", "[]")
    assert_selection(app.selectbox[0].select("base").run(), "[]", "['B']")
    assert_selection(app.button[1].click().run(), "[]", "[]")
    assert_selection(app.selectbox[0].select("expanded").run(), "[]", "[]")
    assert_selection(app.button[2].click().run(), "None", "['A']")
    assert_selection(app.selectbox[0].select("empty").run(), "['A']", "[]")
    assert_selection(app.run(), "[]", "[]")


def test_setter_reseeds_native_selection_on_the_same_rows():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import set_table_filter_selection, table_filter
st.button("Preset", on_click=set_table_filter_selection, args=("items", [2]))
st.text(str(table_filter([1, 2], key="items")))
""").run(timeout=APP_START_TIMEOUT)
    grid_id = app.dataframe[0].proto.id
    assert_selection(app.button[0].click().run(), "[2]")
    assert app.dataframe[0].proto.id != grid_id
    assert json.loads(app.dataframe[0].proto.selection_default)["selection"][
        "rows"
    ] == [1]
    assert_selection(select_rows(app, [0]), "[1]")


def test_native_grid_restores_selection_when_filter_returns():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import table_filter

if st.checkbox("Show filter", value=True):
    st.text(str(table_filter([1, 2], key="items")))
""").run(timeout=APP_START_TIMEOUT)
    assert_selection(select_rows(app, [1]), "[2]")
    grid_id = app.dataframe[0].proto.id
    assert app.dataframe[0].proto.selection_default == ""

    app.checkbox[0].uncheck().run()
    assert not app.dataframe
    assert_selection(app.checkbox[0].check().run(), "[2]")
    assert app.dataframe[0].proto.id != grid_id
    assert json.loads(app.dataframe[0].proto.selection_default)["selection"][
        "rows"
    ] == [1]


def test_callback_runs_before_rerun_only_for_changed_user_selection():
    app = AppTest.from_string("""
import streamlit as st
from streamlit_table_filter import (
    get_table_filter_selection, reset_table_filter, set_table_filter_selection, table_filter,
)

def changed(label, *, suffix):
    st.session_state.events.append((label, get_table_filter_selection("cities"), suffix))

if "events" not in st.session_state:
    st.session_state.events = []
st.text(str(st.session_state.events))
extra = st.checkbox("Add an option")
st.button("Preset", on_click=set_table_filter_selection, args=("cities", ["Madrid"]))
st.button("Reset", on_click=reset_table_filter, args=("cities",))
options = ["Lisbon", "Madrid", "Porto"] if extra else ["Lisbon", "Madrid"]
st.text(str(table_filter(
    options, key="cities", search=True, on_change=changed,
    args=("selection",), kwargs={"suffix": "done"},
)))
""").run(timeout=APP_START_TIMEOUT)
    assert_selection(app, "[]", "['Lisbon', 'Madrid']")
    assert_selection(
        app.text_input[0].set_value("Lisbon").run(), "[]", "['Lisbon', 'Madrid']"
    )
    assert_selection(select_rows(app, [0]), "[]", "['Lisbon', 'Madrid']")
    event = "[('selection', ['Madrid'], 'done')]"
    assert_selection(select_rows(app, []), event, "['Madrid']")
    assert_selection(select_rows(app, []), event, "['Madrid']")
    assert_selection(app.checkbox[0].check().run(), event, "['Madrid', 'Porto']")
    assert_selection(app.button[0].click().run(), event, "['Madrid']")
    assert_selection(
        app.button[1].click().run(), event, "['Lisbon', 'Madrid', 'Porto']"
    )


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
