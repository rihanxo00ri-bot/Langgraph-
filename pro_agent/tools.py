import matplotlib
matplotlib.use("Agg")  # Must come before pyplot import for thread-safe server rendering

import os
import uuid
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import IsolationForest

CHART_DIR = "static/charts"
os.makedirs(CHART_DIR, exist_ok=True)


def _load_dataframe(file_path: str) -> pd.DataFrame:
    """Safely load CSV (with legacy Windows/Kaggle encoding fallbacks) or Excel files."""
    lower_path = file_path.lower()
    if lower_path.endswith(".csv"):
        for encoding in ("utf-8", "cp1252", "latin1"):
            try:
                return pd.read_csv(file_path, encoding=encoding)
            except UnicodeDecodeError:
                continue
        return pd.read_csv(file_path, encoding="utf-8", encoding_errors="replace")
    if lower_path.endswith((".xlsx", ".xls")):
        return pd.read_excel(file_path)
    raise ValueError(f"Unsupported file format: {file_path}")


def load_and_profile(file_path: str) -> dict:
    df = _load_dataframe(file_path)

    # Basic profile & missing values
    missing = df.isnull().sum()
    missing_pct = (missing / len(df)) * 100
    missing_report = {
        col: {"count": int(missing[col]), "pct": round(float(missing_pct[col]), 2)}
        for col in df.columns
        if missing[col] > 0
    }

    summary_stats = df.describe(include="all").replace({np.nan: None}).to_dict()

    return {
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing_values": missing_report,
        "summary_stats": summary_stats,
    }


def detect_outliers(file_path: str) -> dict:
    df = _load_dataframe(file_path)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    if not numeric_cols:
        return {"message": "No numeric columns available for outlier detection."}

    # 1. Univariate IQR method
    iqr_outliers = {}
    for col in numeric_cols:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        count = int(((df[col] < lower) | (df[col] > upper)).sum())
        if count > 0:
            iqr_outliers[col] = {
                "count": count,
                "bounds": [round(float(lower), 2), round(float(upper), 2)],
            }

    # 2. Multivariate Isolation Forest (on complete numeric rows)
    clean_num = df[numeric_cols].dropna()
    iso_anomalies = 0
    if len(clean_num) > 10:
        iso = IsolationForest(contamination=0.05, random_state=42)
        preds = iso.fit_predict(clean_num)
        iso_anomalies = int((preds == -1).sum())

    return {
        "iqr_univariate": iqr_outliers,
        "isolation_forest_multivariate_count": iso_anomalies,
    }

