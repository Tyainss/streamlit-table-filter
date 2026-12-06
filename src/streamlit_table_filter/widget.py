from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, Any, Literal
from uuid import uuid4

import pandas as pd
import streamlit as st

if TYPE_CHECKING:
    from polars import DataFrame as PolarsDataFrame


@dataclass
class _FilterState:
    option_ids: list[Hashable] | None
    selection: dict[Hashable, bool]
    displayed_ids: tuple[Hashable, ...] = ()
    grid_key: str = ""


def get_table_filter_selection(key: str) -> list[Hashable] | None:
    """Return selected IDs from the latest render, or None before rendering."""
    state = st.session_state.get(_state_key(key))
    if state is None or state.option_ids is None:
        return None
    return _selected_options(state)


def set_table_filter_selection(key: str, selected_ids: Sequence[Hashable]) -> None:
    """Replace the remembered selection, including IDs that aren't available."""
    state_key = _state_key(key)
    selected = set(selected_ids)
    state = st.session_state.get(state_key)
    if state is None:
        st.session_state[state_key] = _FilterState(None, dict.fromkeys(selected, True))
        return

    if any(
        state.selection[option_id] != (option_id in selected)
        for option_id in state.displayed_ids
    ):
        state.grid_key = ""
    state.selection = dict.fromkeys(state.selection, False)
    state.selection.update(dict.fromkeys(selected, True))


def _selected_options(state: _FilterState) -> list[Hashable]:
    return [
        option_id for option_id in state.option_ids or () if state.selection[option_id]
    ]


def reset_table_filter(key: str) -> None:
    """Start from the initial selection the next time the filter renders."""
    st.session_state.pop(_state_key(key), None)


def table_filter(
    options: list[Hashable] | pd.DataFrame | PolarsDataFrame,
    *,
    key: str,
    id_column: str | None = None,
    display_columns: Sequence[str] | None = None,
    label: str | None = None,
    initial_selection: Sequence[Hashable] | None = None,
    column_config: Mapping[str | int, Any] | None = None,
    width: int | Literal["stretch", "content"] | None = None,
    height: int | Literal["auto", "content", "stretch"] | None = None,
    row_height: int | None = None,
    select_new_options: bool = True,
    search: bool = False,
    show_selection_count: bool = True,
    show_search_count: bool = True,
    format_func: Callable[[Hashable], str] | None = None,
    on_change: Callable[..., None] | None = None,
    args: tuple[Any, ...] | None = None,
    kwargs: Mapping[str, Any] | None = None,
) -> list[Hashable]:
    """Render a checkbox table and return the selected IDs in input order."""
    option_ids, display = _prepare_options(options, id_column, display_columns)
    _validate_ids(option_ids)

    state_key = _state_key(key)
    state = st.session_state.get(state_key)
    if state is None:
        initial = None if initial_selection is None else set(initial_selection)
        state = _FilterState(
            option_ids,
            {
                option_id: initial is None or option_id in initial
                for option_id in option_ids
            },
        )
        st.session_state[state_key] = state
    elif state.option_ids != option_ids:
        for option_id in option_ids:
            state.selection.setdefault(
                option_id, select_new_options if state.option_ids is not None else False
            )
        state.option_ids = option_ids

    selected = _selected_options(state)
    config = dict(column_config or {})
    if isinstance(options, list):
        if label is not None:
            config.setdefault("Value", label)
        if format_func is not None:
            display["Value"] = [format_func(option_id) for option_id in option_ids]

    query = ""
    if search:
        query = (
            st.text_input(
                "Search options",
                key=f"{state_key}:search",
                placeholder="Search options",
                label_visibility="collapsed",
            )
            .strip()
            .casefold()
        )

    displayed_ids = tuple(option_ids)
    if query and option_ids:
        matches = _matching_rows(display, config, query)
        displayed_ids = tuple(option_ids[index] for index in matches)
        display = display.iloc[matches].reset_index(drop=True)

    if displayed_ids:
        _render_grid(
            state,
            state_key,
            displayed_ids,
            display,
            config,
            width,
            height,
            row_height,
            on_change,
            args,
            kwargs,
        )
    else:
        state.displayed_ids = ()
        state.grid_key = ""
        st.caption("No matching options." if option_ids else "No options available.")

    if (show_selection_count and (query or option_ids)) or (
        show_search_count and query
    ):
        with st.container(gap=None):
            if show_selection_count:
                st.caption(f"{len(selected)} of {len(option_ids)} selected")
            if show_search_count and query:
                count = sum(state.selection[option_id] for option_id in displayed_ids)
                st.caption(f"{count} of {len(displayed_ids)} matches selected")
    return selected


