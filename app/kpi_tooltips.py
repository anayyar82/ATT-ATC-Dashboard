"""KPI and chart hover definitions for leadership app."""

KPI_HELP = {
    "Total Datasets": "Number of data products in the filtered portfolio. One row per dataset_rid.",
    "ETL Pass Rate": "Share of datasets whose latest ETL status is PASSED. Formula: passed / total.",
    "Critical": "Datasets with FAILED ETL or FAILED ARC — immediate leadership escalation (P1).",
    "Healthy": "Datasets passing ETL and ARC (or ETL-only with no ARC failure). Target state.",
    "Needs Attention": "WARNING on ETL or ARC — investigate before the next failure.",
    "Stale Tests (>7d)": "No ETL test run in the last 7 days — monitoring coverage gap.",
    "At Risk": "Datasets flagged critical, warning, or stale in the risk register logic.",
    "ARC Coverage": "Percentage of datasets with both ETL and ARC test coverage.",
    "Datasets At Risk": "Count flagged critical, warning, or stale in the filtered scope.",
    "P1 Critical": "Same as Critical health bucket — address within 24 hours.",
    "Failed Test Days": "Portfolio-wide sum of cumulative ETL failed test days.",
}

HERO_KPI_HELP = {
    "Dataset RIDs": (
        "Count of dataset RIDs (Palantir assets) in the migration portfolio. "
        "One row per unique dataset_rid in Unity Catalog. "
        "The subtitle shows how many distinct source/transformation projects those RIDs roll up to."
    ),
    "Use Cases": (
        "Number of business use-case programs mapped from migration projects "
        "(e.g. Revenue Assurance, Engineering & Supply Chain). "
        "Use cases group projects for executive steering and cutover planning."
    ),
    "Validation Ready": (
        "Percentage of RIDs that pass the validation gate: latest ETL status is PASSED, "
        "and ARC is PASSED when ARC testing applies (ETL-only datasets count when ETL passes). "
        "Subtitle 'Cutover eligible' means these RIDs meet the quality bar for migration sign-off."
    ),
    "ETL Pass Rate": (
        "Share of datasets whose most recent ETL validation test is PASSED. "
        "Formula: count(PASSED) ÷ total RIDs in scope. "
        "Reflects latest test status, not historical pass-day average."
    ),
    "Critical": (
        "RIDs in the Critical health bucket: FAILED on ETL or FAILED on ARC. "
        "These require immediate leadership escalation (P1) to the owning team."
    ),
    "Blocked": (
        "RIDs blocked on validation — FAILED ETL or FAILED ARC (same failure set as Critical). "
        "These cannot progress to cutover until validation issues are resolved."
    ),
}

CHART_HELP = {
    "ETL Status Mix": "Distribution of latest ETL outcomes. Hover segments for count and share. FAILED drives P1 alerts.",
    "ARC Status Mix": "Downstream ARC validation outcomes. 'Not Tested' indicates ETL-only coverage.",
    "Health by Project": "Stacked count of Critical, Needs Attention, and Healthy datasets per project.",
    "Health Distribution": (
        "Portfolio-wide health mix across all RIDs in scope. "
        "Center shows total datasets and healthy share. "
        "Hover each slice for project count, critical RIDs, and leadership context."
    ),
    "Use Case Readiness": (
        "Validation-ready vs pending RIDs by business use case. "
        "Green = cutover-eligible (ETL passed, ARC passed when required). "
        "Hover for readiness %, blocked count, and program details."
    ),
    "Migration Funnel": (
        "RID progression through migration stages from Identified → Validated. "
        "Bar height = RIDs at each stage; hover for stage definition, "
        "portfolio share, and conversion from the prior stage."
    ),
    "Avg ETL Pass %": "Mean ETL pass rate across all datasets in each project (test-day window).",
    "Cumulative Failed Days": "Sum of ETL failed test days by project — chronic quality pain indicator.",
    "Test Coverage Mix": "ETL Only vs ETL + ARC coverage across the portfolio.",
    "Risk Priority Distribution": "P1 = hard failure, P2 = warning, P3 = stale testing, P4 = watch list.",
    "Top Datasets by Failed Days": "Hover for project, Databricks table, health bucket, and leadership insight.",
}

CHART_HEIGHT = 420
PIE_HEIGHT = 400
EXEC_CHART_HEIGHT = 440

STATUS_COLORS = {
    "PASSED": "#059669",
    "WARNING": "#d97706",
    "FAILED": "#dc2626",
    "Not Tested": "#0077b3",
}
