"""Load raw sEMG logs (K channels) into a tidy DataFrame with timestamps."""
from __future__ import annotations
import pandas as pd


def load_semg(path: str) -> pd.DataFrame:
    """Return columns: t, ch0..chK (raw volts), plus fs metadata. TODO."""
    raise NotImplementedError