def _matching_rows(
    display: pd.DataFrame, config: Mapping[str | int, Any], query: str
) -> list[int]:
    matches = pd.Series(False, index=display.index)
    # Streamlit counts the index as position 0, even when it is hidden.
    for position, column in enumerate(display.columns, start=1):
        if config.get(str(column), True) is None or config.get(position, True) is None:
            continue
        text = display[column].astype("string").str.casefold()
        matches |= text.str.contains(query, regex=False, na=False)
    return matches.to_numpy().nonzero()[0].tolist()


def _state_key(key: str) -> str:
    return f"streamlit_table_filter:native_state:{key}"


def _render_grid(
    state: _FilterState,
    state_key: str,
    displayed_ids: tuple[Hashable, ...],
    display: pd.DataFrame,
    config: dict[str | int, Any],
    width: int | Literal["stretch", "content"] | None,
    height: int | Literal["auto", "content", "stretch"] | None,
    row_height: int | None,
    on_change: Callable[..., None] | None,
    args: tuple[Any, ...] | None,
    kwargs: Mapping[str, Any] | None,
) -> None:
    selection_default = None
    if (
        state.displayed_ids != displayed_ids
        or not state.grid_key
        or state.grid_key not in st.session_state
    ):
        state.displayed_ids = displayed_ids
        state.grid_key = f"{state_key}:grid:{uuid4().hex}"
        selection_default = {
            "selection": {
                "rows": [
                    index
                    for index, option_id in enumerate(displayed_ids)
                    if state.selection[option_id]
                ]
            }
        }

    if not len(display.columns):
        # Streamlit 1.60 needs a display column to enable native selection.
        display = pd.DataFrame({" ": [""] * len(displayed_ids)})

    st.dataframe(
        display,
        key=state.grid_key,
        hide_index=True,
        column_config=config,
        width="stretch" if width is None else width,
        height="auto" if height is None else height,
        row_height=row_height,
        selection_mode="multi-row",
        selection_default=selection_default,
        on_select=partial(
            _update_selection, state_key, state.grid_key, on_change, args, kwargs
        ),
    )


def _prepare_options(
    options: list[Hashable] | pd.DataFrame | PolarsDataFrame,
    id_column: str | None,
    display_columns: Sequence[str] | None,
) -> tuple[list[Hashable], pd.DataFrame]:
    if isinstance(options, list):
        display = pd.DataFrame({"Value": options})
        return options.copy(), display

    if not isinstance(options, pd.DataFrame):
        try:
            from polars import DataFrame as PolarsDataFrame
        except ModuleNotFoundError as error:
            if error.name != "polars":
                raise
            raise TypeError(
                "options must be a list or a pandas or Polars DataFrame."
            ) from None
        if not isinstance(options, PolarsDataFrame):
            raise TypeError("options must be a list or a pandas or Polars DataFrame.")

    columns = list(options.columns)
    if len(set(columns)) != len(columns):
        raise ValueError("DataFrame column names must be unique.")
    if id_column is None or id_column not in columns:
        raise ValueError("id_column must name a column in the options DataFrame.")

    visible_columns = columns if display_columns is None else list(display_columns)
    if len(set(visible_columns)) != len(visible_columns):
        raise ValueError("display_columns must contain unique column names.")
    if missing_columns := set(visible_columns).difference(columns):
        raise ValueError(f"Unknown display columns: {missing_columns!r}")

    if isinstance(options, pd.DataFrame):
        option_ids = options[id_column].tolist()
        display = options.loc[:, visible_columns].reset_index(drop=True)
    else:
        option_ids = options.get_column(id_column).to_list()
        if visible_columns:
            display = options.select(visible_columns).to_pandas(
                use_pyarrow_extension_array=True
            )
        else:
            display = pd.DataFrame(index=range(len(option_ids)))

    return option_ids, display


def _validate_ids(option_ids: list[Hashable]) -> None:
    if pd.Series(option_ids, dtype=object).isna().any():
        raise ValueError("Option IDs must be non-null.")
    try:
        unique_ids = set(option_ids)
    except TypeError as error:
        raise ValueError("Option IDs must be hashable.") from error
    if len(unique_ids) != len(option_ids):
        raise ValueError("Option IDs must be unique.")


def _update_selection(
    state_key: str,
    grid_key: str,
    on_change: Callable[..., None] | None,
    args: tuple[Any, ...] | None,
    kwargs: Mapping[str, Any] | None,
) -> None:
    state = st.session_state.get(state_key)
    if state is None or state.grid_key != grid_key:
        return

    rows = set(st.session_state[grid_key]["selection"]["rows"])
    selection = {
        option_id: index in rows for index, option_id in enumerate(state.displayed_ids)
    }
    changed = any(
        state.selection[option_id] != checked
        for option_id, checked in selection.items()
    )
    state.selection.update(selection)
    if changed and on_change is not None:
        on_change(*(args or ()), **(kwargs or {}))
