# streamlit-table-filter

[![PyPI](https://img.shields.io/pypi/v/streamlit-table-filter)](https://pypi.org/project/streamlit-table-filter/)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2FTyainss%2Fstreamlit-table-filter%2Fmain%2Fpyproject.toml)](https://pypi.org/project/streamlit-table-filter/)
[![Live Demo](https://img.shields.io/badge/Live_Demo-FF4B4B?logo=streamlit&logoColor=white)](https://st-table-filter-demo.streamlit.app/)
[![Streamlit Gallery](https://img.shields.io/badge/Streamlit_Gallery-555555?logo=streamlit&logoColor=FF4B4B)](https://streamlit.io/components?q=Streamlit+Table+Filter)

A table-based alternative to Streamlit's multiselect widget.

I like building dashboards in Streamlit, but I've never been a big fan of Streamlit's multiselect widget for long lists. With `streamlit-table-filter`, you can scan your options, see a count or total next to each one, and pick rows with checkboxes. The filter also remembers your choices when another filter changes which options are available.

![Streamlit Table Filter demo](https://raw.githubusercontent.com/Tyainss/streamlit-table-filter/main/docs/demo.gif)

## Installation

```bash
pip install streamlit-table-filter
```

Requires Python 3.10+ and Streamlit 1.60+.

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

That's it! You get back a list of the selected values, which you can use to filter your data just as you would with `st.multiselect`.

All options are selected by default. Use the checkbox in the table header to select or clear all displayed rows, or pass `initial_selection=[]` to start with nothing selected.

## Using it in a dashboard

Pass a DataFrame to show extra information alongside each option. Here, the sidebar shows the number of orders per country, and the selected countries determine which sales appear in the dashboard.

```python
import pandas as pd
import streamlit as st
from streamlit_table_filter import table_filter

sales = pd.DataFrame({
    "country": ["Germany", "France", "Portugal", "Portugal", "Spain"],
    "revenue": [1200, 850, 620, 280, 940],
})

orders_by_country = sales.groupby("country").size().reset_index(name="orders")

with st.sidebar:
    countries = table_filter(
        orders_by_country,
        key="countries",
        id_column="country",
        column_config={"country": "Country", "orders": "Orders"},
    )

filtered_sales = sales[sales["country"].isin(countries)]
st.metric("Total revenue", f"€{filtered_sales['revenue'].sum():,.0f}")
st.dataframe(filtered_sales, hide_index=True)
```

`id_column` tells the filter which values to return. Polars DataFrames work the same way with `pip install "streamlit-table-filter[polars]"`.

## Search and selection

Add `search=True` to show a search box above the table. Press Enter or leave the field to see the matches. The header checkbox selects or clears those rows while keeping your other choices.

If an option disappears and comes back, the filter remembers whether it was checked. The filter returns only the selected options that are currently available, in input order. If nothing is selected, it returns `[]`. New options start checked unless you set `select_new_options=False`.

## Try the demo

The repository includes a small sales dashboard in `examples/demo.py`. Run it from the repository directory to how it works.

```bash
pip install .
streamlit run examples/demo.py
```

## API reference

| Parameter | What it does |
| --- | --- |
| `options` | A list of unique, non-null, hashable values, a pandas DataFrame, or a Polars DataFrame. |
| `key` | A unique name for each filter. |
| `label` | Set the column heading for a list. |
| `id_column` | Required for DataFrames. This column supplies the unique, non-null, hashable values the filter returns. |
| `display_columns` | Pick which DataFrame columns to show and in what order. |
| `column_config` | Rename, hide, or format columns with Streamlit's column configuration. |
| `width`, `height`, `row_height` | Set the table size and row height. |
| `initial_selection` | Choose which options start checked or are checked after a reset. Defaults to all options. |
| `select_new_options` | Check options when they first appear after the filter has rendered. Defaults to `True`. |
| `search` | Show a search box. Matches list labels or unformatted values in displayed DataFrame columns, ignoring case. Defaults to `False`. |
| `show_selection_count`, `show_search_count` | Show the overall count and the count for search matches. Both default to `True`. |
| `format_func` | Change list labels while still getting back the original values. |
| `on_change`, `args`, `kwargs` | Run a callback after a user changes the selection and before the app reruns. |

- `get_table_filter_selection(key)` reads the selection without rendering the filter. It returns `None` before the first render or after reset.
- `set_table_filter_selection(key, selected_ids)` replaces the remembered selection. A preset can be set before the first render, and its IDs are checked when they become available. Pass `[]` to clear.
- `reset_table_filter(key)` restores the initial selection the next time the filter renders.

## License

[MIT](LICENSE)