def generate_visualizations(file_path: str) -> list[dict]:
    df = _load_dataframe(file_path)
    charts = []
    run_id = uuid.uuid4().hex[:8]

    # Set clean global styling
    sns.set_theme(style="whitegrid", palette="husl")

    # ---------------------------------------------------------
    # 1. MISSING VALUES BAR CHART (Clear % per column)
    # ---------------------------------------------------------
    missing_pct = (df.isnull().sum() / len(df)) * 100
    missing_pct = missing_pct[missing_pct > 0].sort_values(ascending=True)

    if not missing_pct.empty:
        fig, ax = plt.subplots(figsize=(9, max(3.5, len(missing_pct) * 0.65)))
        bars = ax.barh(missing_pct.index, missing_pct.values, color="#ff758f", edgecolor="none", height=0.55)
        ax.set_xlim(0, max(missing_pct.values) * 1.18)
        ax.set_xlabel("Missing Values (%)", fontsize=10, fontweight="bold")
        ax.set_title("Missing Data Percentage by Column", fontsize=12, fontweight="bold", pad=12)

        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + (max(missing_pct.values) * 0.02),
                bar.get_y() + bar.get_height() / 2,
                f"{width:.1f}%",
                va="center",
                fontsize=9,
                fontweight="bold",
                color="#333333",
            )

        fig.tight_layout()
        path = f"{CHART_DIR}/{run_id}_missing.png"
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)
        charts.append({
            "url": f"/{path}",
            "title": "Missing Values Breakdown",
            "description": "Percentage of null or blank entries per incomplete column."
        })

    # Filter out ID / date-part columns so charts focus on true metrics
    id_keywords = ("id", "number", "code", "postal", "zip", "phone")
    numeric_cols = [
        col for col in df.select_dtypes(include=[np.number]).columns
        if not any(kw in col.lower() for kw in id_keywords)
        and df[col].nunique() > 5
    ]

    # ---------------------------------------------------------
    # 2. CORRELATION HEATMAP (Clean, masked upper triangle)
    # ---------------------------------------------------------
    if len(numeric_cols) >= 2:
        corr = df[numeric_cols[:10]].corr()
        mask = np.triu(np.ones_like(corr, dtype=bool))

        fig, ax = plt.subplots(figsize=(8, 6))
        sns.heatmap(
            corr,
            mask=mask,
            annot=True,
            fmt=".2f",
            cmap="RdYlGn",
            vmin=-1,
            vmax=1,
            center=0,
            square=True,
            linewidths=0.8,
            cbar_kws={"shrink": 0.75},
            ax=ax,
        )
        ax.set_title("Feature Correlation Matrix", fontsize=12, fontweight="bold", pad=12)
        ax.tick_params(axis="x", rotation=35)
        ax.tick_params(axis="y", rotation=0)

        fig.tight_layout()
        path = f"{CHART_DIR}/{run_id}_corr.png"
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)
        charts.append({
            "url": f"/{path}",
            "title": "Feature Correlation Matrix",
            "description": "Pairwise Pearson correlation (-1 to +1) across continuous numeric features."
        })

    # ---------------------------------------------------------
    # 3. INDIVIDUAL SUBPLOT BOXPLOTS (Separate Y-axis per metric!)
    # ---------------------------------------------------------
    if numeric_cols:
        cols_to_plot = numeric_cols[:6]
        n = len(cols_to_plot)
        ncols = min(3, n)
        nrows = int(np.ceil(n / ncols))

        fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=(4.5 * ncols, 3.8 * nrows))
        axes = np.atleast_1d(axes).flatten()

        flier_style = dict(marker="o", markerfacecolor="#ff4d6d", markersize=5, alpha=0.7, linestyle="none")

        for i, col in enumerate(cols_to_plot):
            sns.boxplot(
                y=df[col].dropna(),
                ax=axes[i],
                color="#a8edcb",
                width=0.4,
                flierprops=flier_style,
            )
            axes[i].set_title(col, fontsize=11, fontweight="bold")
            axes[i].set_ylabel("")

        # Hide unused subplot boxes
        for j in range(n, len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("Numeric Distributions & Outliers (Red Dots = IQR Outliers)", fontsize=13, fontweight="bold", y=1.02)
        fig.tight_layout()
        path = f"{CHART_DIR}/{run_id}_boxplots.png"
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)
        charts.append({
            "url": f"/{path}",
            "title": "Outlier & Distribution Grid",
            "description": "Independent boxplots for each numeric metric; red dots highlight IQR outliers."
        })

    # ---------------------------------------------------------
    # 4. CATEGORICAL BREAKDOWN (Top low-cardinality text column)
    # ---------------------------------------------------------
    cat_cols = [
        col for col in df.select_dtypes(include=["object", "category"]).columns
        if 2 <= df[col].nunique() <= 10
    ]
    if cat_cols:
        best_cat = cat_cols[0]
        counts = df[best_cat].value_counts()

        fig, ax = plt.subplots(figsize=(8.5, 4.2))
        sns.barplot(x=counts.values, y=counts.index, ax=ax, palette="pastel")
        ax.set_title(f"Record Distribution by {best_cat}", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Row Count")
        ax.set_ylabel("")

        fig.tight_layout()
        path = f"{CHART_DIR}/{run_id}_category.png"
        fig.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(fig)
        charts.append({
            "url": f"/{path}",
            "title": f"Distribution by {best_cat}",
            "description": f"Frequency count across categories in '{best_cat}'."
        })

    return charts