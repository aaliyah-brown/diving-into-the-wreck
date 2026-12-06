"""Interactive dashboard comparing overt, subliminal and ambiguous posts across forums.

Start it with:   streamlit run output/visualization/dashboard.py   (from the project folder)

It reads the small aggregate tables written by analysis.ipynb (counts only: no usernames and no post text).
Set the ANALYSIS_DIR environment variable, or use the box in the sidebar, to point it at a different folder.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

CATEGORIES = ("overt", "subliminal", "ambiguous")
CATEGORY_COLORS = {"overt": "#b03a2e", "subliminal": "#e08e0b", "ambiguous": "#5d6d7e"}
AGENCY_ORDER = ["low", "high"]


def repo_root() -> Path:
    """The project folder: the nearest parent of this file holding .git or README.md."""
    here = Path(__file__).resolve().parent
    return next((p for p in [here, *here.parents] if (p / ".git").exists() or (p / "README.md").exists()), here)


def default_folder() -> Path:
    """ANALYSIS_DIR if set; otherwise the first output/aggregate folder found near this file or the working folder."""
    if os.environ.get("ANALYSIS_DIR"):
        return Path(os.environ["ANALYSIS_DIR"]).expanduser()
    here = Path(__file__).resolve().parent
    bases = [here, *here.parents, Path.cwd(), *Path.cwd().parents]
    candidates = [base / "output" / "aggregate" for base in bases] + [base / "outputs" / "aggregate" for base in bases]
    candidates.append(Path.home() / "Downloads" / "analyzed" / "aggregates")
    return next((c for c in candidates if (c / "agg_subgroup.parquet").exists()), repo_root() / "output" / "aggregate")

RULES_TEXT = """
**How each post is placed in a category** (each post gets one label; a post that meets no rule has none):

| Category | Definition | Conditions |
|---|---|---|
| Overt | Explicitly demeaning, insulting, dehumanizing, or expressing hostility toward women; direct gendered insults or explicit claims of female inferiority. | `expcount > impcount` AND `vader_compound <= -0.5` AND Task B is `1. threats, plans to harm and incitement` or `2. derogation` |
| Subliminal | Communicates negative assumptions, contempt, or gender-based hostility indirectly, through implication, stereotypes, coded language or rhetorical framing; presenting women as inherently manipulative or incapable of rational decision-making. | `impcount > expcount` AND Task B is `3. animosity` or `4. prejudiced discussions` |
| Ambiguous | Discusses gender, relationships or manosphere terminology without expressing derogatory meaning; criticizing a dating trend without generalizing about women; includes unclear sentiment. | `ambcount > expcount` AND `ambcount > impcount` |

**Things to keep in mind**

