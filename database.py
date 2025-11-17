from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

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


def save_transaction(date: datetime, description: str, tx_type: str, category: str, amount: float, note: str | None = None) -> None:
    df = _load_df()
    new_row = {
        "Tanggal": date,
        "Deskripsi": description,
        "Tipe": tx_type,
        "Kategori": category,
        "Jumlah": amount,
        "Catatan": note or "",
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    _save_df(df)


def get_summary(ref_date: datetime, period: str = "harian") -> dict:
    df = _load_df()
    if df.empty:
        return {
            "total_pemasukan": 0,
            "total_pengeluaran": 0,
            "saldo": 0,
            "per_kategori": {},
        }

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

    mask = (df["Tanggal"] >= start) & (df["Tanggal"] <= end)
    df_period = df.loc[mask].copy()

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
