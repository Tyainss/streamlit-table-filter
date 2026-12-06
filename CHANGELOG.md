# Changelog

## [Unreleased]


## [0.2.0] - 2026-12-06

- Use Streamlit's native dataframe selection and header checkbox. Require Streamlit 1.60 or newer and remove `selection_label`.
- Remember checked and unchecked IDs when options change, with opt-in search and bulk actions scoped to matching rows.
- Add a selection getter, setter, and callback support. Keep the existing reset helper.
- Support list label formatting, independent selection captions, native table sizing, and configurable row height.

## [0.1.0] - 2026-11-26

- Added a table filter for Streamlit with checkboxes to select rows, select all, or clear the selection.
- Supports lists and pandas DataFrames, with optional support for Polars DataFrames.
- Keeps selections when the app reruns and supports setting and restoring a starting selection.
- Lets the user choose which columns to show and set the table size.
- Added an interactive dashboard demo.