- If a post meets more than one rule, the order overt, then subliminal, then ambiguous decides its label. The Overlap tab shows how many posts met more than one rule before that order was applied.
- The counts come from the custom lexicon (`expcount`, `impcount`, `ambcount`), VADER gives `vader_compound`, and the RoBERTa model trained for EDOS Task B gives the category. That model has no "not sexist" option, so it names a category for every post.
- Only the first part of each forum file was scored, in file order. That is not a random sample.
- Shares are shares of posts. Posts from the same thread or author are not independent, so the intervals on the Agency tab understate the real uncertainty, and a difference between groups is not a significance test.
- Ambiguous counts are driven by common and community words, so read them as context rather than as hostility.
"""


@st.cache_data(show_spinner=False)
def read_table(path: str, modified: float) -> pd.DataFrame:
    """Read one parquet file. `modified` makes the cache refresh when the file changes."""
    return pd.read_parquet(path)


def show_chart(chart) -> None:
    """Draw a chart across the page width (works with older and newer Streamlit versions)."""
    try:
        st.altair_chart(chart, width="stretch")
    except TypeError:
        st.altair_chart(chart, use_container_width=True)


class AggregateStore:
    """Loads the aggregate tables written by analysis.ipynb."""

    FILES = {
        "subgroup": "agg_subgroup.parquet",
        "agency": "agg_agency.parquet",
        "taskb": "agg_taskb.parquet",
        "overlap": "agg_overlap.parquet",
    }
    META = "agg_meta.json"

    def __init__(self, folder: str | Path):
        self.folder = Path(folder).expanduser()

    def missing(self) -> list[str]:
        return [name for name, file in self.FILES.items() if not (self.folder / file).exists()]

    def table(self, name: str) -> pd.DataFrame:
        path = self.folder / self.FILES[name]
        return read_table(str(path), path.stat().st_mtime)

    def meta(self) -> dict:
        path = self.folder / self.META
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


class Metrics:
    """The arithmetic behind the charts: shares, intervals and tables. Pure pandas, no Streamlit."""

    COUNT_COLUMNS = ["posts", "overt", "subliminal", "ambiguous", "unclassified", "multi_label"]

    @staticmethod
    def wilson_interval(count, n, z: float = 1.96):
        """95% Wilson score interval for a share (count out of n)."""
        count = np.asarray(count, dtype=float)
        n = np.asarray(n, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            p = count / n
            denominator = 1 + z ** 2 / n
            centre = (p + z ** 2 / (2 * n)) / denominator
            half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denominator
        return centre - half, centre + half

    @staticmethod
    def denominator(table: pd.DataFrame, base: str) -> pd.Series:
        """'all' = every scored post; 'classified' = posts that met at least one rule."""
        den = table["posts"] if base == "all" else table["posts"] - table["unclassified"]
        return den.replace(0, np.nan)

    @classmethod
    def long_form(cls, table: pd.DataFrame, group_col: str, categories, base: str) -> pd.DataFrame:
        """One row per group and category, with the count, the share and its 95% interval."""
        den = cls.denominator(table, base)
        parts = []
        for category in categories:
            parts.append(pd.DataFrame({
                group_col: table[group_col].to_numpy(),
                "category": category,
                "count": table[category].to_numpy(),
                "posts": table["posts"].to_numpy(),
                "denominator": den.to_numpy(),
            }))
        out = pd.concat(parts, ignore_index=True)
        out["share"] = out["count"] / out["denominator"]
        out["ci_low"], out["ci_high"] = cls.wilson_interval(out["count"], out["denominator"])
        return out

    @classmethod
    def by_agency(cls, subgroups: pd.DataFrame) -> pd.DataFrame:
        out = subgroups.groupby("agency", as_index=False)[cls.COUNT_COLUMNS].sum()
        rank = out["agency"].map({a: i for i, a in enumerate(AGENCY_ORDER)}).fillna(len(AGENCY_ORDER))
        return out.assign(_rank=rank).sort_values(["_rank", "agency"]).drop(columns="_rank").reset_index(drop=True)

    @classmethod
    def comparison_table(cls, table: pd.DataFrame, group_col: str, categories, base: str) -> pd.DataFrame:
        den = cls.denominator(table, base)
        id_columns = list(dict.fromkeys([group_col, "agency"]))
        out = table[id_columns + ["posts"]].copy()
        for category in categories:
            out[f"{category} (n)"] = table[category]
            out[f"{category} (%)"] = (table[category] / den * 100).round(2)
        return out.reset_index(drop=True)

    @staticmethod
    def with_interval_text(long: pd.DataFrame) -> pd.Series:
        def one(row):
            if pd.isna(row["share"]):
                return "n/a"
            return f"{row['share']:.1%} ({row['ci_low']:.1%} to {row['ci_high']:.1%})"
        return long.apply(one, axis=1)


class Charts:
    """Builds the Altair charts."""

    def __init__(self, colors: dict[str, str]):
        self.colors = colors

    def _category_color(self, categories):
        return alt.Color("category:N", title="Category",
                         scale=alt.Scale(domain=list(categories), range=[self.colors[c] for c in categories]))

    def grouped_bars(self, data, group_col, categories, order, value_format, value_title):
        return (
            alt.Chart(data).mark_bar().encode(
                x=alt.X(f"{group_col}:N", sort=order, title=None),
                xOffset=alt.XOffset("category:N", sort=list(categories)),
                y=alt.Y("value:Q", title=value_title, axis=alt.Axis(format=value_format)),
                color=self._category_color(categories),
                tooltip=[
                    alt.Tooltip(f"{group_col}:N"),
                    alt.Tooltip("category:N"),
                    alt.Tooltip("count:Q", format=",d", title="Posts"),
                    alt.Tooltip("share:Q", format=".1%", title="Share"),
                ],
            ).properties(height=380)
        )

    def heatmap(self, data, group_col, categories, order, value_format, value_title):
        base = alt.Chart(data).encode(
            x=alt.X("category:N", sort=list(categories), title=None),
            y=alt.Y(f"{group_col}:N", sort=order, title=None),
        )
        rect = base.mark_rect().encode(
            color=alt.Color("value:Q", title=value_title, scale=alt.Scale(scheme="oranges"),
                            legend=alt.Legend(format=value_format)),
            tooltip=[alt.Tooltip(f"{group_col}:N"), alt.Tooltip("category:N"),
                     alt.Tooltip("count:Q", format=",d", title="Posts"),
                     alt.Tooltip("share:Q", format=".1%", title="Share")],
        )
        labels = base.mark_text(baseline="middle").encode(text=alt.Text("value:Q", format=value_format))
        return (rect + labels).properties(height=max(120, 42 * len(order)))

    def overlap_bars(self, data):
        return alt.Chart(data).mark_bar(color="#5d6d7e").encode(
            y=alt.Y("combination:N", sort="-x", title=None),
            x=alt.X("share:Q", title="Share of selected posts", axis=alt.Axis(format=".1%")),
            tooltip=[alt.Tooltip("combination:N"), alt.Tooltip("posts:Q", format=",d", title="Posts"),
                     alt.Tooltip("share:Q", format=".2%", title="Share")],
        ).properties(height=300)

    def taskb_stacked(self, data, order):
        return alt.Chart(data).mark_bar().encode(
            x=alt.X("subgroup:N", sort=order, title=None),
            y=alt.Y("count:Q", stack="normalize", axis=alt.Axis(format="%"), title="Share of the selected posts"),
            color=alt.Color("taskb:N", title="Task B category"),
            tooltip=[alt.Tooltip("subgroup:N"), alt.Tooltip("taskb:N"),
                     alt.Tooltip("count:Q", format=",d", title="Posts")],
        ).properties(height=380)


class DashboardApp:
    """The Streamlit page: sidebar filters, headline numbers and one tab per comparison."""

    MEASURES = {"Share of posts": "share", "Number of posts": "count"}
    BASES = {"All scored posts": "all", "Classified posts only": "classified"}
    TASKB_SUBSETS = {"All scored posts": "posts", "Overt posts": "overt",
                     "Subliminal posts": "subliminal", "Ambiguous posts": "ambiguous"}

    def __init__(self):
        self.charts = Charts(CATEGORY_COLORS)
        self.store: AggregateStore | None = None

    # ---- page ----
    def run(self) -> None:
        st.set_page_config(page_title="Manosphere sentiment comparison", layout="wide")
        st.title("Overt, subliminal and ambiguous posts across forums")
        self.store = self._open_store()
        subgroups = self.store.table("subgroup")
        selection = self._sidebar(subgroups)
        selected = subgroups[subgroups["subgroup"].isin(selection["forums"])].reset_index(drop=True)
        note = self.store.meta().get("sample_note")
        if note:
            st.caption(note)
        self._kpis(selected, selection)
        tabs = st.tabs(["Forums", "Agency level", "Heatmap", "Overlap", "Task B categories", "Method and notes"])
        renderers = [lambda: self._forums_tab(selected, selection), lambda: self._agency_tab(selected, selection),
                     lambda: self._heatmap_tab(selected, selection), lambda: self._overlap_tab(selection),
                     lambda: self._taskb_tab(selection), lambda: self._method_tab(selected)]
        for tab, render in zip(tabs, renderers):
            with tab:
                try:
                    render()
                except Exception as error:  # show the real problem in the tab and keep the other tabs working
                    st.error(f"This tab failed: {type(error).__name__}: {error}")
                    st.exception(error)

    def _open_store(self) -> AggregateStore:
        folder = st.sidebar.text_input("Folder with the aggregate files", value=str(default_folder()))
        store = AggregateStore(folder)
        missing = store.missing()
        if missing:
            st.error(f"Could not find the aggregate files ({', '.join(missing)}) in {store.folder}. "
                     "Run analysis.ipynb first, or enter the folder that holds its output (normally output/aggregate in the project).")
            st.stop()
        return store

    def _sidebar(self, subgroups: pd.DataFrame) -> dict:
        st.sidebar.header("Filters")
        present = set(subgroups["agency"])
        agencies_all = [a for a in AGENCY_ORDER if a in present] + sorted(present - set(AGENCY_ORDER))
        agencies = st.sidebar.multiselect("Agency level", agencies_all, default=agencies_all)
        forum_options = sorted(subgroups.loc[subgroups["agency"].isin(agencies), "subgroup"])
        forums = st.sidebar.multiselect("Forums", forum_options, default=forum_options)
        categories = st.sidebar.multiselect("Categories", list(CATEGORIES), default=list(CATEGORIES))
        measure = st.sidebar.radio("Show", list(self.MEASURES))
        base = st.sidebar.radio("Shares are shares of", list(self.BASES))
        order_by = st.sidebar.selectbox("Order forums by", ["Forum name", "Agency level"] + [c.capitalize() for c in CATEGORIES])
        if not forums or not categories:
            st.warning("Choose at least one forum and one category in the sidebar.")
            st.stop()
        return {"forums": forums, "categories": categories, "measure": self.MEASURES[measure],
                "base": self.BASES[base], "order_by": order_by}

    # ---- helpers ----
    @staticmethod
    def _value_format(selection: dict) -> tuple[str, str]:
        if selection["measure"] == "count":
            return ",d", "Number of posts"
        title = "Share of all scored posts" if selection["base"] == "all" else "Share of classified posts"
        return ".1%", title

    def _forum_order(self, selected: pd.DataFrame, selection: dict) -> list[str]:
        order_by = selection["order_by"]
        if order_by == "Forum name":
            return sorted(selected["subgroup"])
        if order_by == "Agency level":
            rank = {a: i for i, a in enumerate(AGENCY_ORDER)}
            frame = selected.assign(_rank=selected["agency"].map(rank).fillna(len(rank)))
            return list(frame.sort_values(["_rank", "subgroup"])["subgroup"])
        category = order_by.lower()
        den = Metrics.denominator(selected, selection["base"])
        return list(selected.assign(_share=(selected[category] / den).fillna(-1))
                    .sort_values("_share", ascending=False)["subgroup"])

    def _with_value(self, table, group_col, selection) -> pd.DataFrame:
        long = Metrics.long_form(table, group_col, selection["categories"], selection["base"])
        long["value"] = long["share"] if selection["measure"] == "share" else long["count"]
        return long

    # ---- headline numbers ----
    def _kpis(self, selected: pd.DataFrame, selection: dict) -> None:
        total = int(selected["posts"].sum())
        columns = st.columns(len(selection["categories"]) + 2)
        columns[0].metric("Posts scored", f"{total:,}")
        for column, category in zip(columns[1:], selection["categories"]):
            count = int(selected[category].sum())
            column.metric(category.capitalize(), f"{count / total:.1%}" if total else "n/a", help=f"{count:,} posts")
        none = int(selected["unclassified"].sum())
        columns[-1].metric("No category", f"{none / total:.1%}" if total else "n/a", help=f"{none:,} posts")

    # ---- tabs ----
    def _forums_tab(self, selected: pd.DataFrame, selection: dict) -> None:
        long = self._with_value(selected, "subgroup", selection)
        value_format, value_title = self._value_format(selection)
        order = self._forum_order(selected, selection)
        show_chart(self.charts.grouped_bars(long, "subgroup", selection["categories"], order, value_format, value_title))
        table = Metrics.comparison_table(selected, "subgroup", selection["categories"], selection["base"])
        table = table.set_index("subgroup").loc[order].reset_index()
        st.dataframe(table, hide_index=True)
        st.download_button("Download this table (CSV)", table.to_csv(index=False).encode("utf-8"),
                           file_name="forum_comparison.csv", mime="text/csv")

    def _agency_tab(self, selected: pd.DataFrame, selection: dict) -> None:
        agency = Metrics.by_agency(selected)
        long = self._with_value(agency, "agency", selection)
        value_format, value_title = self._value_format(selection)
        order = list(agency["agency"])
        show_chart(self.charts.grouped_bars(long, "agency", selection["categories"], order, value_format, value_title))

        long["share with 95% interval"] = Metrics.with_interval_text(long)
        wide = (long.pivot(index="agency", columns="category", values="share with 95% interval")
                .reindex(index=order, columns=list(selection["categories"])))
        wide.columns.name = None
        st.markdown("**Share of posts in each category, with a 95% interval**")
        st.dataframe(wide.reset_index(), hide_index=True)

        shares = long.pivot(index="agency", columns="category", values="share")
        if {"low", "high"} <= set(shares.index):
            gap = ((shares.loc["high"] - shares.loc["low"]) * 100).round(2)
            st.markdown("**Difference between agency levels** (high minus low, in percentage points)")
            st.dataframe(gap.rename("percentage points").reset_index().rename(columns={"index": "category"}),
                         hide_index=True)
        st.caption("The intervals show sampling uncertainty only. Posts from the same thread or author are not "
                   "independent, so the real uncertainty is larger.")

    def _heatmap_tab(self, selected: pd.DataFrame, selection: dict) -> None:
        long = self._with_value(selected, "subgroup", selection)
        value_format, value_title = self._value_format(selection)
        show_chart(self.charts.heatmap(long, "subgroup", selection["categories"],
                                       self._forum_order(selected, selection), value_format, value_title))

    def _overlap_tab(self, selection: dict) -> None:
        overlap = self.store.table("overlap")
        overlap = overlap[overlap["subgroup"].isin(selection["forums"])]
        st.markdown("Before the priority order picks one label, a post can meet more than one rule, or none. "
                    "This shows which rules the selected posts met.")
        total = overlap.groupby("combination", as_index=False)["posts"].sum()
        total["share"] = total["posts"] / total["posts"].sum()
        show_chart(self.charts.overlap_bars(total))
        wide = overlap.pivot_table(index="subgroup", columns="combination", values="posts",
                                   aggfunc="sum", fill_value=0)
        shares = (wide.div(wide.sum(axis=1), axis=0) * 100).round(2)
        shares.columns.name = None
        st.markdown("**Share of each forum's posts (%)**")
        st.dataframe(shares.reset_index(), hide_index=True)

    def _taskb_tab(self, selection: dict) -> None:
        subset = st.radio("Posts to show", list(self.TASKB_SUBSETS), horizontal=True)
        column = self.TASKB_SUBSETS[subset]
        taskb = self.store.table("taskb")
        taskb = taskb[taskb["subgroup"].isin(selection["forums"])]
        data = taskb.groupby(["subgroup", "taskb"], as_index=False)[column].sum().rename(columns={column: "count"})
        if data["count"].sum() == 0:
            st.info("No posts in this group for the selected forums.")
            return
        show_chart(self.charts.taskb_stacked(data, sorted(selection["forums"])))
        wide = data.pivot_table(index="subgroup", columns="taskb", values="count", aggfunc="sum", fill_value=0)
        wide.columns.name = None
        st.dataframe(wide.reset_index(), hide_index=True)
        st.caption("The model has no 'not sexist' option, so every post receives one of these categories.")

    def _method_tab(self, selected: pd.DataFrame) -> None:
        st.markdown(RULES_TEXT)
        meta = self.store.meta()
        if meta.get("created_at"):
            st.caption(f"Aggregate files created {meta['created_at']}.")
        extra = selected[["subgroup", "agency", "posts", "mean_vader_compound", "mean_expcount",
                          "mean_impcount", "mean_ambcount"]].round(3)
        st.markdown("**Average scores per forum**")
        st.dataframe(extra, hide_index=True)


if __name__ == "__main__":
    DashboardApp().run()
