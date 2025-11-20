from datetime import datetime, timedelta
from pathlib import Path
import os

import pandas as pd
try:
    from supabase import create_client, Client  # type: ignore
except Exception:
    create_client = None
    Client = None  # type: ignore

BASE_DIR = Path(__file__).resolve().parent
EXCEL_FILE = BASE_DIR / "keuangan.xlsx"


COLUMNS = [
    "Tanggal",
    "Deskripsi",
    "Tipe",
    "Kategori",
    "Jumlah",
    "Catatan",
]


def _load_df() -> pd.DataFrame:
    if EXCEL_FILE.exists():
        df = pd.read_excel(EXCEL_FILE)
        if "Tanggal" in df.columns:
            df["Tanggal"] = pd.to_datetime(df["Tanggal"])
        return df
    return pd.DataFrame(columns=COLUMNS)


def _save_df(df: pd.DataFrame) -> None:
    df.to_excel(EXCEL_FILE, index=False)


def _supabase_client():
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if not url or not key or create_client is None:
        return None
    try:
        return create_client(url, key)
    except Exception:
        return None


def save_transaction(date: datetime, description: str, tx_type: str, category: str, amount: float, note: str | None = None) -> None:
    sb = _supabase_client()
    payload = {
        "Tanggal": date.isoformat(),
        "Deskripsi": description,
        "Tipe": tx_type,
        "Kategori": category,
        "Jumlah": float(amount),
        "Catatan": note or "",
    }
    if sb is not None:
        try:
            sb.table("transactions").insert(payload).execute()
            return
        except Exception:
            pass

    df = _load_df()
    payload["Tanggal"] = date
    df = pd.concat([df, pd.DataFrame([payload])], ignore_index=True)
    _save_df(df)


def get_summary(ref_date: datetime, period: str = "harian") -> dict:
    sb = _supabase_client()
    df: pd.DataFrame
    df = _load_df()
    if df.empty:
        df = pd.DataFrame(columns=COLUMNS)

    if period == "mingguan":
        start = ref_date - timedelta(days=ref_date.weekday())
        end = start + timedelta(days=6)
    elif period == "bulanan":
        start = ref_date.replace(day=1)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1) - timedelta(days=1)
        else:
            end = start.replace(month=start.month + 1) - timedelta(days=1)
    else:
        start = ref_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)

    if sb is not None:
        try:
            resp = (
                sb.table("transactions")
                .select("*")
                .gte("Tanggal", start.isoformat())
                .lte("Tanggal", end.isoformat())
                .execute()
            )
            records = resp.data or []
            if records:
                df = pd.DataFrame(records)
                if "Tanggal" in df.columns:
                    df["Tanggal"] = pd.to_datetime(df["Tanggal"])
        except Exception:
            pass

    mask = (df.get("Tanggal") >= start) & (df.get("Tanggal") <= end)
    df_period = df.loc[mask].copy() if not df.empty else pd.DataFrame(columns=COLUMNS)

    total_pemasukan = df_period.loc[df_period["Tipe"] == "Pemasukan", "Jumlah"].sum()
    total_pengeluaran = df_period.loc[df_period["Tipe"] == "Pengeluaran", "Jumlah"].sum()

    saldo = total_pemasukan - total_pengeluaran

    per_kategori = (
        df_period.groupby(["Kategori", "Tipe"])["Jumlah"]
        .sum()
        .reset_index()
        .to_dict(orient="records")
    )

    return {
        "total_pemasukan": float(total_pemasukan),
        "total_pengeluaran": float(total_pengeluaran),
        "saldo": float(saldo),
        "per_kategori": per_kategori,
    }
