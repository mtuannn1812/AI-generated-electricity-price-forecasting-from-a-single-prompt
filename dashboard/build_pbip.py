"""Build a portable Microsoft Power BI Project (.pbip) for DS111 (Bài 3).

Outputs under dashboard/powerbi/DS111_AI_Energy/:
  - DS111_AI_Energy.pbip
  - DS111_AI_Energy.SemanticModel/   (TMDL format: Star Schema + embedded Base64 CSVs + DAX measures)
  - DS111_AI_Energy.Report/          (PBIR 2.x format: Corporate Navy theme + 4 executive report pages)

Because the CSV tables are embedded as Base64 inside Power Query M (with explicit en-US number parsing),
the project opens cleanly on any machine and locale without broken file paths, and can be saved directly
to .pbix via File -> Save As in Power BI Desktop.
"""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PBI_ROOT = ROOT / "dashboard" / "powerbi"
REPORTS = ROOT / "reports"
PROJ_NAME = "DS111_AI_Energy"
PROJ_DIR = PBI_ROOT / PROJ_NAME
MODEL_DIR = PROJ_DIR / f"{PROJ_NAME}.SemanticModel"
REPORT_DIR = PROJ_DIR / f"{PROJ_NAME}.Report"

THEME_FILENAME = "DS111CorporateNavy-a1b2c3d4.json"
VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
REPORT_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json"


