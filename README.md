# streamlit-table-filter

A searchable checkbox-table filter for Streamlit dashboards. It remembers your choices when options change and can display context such as counts or totals.

I like building dashboards in Streamlit, but I've never been a big fan of using dropdowns as filters, especially when there are a lot of options to go through.

With `streamlit-table-filter`, you can see your options in a table, select or deselect them with checkboxes, and display extra information alongside each option (e.g. the number of orders per country or plays per artist).

![Streamlit Table Filter demo](https://raw.githubusercontent.com/Tyainss/streamlit-table-filter/main/docs/demo.gif)

## Installation

```bash
pip install streamlit-table-filter
```

## Getting started

```python
import streamlit as st
from streamlit_table_filter import table_filter

countries = table_filter(
    ["Germany", "France", "Portugal", "Spain"],
    key="countries",
)

st.write(countries)
```

That's it. You get back a list of the selected values, which you can use to filter your data just as you would with `st.multiselect`.

All options are selected by default. Use the table header checkbox to select or clear all displayed rows.

## Using a DataFrame

Sometimes it's useful to give users a bit more context before they select an option. For example, when filtering by music genre, you might want to show how many times each genre was played.

```python
import pandas as pd
from streamlit_table_filter import table_filter

genres = pd.DataFrame({
    "genre": ["Rock", "Jazz", "Soul"],
    "plays": [120, 85, 42],
})

selected_genres = table_filter(
    genres,
    key="genres",
    id_column="genre",
    column_config={"genre": "Genre", "plays": "Plays"},
)
```

The filter displays both columns but only returns the values from `id_column`. You can also use a separate ID column and hide it with `display_columns`.

Display columns can include decorated labels or separate indicator columns, with the original IDs in their own column. Pass native Streamlit column configurations for formats, progress bars, sparklines, links, or images. Set `row_height` when a richer column needs more space.

Polars DataFrames work the same way. To install Polars with the package, run `pip install "streamlit-table-filter[polars]"`.

## Using it in a dashboard

Put the filter in the sidebar and use its output to filter your data:

```python
import pandas as pd
import streamlit as st
from streamlit_table_filter import table_filter

sales = pd.DataFrame({
    "country": ["Germany", "France", "Portugal", "Spain"],
    "revenue": [1200, 850, 620, 940],
})

with st.sidebar:
    countries = table_filter(
        sales["country"].unique().tolist(),
        key="countries",
        label="Country",
    )

filtered_sales = sales[sales["country"].isin(countries)]

st.metric("Total revenue", f"€{filtered_sales['revenue'].sum():,.0f}")
st.dataframe(filtered_sales)
```

Give each filter a different `key`. Use Streamlit containers such as `st.expander` or `st.popover` to fit the dashboard layout.

## Customization

Most of the time, you'll only need `options` and `key`. Here are the other options available:

| Parameter | What it does |
| --- | --- |
| `options` | A list of unique, non-null, hashable values, a pandas DataFrame or a Polars DataFrame. |
| `key` | A unique name for the filter (required). |
| `label` | The column heading when passing a list. |
| `id_column` | The column to return values from (required for DataFrames). IDs must be unique, non-null and hashable. |
| `display_columns` | Choose which DataFrame columns to show and in which order. Defaults to all columns. |
| `initial_selection` | Values selected on first render or reset. Defaults to all options. Pass `[]` to start with none. |
| `column_config` | Rename or format columns using Streamlit's column configuration. |
| `width` | `"stretch"`, `"content"`, or a pixel width. Defaults to native sizing. |
| `height` | `"auto"`, `"content"`, `"stretch"`, or a pixel height. Defaults to native sizing. |
| `row_height` | Optional row height in pixels. |
| `select_new_options` | Select previously unseen IDs when they appear after initialization. Defaults to `True`. |
| `search` | Add a dedicated search field. Defaults to `False`. |
| `show_selection_count`, `show_search_count` | Independently show the overall selection count and the matching selection count. Both default to `True`. |
| `format_func` | Format displayed list labels. The filter still returns the original IDs. |
| `on_change`, `args`, `kwargs` | Optional callback and arguments. The callback runs after a user changes the selection and before the app reruns. |

Selected IDs are returned in input order. Temporarily unavailable IDs recover their previous checked or unchecked state when they return. The result and overall count reflect the options currently available.

### Search

With `search=True`, type a query and press Enter or leave the field to filter the displayed rows. Search matches literal text without regard to case. Lists match their displayed labels. DataFrames match the underlying values in any displayed column, before Streamlit's column formatting. The header checkbox applies to the matching rows, and hidden selections stay intact. A fixed `height` keeps the table area steady as the number of matches changes. The native toolbar search is also available.

### Read, set, and reset selections

`get_table_filter_selection(key)` returns a list in the most recent input order. Before the filter renders or after a reset, it returns `None`. Use it before rendering either filter when two filters supply context to each other. For an Apply button, read the getter in the button callback and save the result in your own session state.

`set_table_filter_selection(key, selected_ids)` replaces the remembered selection. A preset applied before the filter renders takes precedence over `initial_selection`. IDs in the preset are selected when they become available. An empty list clears the remembered selection. For URL persistence, read IDs from `st.query_params` and set them before the first render, then write the getter's result to the query parameters from `on_change`. Choose a serialization that preserves your ID types.

`reset_table_filter(key)` clears the remembered IDs and restores the configured initial selection on the next render. To reset multiple filters, call it for each key from one button callback.

### Migrating from 0.1.0

Upgrade to Streamlit 1.60 or newer and remove `selection_label` from existing calls. The table now uses Streamlit's native checkbox column and header control.

## Try it out

The repository includes a small interactive dashboard in `examples/demo.py`. From the repository directory, run:

```bash
pip install .
streamlit run examples/demo.py
```

Requires Python 3.10+ and Streamlit 1.60+.

## License

[MIT](LICENSE)
