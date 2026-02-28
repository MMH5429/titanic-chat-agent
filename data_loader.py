"""Loads the Titanic dataset, downloading it once if not present locally."""

import io
from pathlib import Path

import pandas as pd
import requests

DATA_DIR = Path(__file__).parent / "data"
CSV_PATH = DATA_DIR / "titanic.csv"
# Public mirror of the standard Kaggle Titanic training set (891 rows)
DOWNLOAD_URL = "https://raw.githubusercontent.com/datasciencedojo/datasets/master/titanic.csv"

_cached_df: pd.DataFrame | None = None


def load_titanic() -> pd.DataFrame:
    """Return the Titanic DataFrame, caching it after the first load."""
    global _cached_df
    if _cached_df is not None:
        return _cached_df

    if CSV_PATH.exists():
        _cached_df = pd.read_csv(CSV_PATH)
        return _cached_df

    # Download and persist locally
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        resp = requests.get(DOWNLOAD_URL, timeout=15)
        resp.raise_for_status()
        CSV_PATH.write_text(resp.text, encoding="utf-8")
        _cached_df = pd.read_csv(io.StringIO(resp.text))
        return _cached_df
    except Exception as exc:
        # Last-resort: seaborn ships its own copy
        try:
            import seaborn as sns  # type: ignore

            df = sns.load_dataset("titanic")
            df = df.rename(
                columns={
                    "survived": "Survived",
                    "pclass": "Pclass",
                    "sex": "Sex",
                    "age": "Age",
                    "sibsp": "SibSp",
                    "parch": "Parch",
                    "fare": "Fare",
                    "embarked": "Embarked",
                }
            )
            df["Survived"] = df["Survived"].astype(int)
            _cached_df = df
            return _cached_df
        except Exception:
            raise RuntimeError(
                f"Could not load Titanic dataset — download failed ({exc}) "
                "and seaborn fallback is unavailable. "
                "Please place titanic.csv in the data/ folder manually."
            )
