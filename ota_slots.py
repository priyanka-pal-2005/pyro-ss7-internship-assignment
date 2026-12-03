"""OTA delivery-time slot analysis (Pyro assignment, Part D, Q13).

Usage:  python ota_slots.py [ota_report_sample.csv]

Delivery time per TIMSI = first CDT -> last MDT among DELIVERED rows.
Slots are [0,5) [5,10) [10,15) [15,60) [60,inf) minutes (upper bound exclusive).
Output: slot table on screen + bar chart saved as ota_slots.png.

Author: Priyanka Pal
"""

import sys

import matplotlib
matplotlib.use("Agg")                       # no display needed
import matplotlib.pyplot as plt
import pandas as pd

SLOTS = [                                   # (label, lower_sec, upper_sec)
    ("0-5 min",     0,     300),
    ("5-10 min",    300,   600),
    ("10-15 min",   600,   900),
    ("15-60 min",   900,   3600),
    ("over 60 min", 3600,  float("inf")),
]


def load(path: str) -> pd.DataFrame:
    # dtype=str keeps the leading zeros of the TIMSI (pandas would turn 0010... into an int)
    df = pd.read_csv(path, dtype={"TIMSI": str, "DLR_STATUS": str})
    df.columns = df.columns.str.strip().str.upper()
    df["TIMSI"] = df["TIMSI"].str.strip()
    df["DLR_STATUS"] = df["DLR_STATUS"].str.strip().str.upper()
    # errors="coerce": empty or malformed timestamps become NaT instead of crashing
    df["CDT"] = pd.to_datetime(df["CDT"], errors="coerce")
    df["MDT"] = pd.to_datetime(df["MDT"], errors="coerce")
    return df


def delivery_times(df: pd.DataFrame) -> pd.DataFrame:
    """One row per TIMSI with delivery_sec (NaN if it was never delivered)."""
    first_cdt = df.groupby("TIMSI")["CDT"].min()
    ok = df[(df["DLR_STATUS"] == "DELIVERED") & df["MDT"].notna()]
    last_mdt = ok.groupby("TIMSI")["MDT"].max()
    out = pd.DataFrame({"first_cdt": first_cdt}).join(last_mdt.rename("last_mdt"))
    out["delivery_sec"] = (out["last_mdt"] - out["first_cdt"]).dt.total_seconds()
    out.loc[out["delivery_sec"] < 0, "delivery_sec"] = float("nan")   # clock-skew / bad data
    out["delivery_min"] = out["delivery_sec"] / 60
    return out


def slot_table(times: pd.DataFrame) -> pd.DataFrame:
    secs = times["delivery_sec"].dropna()
    counts = [int(((secs >= lo) & (secs < hi)).sum()) for _, lo, hi in SLOTS]
    table = pd.DataFrame({"slot": [s[0] for s in SLOTS], "timsi_count": counts})
    total = table["timsi_count"].sum()
    if total:
        table["pct"] = (100 * table["timsi_count"] / total).round(2)
        # cumulate the raw counts, not the rounded pct, so rounding errors do not pile up
        table["cumulative_pct"] = (100 * table["timsi_count"].cumsum() / total).round(2)
    else:                                   # nothing delivered at all
        table["pct"] = 0.0
        table["cumulative_pct"] = 0.0
    return table


def save_chart(table: pd.DataFrame, path: str = "ota_slots.png") -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(table["slot"], table["pct"], color="#1f3a5f")
    ax.bar_label(bars, labels=[f"{p:.1f}%" for p in table["pct"]], padding=3)
    ax.set_xlabel("Delivery time slot")
    ax.set_ylabel("Share of delivered TIMSIs (%)")
    ax.set_title("OTA delivery time distribution")
    ax.set_ylim(0, max(table["pct"].max() * 1.2, 10))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "ota_report_sample.csv"
    df = load(path)
    times = delivery_times(df)

    never = times.index[times["delivery_sec"].isna()].tolist()
    print(f"TIMSIs in file: {len(times)} | delivered: {len(times) - len(never)} "
          f"| never delivered: {len(never)} {never if never else ''}\n")

    print("Delivery time per TIMSI")
    print(times[["delivery_sec", "delivery_min"]].round(2).to_string(na_rep="-"))

    table = slot_table(times)
    print("\nSlot table (delivered TIMSIs only)")
    print(table.to_string(index=False))

    save_chart(table)
    print("\nSaved ota_slots.png")


if __name__ == "__main__":
    main()