def vid(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def lit_str(val: str) -> dict:
    escaped = val.replace("'", "''")
    return {"expr": {"Literal": {"Value": f"'{escaped}'"}}}


def lit_num(val: float | int, suffix: str = "D") -> dict:
    return {"expr": {"Literal": {"Value": f"{val}{suffix}"}}}


def lit_bool(val: bool) -> dict:
    return {"expr": {"Literal": {"Value": "true" if val else "false"}}}


def solid_color(hex_color: str) -> dict:
    return {"solid": {"color": lit_str(hex_color)}}


def col_proj(entity: str, prop: str, active: bool | None = None, display_name: str | None = None) -> dict:
    p = {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if active is not None:
        p["active"] = active
    if display_name:
        p["displayName"] = display_name
    return p


def meas_proj(entity: str, prop: str, display_name: str | None = None) -> dict:
    p = {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        p["displayName"] = display_name
    return p


def agg_proj(entity: str, prop: str, func: int = 1, label_prefix: str = "Average of", display_name: str | None = None) -> dict:
    fn_map = {0: "Sum", 1: "Avg", 2: "Count", 3: "Min", 4: "Max", 6: "Median"}
    p = {
        "field": {
            "Aggregation": {
                "Expression": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
                "Function": func,
            }
        },
        "queryRef": f"{fn_map[func]}({entity}.{prop})",
        "nativeQueryRef": f"{label_prefix} {prop}",
    }
    if display_name:
        p["displayName"] = display_name
    return p


def m_embedded_csv(csv_path: Path, col_types: list[tuple[str, str]]) -> str:
    """Create a 100% portable Power Query M expression embedding the CSV in Base64 chunks."""
    raw = csv_path.read_bytes()
    # Strip UTF-8 BOM if present so first column header is clean
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    b64 = base64.b64encode(raw).decode("ascii")
    chunk_size = 2000
    chunks = [f'"{b64[i:i + chunk_size]}"' for i in range(0, len(b64), chunk_size)]
    if len(chunks) == 1:
        b64_expr = chunks[0]
    else:
        joined = ",\n\t\t\t\t\t".join(chunks)
        b64_expr = f"Text.Combine({{\n\t\t\t\t\t{joined}\n\t\t\t\t}})"
    type_pairs = ", ".join(f'{{"{c}", {t}}}' for c, t in col_types)
    return (
        "\t\t\tlet\n"
        f"\t\t\t\tEncoded = {b64_expr},\n"
        '\t\t\t\tSource = Csv.Document(Binary.FromText(Encoded, BinaryEncoding.Base64), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
        "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
        f'\t\t\t\tTyped = Table.TransformColumnTypes(Promoted, {{{type_pairs}}}, "en-US")\n'
        "\t\t\tin\n"
        "\t\t\t\tTyped"
    )


def tmdl_name(name: str) -> str:
    if any(ch in name for ch in " -/()%·→[].,'") or name[0].isdigit():
        return "'" + name.replace("'", "''") + "'"
    return name


def build_table_tmdl(
    table_name: str,
    csv_path: Path,
    columns: list[dict],
) -> str:
    """Build a TMDL table file with typed columns and embedded Base64 M partition."""
    lines = [f"table {tmdl_name(table_name)}", ""]
    m_types = []
    tmdl_to_m = {"string": "type text", "int64": "Int64.Type", "double": "type number", "decimal": "type number"}
    for col in columns:
        cname = col["name"]
        dtype = col["dataType"]
        m_types.append((cname, tmdl_to_m[dtype]))
        lines.append(f"\tcolumn {tmdl_name(cname)}")
        lines.append(f"\t\tdataType: {dtype}")
        if col.get("isKey"):
            lines.append("\t\tisKey")
        if col.get("isHidden"):
            lines.append("\t\tisHidden")
        if col.get("formatString"):
            lines.append(f"\t\tformatString: {col['formatString']}")
        lines.append(f"\t\tsummarizeBy: {col.get('summarizeBy', 'none')}")
        lines.append(f"\t\tsourceColumn: {cname}")
        if col.get("sortByColumn"):
            lines.append(f"\t\tsortByColumn: {tmdl_name(col['sortByColumn'])}")
        lines.append("")

    lines.append(f"\tpartition {tmdl_name(table_name)} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    lines.append(m_embedded_csv(csv_path, m_types))
    lines.append("")
    return "\n".join(lines)


def build_semantic_model() -> None:
    # Ensure ModelBenchmark CSV exists cleanly from reports/ket_qua_mo_hinh.csv
    kq = pd.read_csv(REPORTS / "ket_qua_mo_hinh.csv")
    bench_df = pd.DataFrame({
        "model_name": kq.iloc[:, 0],
        "sort_order": range(1, len(kq) + 1),
        "A_R2": kq["A R2"],
        "A_med_pct": kq["A sai_trung_vi_%"],
        "B_R2": kq["B R2"],
        "B_med_pct": kq["B sai_trung_vi_%"],
        "B_p90_pct": kq["B sai_p90_%"],
        "B_gop_med_pct": kq["B_gop sai_trung_vi_%"],
        "B_macro_model_pct": kq["B_macro_mo_hinh_sai_%"],
        "B_macro_task_pct": kq["B_macro_task_sai_%"],
        "C_R2": kq["C R2"],
        "C_med_pct": kq["C sai_trung_vi_%"],
    })
    bench_csv = PBI_ROOT / "ModelBenchmark.csv"
    bench_df.to_csv(bench_csv, index=False, encoding="utf-8-sig")

    # definition.pbism (TMDL 4.2)
    write_json(MODEL_DIR / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {"qnaEnabled": True},
    })

    def_dir = MODEL_DIR / "definition"
    write_text(def_dir / "database.tmdl", "database DS111_AI_Energy\n\tcompatibilityLevel: 1567\n")

    write_text(def_dir / "model.tmdl", "\n".join([
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "",
        "ref table DimTask",
        "ref table DimModel",
        "ref table FactByConfig",
        "ref table FactRuns",
        "ref table DimConstants",
        "ref table ModelBenchmark",
        "ref table _Measures",
        "",
    ]))

    # 1. DimTask
    write_text(def_dir / "tables" / "DimTask.tmdl", build_table_tmdl(
        "DimTask",
        PBI_ROOT / "DimTask.csv",
        [
            {"name": "task", "dataType": "string", "isKey": True, "sortByColumn": "sort_order"},
            {"name": "task_vi", "dataType": "string", "sortByColumn": "sort_order"},
            {"name": "task_group", "dataType": "string"},
            {"name": "is_generative", "dataType": "int64", "formatString": "0"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0"},
            {"name": "color_hex", "dataType": "string"},
            {"name": "luccioni_kwh_per_1000q", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "luccioni_std", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
        ],
    ))

    # 2. DimModel
    write_text(def_dir / "tables" / "DimModel.tmdl", build_table_tmdl(
        "DimModel",
        PBI_ROOT / "DimModel.csv",
        [
            {"name": "model", "dataType": "string", "isKey": True},
            {"name": "task", "dataType": "string"},
            {"name": "params_million", "dataType": "double", "formatString": "#,0.0", "summarizeBy": "average"},
            {"name": "model_short", "dataType": "string"},
            {"name": "architecture", "dataType": "string"},
            {"name": "task_group", "dataType": "string"},
        ],
    ))

    # 3. FactByConfig (93 rows)
    write_text(def_dir / "tables" / "FactByConfig.tmdl", build_table_tmdl(
        "FactByConfig",
        PBI_ROOT / "FactByConfig.csv",
        [
            {"name": "config_key", "dataType": "string", "isKey": True},
            {"name": "task", "dataType": "string"},
            {"name": "task_group", "dataType": "string"},
            {"name": "model", "dataType": "string"},
            {"name": "model_short", "dataType": "string"},
            {"name": "architecture", "dataType": "string"},
            {"name": "params_million", "dataType": "double", "formatString": "#,0.0"},
            {"name": "batch_size", "dataType": "int64", "formatString": "0"},
            {"name": "input_len", "dataType": "int64", "formatString": "0"},
            {"name": "output_len", "dataType": "int64", "formatString": "0"},
            {"name": "n_runs", "dataType": "int64", "formatString": "0", "summarizeBy": "sum"},
            {"name": "wh_per_query_mean", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "wh_per_query_std", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "gpu_wh_nvml_mean", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "cv_pct", "dataType": "double", "formatString": "0.00", "summarizeBy": "average"},
            {"name": "ms_per_query_mean", "dataType": "double", "formatString": "#,0.0", "summarizeBy": "average"},
            {"name": "seconds_mean", "dataType": "double", "formatString": "0.00", "summarizeBy": "average"},
            {"name": "power_w_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "gpu_w_cc_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "gpu_w_nvml_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "ram_w_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "cpu_w_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "cc_nvml_ratio_med", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "gpu_share_pct", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "ram_share_pct", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "cpu_share_pct", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "vnd_per_1000q_mean", "dataType": "double", "formatString": "#,0.00", "summarizeBy": "average"},
            {"name": "vnd_per_1m", "dataType": "double", "formatString": "#,0", "summarizeBy": "average"},
            {"name": "co2_g_per_1000q_mean", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "kgco2_per_1m", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "log10_wh_per_query", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "is_short_cfg", "dataType": "int64", "formatString": "0"},
        ],
    ))

    # 4. FactRuns (1,019 rows)
    write_text(def_dir / "tables" / "FactRuns.tmdl", build_table_tmdl(
        "FactRuns",
        PBI_ROOT / "FactRuns.csv",
        [
            {"name": "task", "dataType": "string"},
            {"name": "model", "dataType": "string"},
            {"name": "params_million", "dataType": "double", "formatString": "#,0.0"},
            {"name": "batch_size", "dataType": "int64", "formatString": "0"},
            {"name": "input_len", "dataType": "int64", "formatString": "0"},
            {"name": "output_len", "dataType": "int64", "formatString": "0"},
            {"name": "n_queries", "dataType": "int64", "formatString": "#,0", "summarizeBy": "sum"},
            {"name": "run_id", "dataType": "int64", "formatString": "0"},
            {"name": "seconds", "dataType": "double", "formatString": "0.00", "summarizeBy": "average"},
            {"name": "kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "gpu_kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "cpu_kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "ram_kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "gpu_kwh_nvml", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "wh_per_query", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "log10_wh_per_query", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "vnd_per_1000q", "dataType": "double", "formatString": "#,0.00", "summarizeBy": "average"},
            {"name": "co2_g_per_1000q", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "power_w", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "ms_per_query", "dataType": "double", "formatString": "#,0.0", "summarizeBy": "average"},
            {"name": "flag_short", "dataType": "string"},
        ],
    ))

    # 5. DimConstants
    write_text(def_dir / "tables" / "DimConstants.tmdl", build_table_tmdl(
        "DimConstants",
        PBI_ROOT / "DimConstants.csv",
        [
            {"name": "name", "dataType": "string", "isKey": True},
            {"name": "value", "dataType": "double", "formatString": "#,0.0000"},
            {"name": "unit", "dataType": "string"},
            {"name": "source", "dataType": "string"},
            {"name": "source_url", "dataType": "string"},
            {"name": "date_accessed", "dataType": "string"},
            {"name": "note", "dataType": "string"},
        ],
    ))

    # 6. ModelBenchmark (Bài 5 summary)
    write_text(def_dir / "tables" / "ModelBenchmark.tmdl", build_table_tmdl(
        "ModelBenchmark",
        bench_csv,
        [
            {"name": "model_name", "dataType": "string", "isKey": True, "sortByColumn": "sort_order"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0"},
            {"name": "A_R2", "dataType": "double", "formatString": "0.000"},
            {"name": "A_med_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_R2", "dataType": "double", "formatString": "0.000"},
            {"name": "B_med_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_p90_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_gop_med_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_macro_model_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_macro_task_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "C_R2", "dataType": "double", "formatString": "0.000"},
            {"name": "C_med_pct", "dataType": "double", "formatString": "0.0"},
        ],
    ))

    # 7. Dedicated _Measures table with all DS111 DAX measures
    measures_tmdl = """table _Measures

\tmeasure 'So cau hinh' = COUNTROWS ( FactByConfig )
\t\tformatString: #,0
\t\tdisplayFolder: KPI

\tmeasure 'So lan do sach' = COUNTROWS ( FactRuns )
\t\tformatString: #,0
\t\tdisplayFolder: KPI

\tmeasure 'Wh Trung vi' = MEDIAN ( FactByConfig[wh_per_query_mean] )
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: KPI

\tmeasure 'Wh Trung binh' = AVERAGE ( FactByConfig[wh_per_query_mean] )
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: KPI

\tmeasure 'T4 kWh 1000q' = AVERAGE ( FactByConfig[wh_per_query_mean] )
\t\tformatString: 0.00000 "kWh"
\t\tdisplayFolder: So sanh Luccioni

\tmeasure 'Wh NVML Trung vi' = MEDIAN ( FactByConfig[gpu_wh_nvml_mean] )
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: Do luong

\tmeasure 'VND 1M Trung vi' = MEDIAN ( FactByConfig[vnd_per_1m] )
\t\tformatString: #,0 "VND"
\t\tdisplayFolder: Chi phi

\tmeasure 'kgCO2 1M Trung vi' = MEDIAN ( FactByConfig[kgco2_per_1m] )
\t\tformatString: 0.00 "kg CO2"
\t\tdisplayFolder: Chi phi

\tmeasure 'Bien do Dat Re' = DIVIDE ( MAX ( FactByConfig[wh_per_query_mean] ), MIN ( FactByConfig[wh_per_query_mean] ) )
\t\tformatString: #,0"×"
\t\tdisplayFolder: KPI

\tmeasure 'He so giam Batch 1-8' =
\t\t\tVAR _b1 = CALCULATE ( MEDIAN ( FactByConfig[wh_per_query_mean] ), FactByConfig[batch_size] = 1 )
\t\t\tVAR _b8 = CALCULATE ( MEDIAN ( FactByConfig[wh_per_query_mean] ), FactByConfig[batch_size] = 8 )
\t\t\tRETURN
\t\t\t    DIVIDE ( _b1, _b8 )
\t\tformatString: 0.00"×"
\t\tdisplayFolder: Toi uu

\tmeasure 'Luccioni kWh 1000q' = AVERAGE ( DimTask[luccioni_kwh_per_1000q] )
\t\tformatString: 0.000 "kWh"
\t\tdisplayFolder: So sanh Luccioni

\tmeasure 'Ti so Luccioni' = DIVIDE ( [Luccioni kWh 1000q], [Wh Trung binh] )
\t\tformatString: 0.0"×"
\t\tdisplayFolder: So sanh Luccioni

\tmeasure 'GPU Share' = DIVIDE ( SUM ( FactRuns[gpu_kwh] ), SUM ( FactRuns[kwh] ) )
\t\tformatString: 0.0%
\t\tdisplayFolder: Co cau dien

\tmeasure 'RAM Share' = DIVIDE ( SUM ( FactRuns[ram_kwh] ), SUM ( FactRuns[kwh] ) )
\t\tformatString: 0.0%
\t\tdisplayFolder: Co cau dien

\tmeasure 'CPU Share' = DIVIDE ( SUM ( FactRuns[cpu_kwh] ), SUM ( FactRuns[kwh] ) )
\t\tformatString: 0.0%
\t\tdisplayFolder: Co cau dien

\tmeasure 'Ti so CC NVML' = MEDIAN ( FactByConfig[cc_nvml_ratio_med] )
\t\tformatString: 0.000
\t\tdisplayFolder: Do luong

\tmeasure 'GPU NVML W' = MEDIAN ( FactByConfig[gpu_w_nvml_mean] )
\t\tformatString: 0.0 "W"
\t\tdisplayFolder: Do luong

\tmeasure 'CV Trung vi' = MEDIAN ( FactByConfig[cv_pct] )
\t\tformatString: 0.00"%"
\t\tdisplayFolder: Do luong

\tmeasure 'Params M' = AVERAGE ( FactByConfig[params_million] )
\t\tformatString: #,0.0 "M"
\t\tdisplayFolder: Mo hinh

\tmeasure 'ms per Query' = MEDIAN ( FactByConfig[ms_per_query_mean] )
\t\tformatString: #,0.0 "ms"
\t\tdisplayFolder: Do luong

\tcolumn _Placeholder
\t\tdataType: int64
\t\tisHidden
\t\tsummarizeBy: none
\t\tsourceColumn: [Value]

\tpartition _Measures = calculated
\t\tmode: import
\t\tsource = { 0 }
"""
    write_text(def_dir / "tables" / "_Measures.tmdl", measures_tmdl)

    # 8. Relationships (clean 1:* single-direction Star Schema)
    rels_tmdl = """relationship 'FactByConfig_to_DimTask'
\tfromColumn: FactByConfig.task
\ttoColumn: DimTask.task

relationship 'FactByConfig_to_DimModel'
\tfromColumn: FactByConfig.model
\ttoColumn: DimModel.model

relationship 'FactRuns_to_DimTask'
\tfromColumn: FactRuns.task
\ttoColumn: DimTask.task

relationship 'FactRuns_to_DimModel'
\tfromColumn: FactRuns.model
\ttoColumn: DimModel.model
"""
    write_text(def_dir / "relationships.tmdl", rels_tmdl)


# =============================================================================
# PBIR REPORT VISUAL BUILDERS (OFFICIAL MICROSOFT 2.9.0 SCHEMA)
# =============================================================================

def vco_card(title: str | None = None, pad: int = 8) -> dict:
    vco = {
        "background": [{"properties": {"show": lit_bool(True), "color": solid_color("#FFFFFF"), "transparency": lit_num(0)}}],
        "border": [{"properties": {"show": lit_bool(True), "color": solid_color("#E2E8F0"), "radius": lit_num(6)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "padding": [{"properties": {"top": lit_num(pad), "bottom": lit_num(pad), "left": lit_num(pad), "right": lit_num(pad)}}],
    }
    if title is not None:
        vco["title"] = [{
            "properties": {
                "show": lit_bool(True),
                "text": lit_str(title),
                "fontFamily": lit_str("Segoe UI Semibold"),
                "fontSize": lit_num(11.5),
                "fontColor": solid_color("#1E293B"),
            }
        }]
    return vco


def make_header_bar(page_id: str, title: str, subtitle: str) -> list[dict]:
    banner = {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_hdr_bg"),
        "position": {"x": 0, "y": 0, "z": 0, "height": 56, "width": 1280, "tabOrder": 0},
        "visual": {
            "visualType": "shape",
            "objects": {
                "shape": [{"properties": {"tileShape": lit_str("rectangle")}}],
                "fill": [{"properties": {"fillColor": solid_color("#1F3A5F"), "transparency": lit_num(0)}, "selector": {"id": "default"}}],
                "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(False)}}],
                "border": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
            },
        },
    }
    accent_strip = {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_hdr_accent"),
        "position": {"x": 0, "y": 56, "z": 1, "height": 3, "width": 1280, "tabOrder": 1},
        "visual": {
            "visualType": "shape",
            "objects": {
                "shape": [{"properties": {"tileShape": lit_str("rectangle")}}],
                "fill": [{"properties": {"fillColor": solid_color("#F18F01"), "transparency": lit_num(0)}, "selector": {"id": "default"}}],
                "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(False)}}],
                "border": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
            },
        },
    }
    title_box = {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_hdr_txt"),
        "position": {"x": 20, "y": 6, "z": 10, "height": 46, "width": 860, "tabOrder": 2},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [{
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [{
                                    "value": title,
                                    "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "18px", "color": "#FFFFFF"},
                                }],
                                "horizontalTextAlignment": "left",
                            },
                            {
                                "textRuns": [{
                                    "value": subtitle,
                                    "textStyle": {"fontFamily": "Segoe UI", "fontSize": "11px", "color": "#CBD5E1"},
                                }],
                                "horizontalTextAlignment": "left",
                            },
                        ]
                    }
                }]
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(False)}}],
                "border": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
            },
        },
    }
    return [banner, accent_strip, title_box]


def make_slicer(page_id: str, key: str, entity: str, col: str, label: str, x: int, y: int, w: int, h: int = 80, tab: int = 10) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_sl_{key}"),
        "position": {"x": x, "y": y, "z": 500, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [col_proj(entity, col)]}}},
            "objects": {
                "data": [{"properties": {"mode": lit_str("Dropdown")}}],
                "header": [{"properties": {
                    "show": lit_bool(True),
                    "text": lit_str(label),
                    "fontColor": solid_color("#1F3A5F"),
                    "textSize": lit_num(10),
                }}],
            },
            "visualContainerObjects": vco_card(title=None, pad=8),
        },
    }


