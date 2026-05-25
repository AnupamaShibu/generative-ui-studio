"""
input_processor.py
Converts uploaded files into:
  - extracted_text  : str  — rich data profile + raw content
  - image_payloads  : list — OpenAI vision-compatible image dicts
  - upload_labels   : list — display names for the UI badges
"""

from __future__ import annotations
import base64
import io
from typing import Tuple, List, Dict, Any

import streamlit as st


def process_uploads(
    files: list,
) -> Tuple[str, List[Dict[str, Any]], List[str]]:
    extracted_text  = ""
    image_payloads: List[Dict[str, Any]] = []
    upload_labels:  List[str]            = []

    for f in files:
        name  = f.name
        ftype = name.rsplit(".", 1)[-1].lower()
        upload_labels.append(name)

        try:
            if ftype in ("png", "jpg", "jpeg", "webp"):
                b64  = base64.b64encode(f.read()).decode()
                mime = f"image/{'jpeg' if ftype in ('jpg','jpeg') else ftype}"
                image_payloads.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{b64}", "detail": "high"},
                })

            elif ftype == "csv":
                text = _safe_read(f)
                extracted_text += _profile_csv_text(text, name)

            elif ftype == "txt":
                text = _safe_read(f)
                extracted_text += f"\n\n[FILE: {name}]\n{text}"

            elif ftype == "json":
                text = _safe_read(f)
                extracted_text += f"\n\n[FILE: {name} — JSON]\n{text}"

            elif ftype in ("xlsx", "xls"):
                extracted_text += _read_excel(f, name)

            elif ftype == "pdf":
                extracted_text += _read_pdf(f, name)
            
            elif ftype == "py":
                text = _safe_read(f)
                extracted_text += f"\n\n[FILE: {name} — Python source code]\n```python\n{text}\n```"

            else:
                extracted_text += f"\n\n[FILE: {name} — unsupported type, skipped]"

        except Exception as e:
            extracted_text += f"\n\n[FILE: {name} — error reading: {e}]"

    return extracted_text, image_payloads, upload_labels


# ── helpers ───────────────────────────────────────────────────────────────────

def _safe_read(f) -> str:
    raw = f.read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


def _profile_dataframe(df, sheet_name: str = "") -> str:
    """
    Produces a rich text profile of a DataFrame so the LLM understands
    the data structure, types, and statistics before generating UI.
    """
    import pandas as pd

    label = f"Sheet: {sheet_name}\n" if sheet_name else ""
    out   = label

    # Basic shape
    out += f"  Rows: {len(df)}  |  Columns: {len(df.columns)}\n"
    out += f"  Column names: {list(df.columns)}\n\n"

    # Per-column profile
    out += "  Column profiles:\n"
    for col in df.columns:
        series = df[col].dropna()
        dtype  = str(df[col].dtype)

        if pd.api.types.is_numeric_dtype(df[col]):
            out += (
                f"    • {col} [numeric]: "
                f"min={series.min()}, max={series.max()}, "
                f"mean={round(series.mean(), 2)}, sum={round(series.sum(), 2)}, "
                f"nulls={df[col].isna().sum()}\n"
            )
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            out += (
                f"    • {col} [datetime]: "
                f"from {series.min()} to {series.max()}\n"
            )
        else:
            top_vals = series.value_counts().head(5).to_dict()
            unique   = series.nunique()
            out += (
                f"    • {col} [text/category]: "
                f"{unique} unique values, top 5: {top_vals}\n"
            )

    # Full data as CSV (capped at 300 rows to stay within token limits)
    out += "\n  Full data (CSV):\n"
    out += df.head(300).to_csv(index=False)
    if len(df) > 300:
        out += f"\n  ... ({len(df) - 300} more rows truncated)\n"

    return out


def _profile_csv_text(text: str, name: str) -> str:
    """Parse CSV text through pandas for a rich profile."""
    try:
        import pandas as pd
        df  = pd.read_csv(io.StringIO(text))
        out = f"\n\n[FILE: {name} — CSV]\n"
        out += _profile_dataframe(df)
        return out
    except Exception:
        # Fallback to raw text if pandas fails
        return f"\n\n[FILE: {name} — CSV]\n{text}"


def _read_excel(f, name: str) -> str:
    try:
        import pandas as pd

        raw  = f.read()
        dfs  = pd.read_excel(io.BytesIO(raw), sheet_name=None)
        out  = f"\n\n[FILE: {name} — Excel | {len(dfs)} sheet(s)]\n"
        out += "=" * 60 + "\n"

        for sheet, df in dfs.items():
            out += f"\n{'─'*40}\n"
            out += _profile_dataframe(df, sheet_name=sheet)

        return out

    except ImportError:
        return f"\n\n[FILE: {name} — install openpyxl: pip install openpyxl]"
    except Exception as e:
        return f"\n\n[FILE: {name} — Excel read error: {e}]"


def _read_pdf(f, name: str) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(f.read()))
        pages  = [p.extract_text() or "" for p in reader.pages]
        text   = "\n".join(pages)
        return f"\n\n[FILE: {name} — PDF, {len(reader.pages)} pages]\n{text}"
    except ImportError:
        pass

    try:
        from pdfminer.high_level import extract_text as pm_extract
        text = pm_extract(io.BytesIO(f.read()))
        return f"\n\n[FILE: {name} — PDF]\n{text}"
    except ImportError:
        return (
            f"\n\n[FILE: {name} — PDF detected but no PDF library found. "
            "Install pypdf: pip install pypdf]"
        )
    except Exception as e:
        return f"\n\n[FILE: {name} — PDF read error: {e}]"
