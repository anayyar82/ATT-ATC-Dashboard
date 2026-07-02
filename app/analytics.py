"""Leadership analytics and narrative highlights."""

from __future__ import annotations

import pandas as pd

FLAG_COLUMNS = [
    "etl_is_passed",
    "has_arc_coverage",
    "is_critical",
    "is_healthy",
    "is_needs_attention",
    "is_stale_test",
    "is_at_risk",
    "is_validation_ready",
    "is_migrated",
    "is_blocked",
]

METRIC_COLUMNS = [
    "etl_pass_rate_pct",
    "arc_pass_rate_pct",
    "etl_failed_days",
    "etl_warning_days",
    "etl_consecutive_pass_days",
    "etl_no_of_days_tested",
]


def ensure_numeric_df(df: pd.DataFrame) -> pd.DataFrame:
    """Defensive cast — SQL API and Streamlit cache may leave strings."""
    if df.empty:
        return df
    out = df.copy()
    for col in FLAG_COLUMNS + METRIC_COLUMNS:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0)
    return out


def _sum(col: pd.Series) -> float:
    return float(pd.to_numeric(col, errors="coerce").fillna(0).sum())


def compute_kpis(df: pd.DataFrame) -> dict:
    df = ensure_numeric_df(df)
    total = len(df)
    if total == 0:
        return {
            "total": 0,
            "pass_rate": 0.0,
            "critical": 0,
            "healthy": 0,
            "attention": 0,
            "stale": 0,
            "at_risk": 0,
            "failed_days": 0,
            "projects": 0,
            "use_cases": 0,
            "validation_ready_pct": 0.0,
            "migration_progress_pct": 0.0,
            "blocked": 0,
            "arc_coverage_pct": 0.0,
            "avg_etl_pass": 0.0,
        }
    return {
        "total": total,
        "pass_rate": _sum(df["etl_is_passed"]) / total * 100,
        "critical": int(_sum(df["is_critical"])),
        "healthy": int(_sum(df["is_healthy"])),
        "attention": int(_sum(df["is_needs_attention"])),
        "stale": int(_sum(df["is_stale_test"])),
        "at_risk": int(_sum(df["is_at_risk"])),
        "failed_days": int(_sum(df["etl_failed_days"])),
        "projects": int(df["project_name"].nunique()),
        "use_cases": int(df["use_case_name"].nunique()) if "use_case_name" in df.columns else 0,
        "validation_ready_pct": _sum(df["is_validation_ready"]) / total * 100 if "is_validation_ready" in df.columns else 0.0,
        "migration_progress_pct": _sum(df["is_migrated"]) / total * 100 if "is_migrated" in df.columns else 0.0,
        "blocked": int(_sum(df["is_blocked"])) if "is_blocked" in df.columns else 0,
        "arc_coverage_pct": _sum(df["has_arc_coverage"]) / total * 100,
        "avg_etl_pass": float(pd.to_numeric(df["etl_pass_rate_pct"], errors="coerce").mean() or 0),
    }


def leadership_highlights(df: pd.DataFrame) -> list[dict]:
    df = ensure_numeric_df(df)
    if df.empty:
        return [{"title": "No data in scope", "body": "Adjust filters or deploy sample data.", "tone": "info"}]

    highlights: list[dict] = []
    kpis = compute_kpis(df)

    if kpis["critical"] > 0:
        highlights.append({
            "title": f"{kpis['critical']} critical datasets",
            "body": "FAILED ETL or ARC — escalate to owning teams within 24 hours.",
            "tone": "crit",
        })

    worst = df.sort_values("etl_failed_days", ascending=False).head(1)
    if not worst.empty and int(worst.iloc[0]["etl_failed_days"]) > 0:
        row = worst.iloc[0]
        highlights.append({
            "title": f"{int(row['etl_failed_days'])} failed test days",
            "body": f"Highest chronic pain: {row['dataset_name']} ({row['project_name']}).",
            "tone": "warn",
        })

    etl_only = df[df["test_coverage_type"] == "ETL Only"]
    if len(etl_only) > 0:
        highlights.append({
            "title": f"{len(etl_only)} ETL-only datasets",
            "body": "ARC validation not yet in scope — plan downstream test expansion.",
            "tone": "info",
        })

    if kpis["stale"] > 0:
        highlights.append({
            "title": f"{kpis['stale']} stale test monitors",
            "body": "No ETL run in 7+ days — restore monitoring coverage.",
            "tone": "warn",
        })

    best_proj = df.groupby("project_name")["etl_pass_rate_pct"].mean().sort_values(ascending=False)
    if not best_proj.empty:
        highlights.append({
            "title": f"{best_proj.index[0]} leads pass rate",
            "body": f"Avg ETL pass {best_proj.iloc[0]:.1f}% across filtered datasets.",
            "tone": "ok",
        })

    if kpis["healthy"] > 0:
        highlights.append({
            "title": f"{kpis['healthy']} healthy datasets",
            "body": f"{kpis['pass_rate']:.1f}% portfolio ETL pass rate on latest status.",
            "tone": "ok",
        })

    ownership = (
        df[pd.to_numeric(df["is_critical"], errors="coerce").fillna(0) == 1]
        .groupby("ownership")
        .size()
        .sort_values(ascending=False)
    )
    if not ownership.empty:
        highlights.append({
            "title": f"Top accountability: {ownership.index[0]}",
            "body": f"{int(ownership.iloc[0])} critical items owned by this team.",
            "tone": "crit",
        })

    return highlights[:8]