def make_kpi_strip(page_id: str, x: int, y: int, w: int, h: int, measures: list[tuple[str, str]]) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_kpi_strip"),
        "position": {"x": x, "y": y, "z": 100, "height": h, "width": w, "tabOrder": 50},
        "visual": {
            "visualType": "cardVisual",
            "query": {
                "queryState": {
                    "Data": {
                        "projections": [meas_proj("_Measures", m, display_name=lbl) for m, lbl in measures]
                    }
                }
            },
            "objects": {
                "value": [{
                    "properties": {
                        "fontSize": lit_num(18),
                        "fontColor": solid_color("#1F3A5F"),
                        "labelDisplayUnits": lit_num(1),
                    },
                    "selector": {"id": "default"},
                }],
                "label": [{"properties": {"fontSize": lit_num(9.5), "fontColor": solid_color("#64748B")}, "selector": {"id": "default"}}],
                "padding": [{"properties": {"paddingUniform": lit_num(6)}, "selector": {"id": "default"}}],
                "layout": [{"properties": {"paddingUniform": lit_num(0)}, "selector": {"id": "default"}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(False)}}],
                "border": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(2), "bottom": lit_num(2), "left": lit_num(2), "right": lit_num(2)}}],
            },
        },
    }


def make_bar_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_entity: str,
    cat_col: str,
    y_projs: list[dict],
    visual_type: str = "clusteredBarChart",
    series_proj: dict | None = None,
    log_y: bool = False,
    val_start: float | None = None,
    cat_font_size: float = 9.0,
    inner_padding: int | None = None,
    sort_desc_proj: dict | None = None,
    data_colors: list[tuple[str, str]] | None = None,
    tab: int = 100,
) -> dict:
    qstate: dict = {
        "Category": {"projections": [col_proj(cat_entity, cat_col, active=True)]},
        "Y": {"projections": y_projs},
    }
    if series_proj:
        qstate["Series"] = {"projections": [series_proj]}
    query: dict = {"queryState": qstate}
    if sort_desc_proj:
        query["sortDefinition"] = {
            "sort": [{"field": sort_desc_proj["field"], "direction": "Descending"}],
            "isDefaultSort": True,
        }
    cat_props: dict = {"show": lit_bool(True), "fontSize": lit_num(cat_font_size)}
    if inner_padding is not None:
        cat_props["innerPadding"] = lit_num(inner_padding, "L")
    val_props: dict = {
        "show": lit_bool(True),
        "fontSize": lit_num(8.5),
        "gridlineStyle": lit_str("dotted"),
    }
    if log_y:
        val_props["logAxisScale"] = lit_bool(True)
    if val_start is not None:
        val_props["start"] = lit_num(val_start)
    objs: dict = {
        "categoryAxis": [{"properties": cat_props}],
        "valueAxis": [{"properties": val_props}],
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.0)}}],
    }
    if len(y_projs) > 1 or series_proj is not None:
        objs["legend"] = [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}]
    if data_colors:
        if len(y_projs) == 1 and series_proj is None and len(data_colors) == 1:
            objs["dataPoint"] = [{"properties": {"fill": solid_color(data_colors[0][1])}}]
        else:
            objs["dataPoint"] = [
                {"properties": {"fill": solid_color(hx)}, "selector": {"metadata": qref}}
                for qref, hx in data_colors
            ]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": visual_type,
            "query": query,
            "objects": objs,
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def make_line_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_entity: str,
    cat_col: str,
    series_entity: str,
    series_col: str,
    y_proj: dict,
    log_y: bool = True,
    tab: int = 100,
) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "lineChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [col_proj(cat_entity, cat_col, active=True)]},
                    "Series": {"projections": [col_proj(series_entity, series_col)]},
                    "Y": {"projections": [y_proj]},
                }
            },
            "objects": {
                "categoryAxis": [{"properties": {"show": lit_bool(True), "axisType": lit_str("Categorical"), "fontSize": lit_num(9.0)}}],
                "valueAxis": [{"properties": {
                    "show": lit_bool(True),
                    "fontSize": lit_num(8.5),
                    "gridlineStyle": lit_str("dotted"),
                    **({"logAxisScale": lit_bool(True)} if log_y else {}),
                }}],
                "lineStyles": [{"properties": {
                    "strokeWidth": lit_num(2.5),
                    "showMarker": lit_bool(True),
                    "markerSize": lit_num(5),
                }}],
                "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            },
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def make_scatter_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    detail_entity: str,
    detail_col: str,
    series_entity: str,
    series_col: str,
    x_proj: dict,
    y_proj: dict,
    log_x: bool = False,
    log_y: bool = False,
    x_title: str | None = None,
    y_title: str | None = None,
    tab: int = 100,
) -> dict:
    cat_props: dict = {"show": lit_bool(True), "fontSize": lit_num(8.5)}
    if log_x:
        cat_props["logAxisScale"] = lit_bool(True)
    if x_title:
        cat_props["titleText"] = lit_str(x_title)
        cat_props["titleFontSize"] = lit_num(9.0)
    val_props: dict = {"show": lit_bool(True), "fontSize": lit_num(8.5)}
    if log_y:
        val_props["logAxisScale"] = lit_bool(True)
    if y_title:
        val_props["titleText"] = lit_str(y_title)
        val_props["titleFontSize"] = lit_num(9.0)
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "scatterChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [col_proj(detail_entity, detail_col)]},
                    "Series": {"projections": [col_proj(series_entity, series_col)]},
                    "X": {"projections": [x_proj]},
                    "Y": {"projections": [y_proj]},
                }
            },
            "objects": {
                "categoryAxis": [{"properties": cat_props}],
                "valueAxis": [{"properties": val_props}],
                "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5)}}],
            },
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def make_table(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    projections: list[dict],
    sort_desc_proj: dict | None = None,
    show_totals: bool = True,
    tab: int = 100,
) -> dict:
    query: dict = {"queryState": {"Values": {"projections": projections}}}
    if sort_desc_proj:
        query["sortDefinition"] = {
            "sort": [{"field": sort_desc_proj["field"], "direction": "Descending"}],
            "isDefaultSort": True,
        }
    objs: dict = {
        "columnHeaders": [{"properties": {
            "columnAdjustment": lit_str("growToFit"),
            "autoSizeColumnWidth": lit_bool(True),
            "fontColor": solid_color("#1F3A5F"),
            "backColor": solid_color("#EBF1F8"),
            "bold": lit_bool(True),
        }}],
        "values": [{"properties": {
            "backColorPrimary": solid_color("#FFFFFF"),
            "backColorSecondary": solid_color("#F8FAFC"),
            "fontColorPrimary": solid_color("#1E293B"),
            "fontColorSecondary": solid_color("#1E293B"),
        }}],
        "total": [{"properties": {"totals": lit_bool(show_totals)}}],
    }
    vco = vco_card(title, pad=8)
    vco["stylePreset"] = [{"properties": {"name": lit_str("None")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "tableEx",
            "query": query,
            "objects": objs,
            "visualContainerObjects": vco,
        },
    }


def write_page(pages_dir: Path, page_id: str, display_name: str, visuals: list[dict]) -> None:
    pdir = pages_dir / page_id
    write_json(pdir / "page.json", {
        "$schema": PAGE_SCHEMA,
        "name": page_id,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
        "objects": {
            "background": [{"properties": {"color": solid_color("#F5F7FA"), "transparency": lit_num(0)}}],
        },
    })
    for v in visuals:
        write_json(pdir / "visuals" / v["name"] / "visual.json", v)


def build_report() -> None:
    # definition.pbir
    write_json(REPORT_DIR / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{PROJ_NAME}.SemanticModel"}},
    })

    # Custom theme registered in RegisteredResources (name matches filename + .json per Microsoft spec)
    theme_obj = {
        "name": THEME_FILENAME,
        "dataColors": [
            "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
            "#1F3A5F", "#2E86AB", "#64748B",
        ],
        "background": "#FFFFFF",
        "foreground": "#1E293B",
        "tableAccent": "#1F3A5F",
        "good": "#2E7D32",
        "neutral": "#F9A825",
        "bad": "#C62828",
        "maximum": "#08519C",
        "center": "#9ECAE1",
        "minimum": "#DEEBF7",
        "null": "#CBD5E1",
        "textClasses": {
            "callout": {"fontSize": 22, "fontFace": "Segoe UI Semibold", "color": "#1F3A5F"},
            "title":   {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "header":  {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "label":   {"fontSize": 9.5, "fontFace": "Segoe UI",          "color": "#64748B"},
        },
        "visualStyles": {
            "cardVisual": {
                "*": {"value": [{"$id": "default", "labelDisplayUnits": 1}]}
            },
            "tableEx": {
                "*": {"columnHeaders": [{"autoSizeColumnWidth": True, "columnAdjustment": "growToFit"}]}
            },
            "page": {
                "*": {"background": [{"color": {"solid": {"color": "#F5F7FA"}}, "transparency": 0}]}
            },
        },
    }
    write_json(REPORT_DIR / "StaticResources" / "RegisteredResources" / THEME_FILENAME, theme_obj)

    def_dir = REPORT_DIR / "definition"
    write_json(def_dir / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    })
    write_json(def_dir / "report.json", {
        "$schema": REPORT_SCHEMA,
        "themeCollection": {
            "customTheme": {
                "name": THEME_FILENAME,
                "reportVersionAtImport": {"visual": "2.9.0", "report": "3.0.0", "page": "2.0.0"},
                "type": "RegisteredResources",
            }
        },
        "resourcePackages": [{
            "name": "RegisteredResources",
            "type": "RegisteredResources",
            "items": [{
                "name": THEME_FILENAME,
                "path": THEME_FILENAME,
                "type": "CustomTheme",
            }],
        }],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "defaultDrillFilterOtherVisuals": True,
        },
    })

    pages_dir = def_dir / "pages"
    page_ids = ["page1_tong_quan", "page2_batch_do_dai", "page3_luccioni_do_luong", "page4_chi_tiet_mo_hinh"]
    write_json(pages_dir / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": page_ids,
        "activePageName": page_ids[0],
    })

    # -------------------------------------------------------------------------
    # PAGE 1: Tổng quan KPI (1280 x 720)
    # -------------------------------------------------------------------------
    wh_med = meas_proj("_Measures", "Wh Trung vi", "Wh/truy vấn")
    vnd_med = meas_proj("_Measures", "VND 1M Trung vi", "VND / 1M")
    p1_visuals = [
        *make_header_bar(
            "p1",
            "DS111 · Tổng quan Điện năng & Chi phí Suy luận Mô hình AI",
            "Google Colab GPU Tesla T4 · 12 mô hình · 5 task · 93 cấu hình (1.019 lần đo sạch) · EVN 2.159,9 VND/kWh · 659,2 gCO₂/kWh",
        ),
        # Slicer row (y=68, h=80, flush full width 1248px: 4 x 303 + 3 x 12)
        make_slicer("p1", "grp", "DimTask", "task_group", "Nhóm task", 16, 68, 303, 80, 10),
        make_slicer("p1", "tsk", "DimTask", "task", "Loại task", 331, 68, 303, 80, 11),
        make_slicer("p1", "bat", "FactByConfig", "batch_size", "Batch size", 646, 68, 303, 80, 12),
        make_slicer("p1", "arch", "DimModel", "architecture", "Kiến trúc mô hình", 961, 68, 303, 80, 13),
        make_kpi_strip("p1", 16, 156, 1248, 92, [
            ("Wh Trung vi", "Trung vị Wh / truy vấn"),
            ("VND 1M Trung vi", "Chi phí / 1 triệu truy vấn"),
            ("kgCO2 1M Trung vi", "Phát thải / 1 triệu truy vấn"),
            ("Bien do Dat Re", "Đắt nhất / Rẻ nhất"),
            ("He so giam Batch 1-8", "Giảm khi Batch 1 → 8"),
        ]),
        # Bottom analytics row (y=256, h=448): Left (616) Wh by Task + Right top (620, 224) GPU/RAM/CPU + Right bottom (620, 212) VND/1M
        make_bar_chart(
            "p1", "wh_task",
            "Hai task sinh nội dung tốn điện gấp 22–39 lần nhóm không sinh (thang log)",
            16, 256, 616, 448,
            "DimTask", "task", [wh_med],
            visual_type="clusteredBarChart",
            log_y=True,
            val_start=0.00001,
            cat_font_size=9.5,
            sort_desc_proj=wh_med,
            data_colors=[("_Measures.Wh Trung vi", "#1F3A5F")],
            tab=100,
        ),
        make_bar_chart(
            "p1", "power_share",
            "Cơ cấu điện CodeCarbon: GPU ~77%, RAM ước lượng ~21%, CPU ~2%",
            644, 256, 620, 224,
            "DimTask", "task",
            [
                meas_proj("_Measures", "GPU Share", "GPU %"),
                meas_proj("_Measures", "RAM Share", "RAM %"),
                meas_proj("_Measures", "CPU Share", "CPU %"),
            ],
            visual_type="hundredPercentStackedBarChart",
            cat_font_size=8.5,
            inner_padding=12,
            data_colors=[
                ("_Measures.GPU Share", "#1F3A5F"),
                ("_Measures.RAM Share", "#2E86AB"),
                ("_Measures.CPU Share", "#94A3B8"),
            ],
            tab=101,
        ),
        make_bar_chart(
            "p1", "vnd_task",
            "Chi phí điện 1 triệu truy vấn theo task (VND, thang log)",
            644, 492, 620, 212,
            "DimTask", "task", [vnd_med],
            visual_type="clusteredBarChart",
            log_y=True,
            val_start=10,
            cat_font_size=8.5,
            inner_padding=12,
            sort_desc_proj=vnd_med,
            data_colors=[("_Measures.VND 1M Trung vi", "#F18F01")],
            tab=102,
        ),
    ]
    write_page(pages_dir, page_ids[0], "1. Tổng quan KPI", p1_visuals)

    # -------------------------------------------------------------------------
    # PAGE 2: Tác động Batch, Độ dài & Kích thước (1280 x 720)
    # -------------------------------------------------------------------------
    p2_visuals = [
        *make_header_bar(
            "p2",
            "Tác động của Batch size, Độ dài Input/Output và Kích thước Mô hình",
            "Tương tác mạnh giữa yếu tố cấu hình và nhóm task · Batch 1 → 8 giảm 6,14× ở task sinh, 1,64× ở task không sinh",
        ),
        make_slicer("p2", "grp", "DimTask", "task_group", "Nhóm task", 16, 68, 408, 80, 10),
        make_slicer("p2", "tsk", "DimTask", "task", "Loại task", 436, 68, 408, 80, 11),
        make_slicer("p2", "mod", "DimModel", "model_short", "Mô hình AI", 856, 68, 408, 80, 12),
        # 2x2 Analytical Grid (y=156..426 and y=438..708)
        make_line_chart(
            "p2", "batch_line",
            "Batch 1 → 8 giảm mạnh ở task sinh (5,9–6,9×); 8 → 32 chỉ giảm thêm 1,1×",
            16, 156, 616, 270,
            "FactByConfig", "batch_size", "DimTask", "task",
            wh_med, log_y=True, tab=100,
        ),
        make_line_chart(
            "p2", "output_line",
            "Điện năng tăng gần tỉ lệ thuận với số token output (0: không sinh; 20–100: sinh)",
            644, 156, 620, 270,
            "FactByConfig", "output_len", "DimTask", "task",
            wh_med, log_y=True, tab=101,
        ),
        make_bar_chart(
            "p2", "input_bar",
            "Độ dài Input (0 / 32 / 128 token) theo nhóm task (thang log)",
            16, 438, 616, 266,
            "FactByConfig", "input_len", [wh_med],
            visual_type="clusteredColumnChart",
            series_proj=col_proj("DimTask", "task"),
            log_y=True, val_start=0.00001, tab=102,
        ),
        make_scatter_chart(
            "p2", "params_scatter",
            "Số tham số (M) vs Wh/truy vấn theo 12 mô hình (ngoại lệ: t5-small)",
            644, 438, 620, 266,
            "DimModel", "model_short", "DimTask", "task",
            meas_proj("_Measures", "Params M", "Tham số (M)"),
            wh_med, log_x=True, log_y=True,
            x_title="Tham số (M)", y_title="Wh / truy vấn", tab=103,
        ),
    ]
    write_page(pages_dir, page_ids[1], "2. Batch & Độ dài", p2_visuals)

    # -------------------------------------------------------------------------
    # PAGE 3: So sánh Luccioni (2024) & Chất lượng đo (1280 x 720)
    # -------------------------------------------------------------------------
    p3_visuals = [
        *make_header_bar(
            "p3",
            "So sánh Luccioni (2024), Chất lượng Phép đo & Kết quả Mô hình Bài 5",
            "Thứ hạng 5 task khớp Luccioni (Spearman 0,80) · CodeCarbon vs NVML r = 0,9997 (độ lệch cộng +10,1 W)",
        ),
        make_kpi_strip("p3", 16, 68, 1248, 86, [
            ("CV Trung vi", "CV % lặp lại (Trung vị)"),
            ("Ti so CC NVML", "Tỉ số CodeCarbon / NVML"),
            ("GPU NVML W", "Công suất GPU NVML"),
            ("So cau hinh", "Tổng cấu hình đo"),
            ("So lan do sach", "Lần đo sau làm sạch"),
        ]),
        make_bar_chart(
            "p3", "luccioni_cmp",
            "Nhóm đo T4 (xanh đậm) thấp hơn Luccioni A100 (cam) 6–36× (kWh/1.000q, log)",
            16, 162, 616, 266,
            "DimTask", "task",
            [
                meas_proj("_Measures", "T4 kWh 1000q", "Nhóm đo T4 (kWh/1.000q)"),
                meas_proj("_Measures", "Luccioni kWh 1000q", "Luccioni 2024 A100"),
            ],
            visual_type="clusteredBarChart",
            log_y=True,
            val_start=0.00005,
            cat_font_size=8.5,
            data_colors=[
                ("_Measures.T4 kWh 1000q", "#1F3A5F"),
                ("_Measures.Luccioni kWh 1000q", "#F18F01"),
            ],
            tab=100,
        ),
        make_scatter_chart(
            "p3", "cc_nvml_scatter",
            "Tỉ số CodeCarbon/NVML theo công suất GPU NVML (93 cấu hình)",
            644, 162, 620, 266,
            "FactByConfig", "config_key", "DimTask", "task",
            meas_proj("_Measures", "GPU NVML W", "GPU NVML (W)"),
            meas_proj("_Measures", "Ti so CC NVML", "CodeCarbon / NVML"),
            log_x=False, log_y=False,
            x_title="GPU NVML (W)", y_title="CC / NVML", tab=101,
        ),
        make_table(
            "p3", "model_bench_tbl",
            "Bảng so sánh mô hình dự đoán Bài 5 (Cách A, Cách B cân bằng 12 MH, Macro 12 MH & Cách C)",
            16, 440, 1248, 264,
            [
                col_proj("ModelBenchmark", "model_name", display_name="Mô hình"),
                agg_proj("ModelBenchmark", "A_R2", 1, "Average of", "A R²"),
                agg_proj("ModelBenchmark", "A_med_pct", 1, "Average of", "A Sai TV (%)"),
                agg_proj("ModelBenchmark", "B_R2", 1, "Average of", "B R² (CB 12MH)"),
                agg_proj("ModelBenchmark", "B_med_pct", 1, "Average of", "B Sai TV (%)"),
                agg_proj("ModelBenchmark", "B_p90_pct", 1, "Average of", "B p90 (%)"),
                agg_proj("ModelBenchmark", "B_macro_model_pct", 1, "Average of", "B Macro 12MH (%)"),
                agg_proj("ModelBenchmark", "B_macro_task_pct", 1, "Average of", "B Macro 5T (%)"),
                agg_proj("ModelBenchmark", "C_R2", 1, "Average of", "C R²"),
                agg_proj("ModelBenchmark", "C_med_pct", 1, "Average of", "C Sai TV (%)"),
            ],
            show_totals=False,
            tab=102,
        ),
    ]
    write_page(pages_dir, page_ids[2], "3. Luccioni & Đo lường", p3_visuals)

    # -------------------------------------------------------------------------
    # PAGE 4: Chi tiết 12 Mô hình & 93 Cấu hình (1280 x 720)
    # -------------------------------------------------------------------------
    p4_visuals = [
        *make_header_bar(
            "p4",
            "Chi tiết 12 Mô hình AI & Bảng tra cứu 93 Cấu hình đo",
            "Xếp hạng trung vị điện năng theo mô hình và bảng đầy đủ 93 cấu hình (đã gộp 10–11 lần lặp)",
        ),
        make_slicer("p4", "grp", "DimTask", "task_group", "Nhóm task", 16, 68, 303, 80, 10),
        make_slicer("p4", "tsk", "DimTask", "task", "Loại task", 331, 68, 303, 80, 11),
        make_slicer("p4", "bat", "FactByConfig", "batch_size", "Batch size", 646, 68, 303, 80, 12),
        make_slicer("p4", "arch", "DimModel", "architecture", "Kiến trúc", 961, 68, 303, 80, 13),
        make_bar_chart(
            "p4", "rank_models",
            "Xếp hạng 12 mô hình AI theo trung vị Wh/truy vấn (thang log)",
            16, 156, 1248, 286,
            "DimModel", "model_short", [wh_med],
            visual_type="clusteredBarChart",
            log_y=True,
            val_start=0.00001,
            cat_font_size=8.5,
            inner_padding=8,
            sort_desc_proj=wh_med,
            data_colors=[("_Measures.Wh Trung vi", "#1F3A5F")],
            tab=100,
        ),
        make_table(
            "p4", "cfg_detail_tbl",
            "Bảng tra cứu chi tiết 93 cấu hình đo (FactByConfig)",
            16, 452, 1248, 254,
            [
                col_proj("FactByConfig", "model_short", display_name="Mô hình"),
                col_proj("FactByConfig", "task", display_name="Task"),
                col_proj("FactByConfig", "architecture", display_name="Kiến trúc"),
                col_proj("FactByConfig", "params_million", display_name="Params (M)"),
                col_proj("FactByConfig", "batch_size", display_name="Batch"),
                col_proj("FactByConfig", "input_len", display_name="Input"),
                col_proj("FactByConfig", "output_len", display_name="Output"),
                meas_proj("_Measures", "Wh Trung vi", "Wh / truy vấn"),
                meas_proj("_Measures", "VND 1M Trung vi", "VND / 1M"),
                meas_proj("_Measures", "kgCO2 1M Trung vi", "kgCO₂ / 1M"),
                meas_proj("_Measures", "GPU NVML W", "NVML (W)"),
                meas_proj("_Measures", "CV Trung vi", "CV %"),
            ],
            sort_desc_proj=wh_med,
            show_totals=True,
            tab=101,
        ),
    ]
    write_page(pages_dir, page_ids[3], "4. Chi tiết Mô hình", p4_visuals)


def main() -> None:
    if PROJ_DIR.exists():
        shutil.rmtree(PROJ_DIR)
    PROJ_DIR.mkdir(parents=True, exist_ok=True)

    # Root .pbip pointer
    write_json(PROJ_DIR / f"{PROJ_NAME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{PROJ_NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })

    build_semantic_model()
    build_report()

    all_files = sorted(p for p in PROJ_DIR.rglob("*") if p.is_file())
    print(f"Generated Power BI Project: {PROJ_DIR / (PROJ_NAME + '.pbip')}")
    print(f"Total files created: {len(all_files)}")


if __name__ == "__main__":
    main()