def ownership_summary(df: pd.DataFrame) -> pd.DataFrame:
    df = ensure_numeric_df(df)
    if df.empty:
        return pd.DataFrame()
    return (
        df.groupby("ownership", as_index=False)
        .agg(
            datasets=("dataset_rid", "count"),
            critical=("is_critical", "sum"),
            needs_attention=("is_needs_attention", "sum"),
            healthy=("is_healthy", "sum"),
            failed_days=("etl_failed_days", "sum"),
            avg_pass=("etl_pass_rate_pct", "mean"),
        )
        .sort_values(["critical", "failed_days"], ascending=[False, False])
    )


def project_summary(df: pd.DataFrame) -> pd.DataFrame:
    df = ensure_numeric_df(df)
    if df.empty:
        return pd.DataFrame()
    return (
        df.groupby(["project_name", "project_type"], as_index=False)
        .agg(
            datasets=("dataset_rid", "count"),
            avg_etl_pass=("etl_pass_rate_pct", "mean"),
            critical=("is_critical", "sum"),
            needs_attention=("is_needs_attention", "sum"),
            healthy=("is_healthy", "sum"),
            failed_days=("etl_failed_days", "sum"),
        )
        .sort_values("critical", ascending=False)
    )


def use_case_summary(df: pd.DataFrame) -> pd.DataFrame:
    df = ensure_numeric_df(df)
    if df.empty or "use_case_name" not in df.columns:
        return pd.DataFrame()
    return (
        df.groupby(["use_case_name", "migration_wave", "program_owner"], as_index=False)
        .agg(
            total_rids=("dataset_rid", "count"),
            projects=("project_name", "nunique"),
            validation_ready=("is_validation_ready", "sum"),
            validated=("is_migrated", "sum"),
            blocked=("is_blocked", "sum"),
            critical=("is_critical", "sum"),
            at_risk=("is_at_risk", "sum"),
            avg_etl_pass=("etl_pass_rate_pct", "mean"),
        )
        .assign(
            validation_readiness_pct=lambda x: (x["validation_ready"] / x["total_rids"] * 100).round(1),
            migration_progress_pct=lambda x: (x["validated"] / x["total_rids"] * 100).round(1),
        )
        .sort_values(["blocked", "critical"], ascending=[False, False])
    )


def migration_stage_summary(df: pd.DataFrame) -> pd.DataFrame:
    df = ensure_numeric_df(df)
    if df.empty or "migration_stage" not in df.columns:
        return pd.DataFrame()
    stage_order = {
        "Identified": 1,
        "Transformed": 2,
        "Ingested": 3,
        "Validation In Progress": 4,
        "Validated": 5,
    }
    out = (
        df.groupby("migration_stage", as_index=False)
        .agg(
            dataset_count=("dataset_rid", "count"),
            use_cases=("use_case_name", "nunique"),
            projects=("project_name", "nunique"),
        )
    )
    out["_order"] = out["migration_stage"].map(stage_order).fillna(99)
    return out.sort_values("_order").drop(columns="_order")


def use_case_highlights(df: pd.DataFrame) -> list[dict]:
    df = ensure_numeric_df(df)
    if df.empty or "use_case_name" not in df.columns:
        return []

    highlights: list[dict] = []
    summary = use_case_summary(df)
    if summary.empty:
        return highlights

    blocked = summary[summary["blocked"] > 0].sort_values("blocked", ascending=False)
    if not blocked.empty:
        row = blocked.iloc[0]
        highlights.append({
            "title": f"{row['use_case_name']} blocked",
            "body": f"{int(row['blocked'])} RIDs blocked on validation — {row['migration_wave']} wave.",
            "tone": "crit",
        })

    ready = summary.sort_values("validation_readiness_pct", ascending=False).head(1)
    if not ready.empty:
        row = ready.iloc[0]
        highlights.append({
            "title": f"{row['use_case_name']} leads readiness",
            "body": f"{row['validation_readiness_pct']:.1f}% validation ready across {int(row['total_rids'])} RIDs.",
            "tone": "ok",
        })

    lagging = summary.sort_values("validation_readiness_pct", ascending=True).head(1)
    if not lagging.empty:
        row = lagging.iloc[0]
        if row["validation_readiness_pct"] < 100:
            highlights.append({
                "title": f"{row['use_case_name']} needs focus",
                "body": f"Only {row['validation_readiness_pct']:.1f}% validation ready — {int(row['at_risk'])} at risk.",
                "tone": "warn",
            })

    wave_counts = df.groupby("migration_wave")["dataset_rid"].count().sort_values(ascending=False)
    if not wave_counts.empty:
        highlights.append({
            "title": f"{wave_counts.index[0]} is largest wave",
            "body": f"{int(wave_counts.iloc[0])} RIDs in scope for near-term migration.",
            "tone": "info",
        })

    return highlights[:6]
