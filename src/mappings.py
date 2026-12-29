"""Reference mappings for Nassau Candy Distributor factories and product lines."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

import pandas as pd

FACTORIES_COORDINATES: dict[str, dict[str, float]] = {
    "Lot's O' Nuts": {"latitude": 32.881893, "longitude": -111.768036},
    "Wicked Choccy's": {"latitude": 32.076176, "longitude": -81.088371},
    "Sugar Shack": {"latitude": 48.11914, "longitude": -96.18115},
    "Secret Factory": {"latitude": 41.446333, "longitude": -90.565487},
    "The Other Factory": {"latitude": 35.1175, "longitude": -89.971107},
}

# (Division, Product Name, Factory)
PRODUCT_FACTORY_RECORDS: list[tuple[str, str, str]] = [
    ("Chocolate", "Wonka Bar - Nutty Crunch Surprise", "Lot's O' Nuts"),
    ("Chocolate", "Wonka Bar - Fudge Mallows", "Lot's O' Nuts"),
    ("Chocolate", "Wonka Bar -Scrumdiddlyumptious", "Lot's O' Nuts"),
    ("Chocolate", "Wonka Bar - Milk Chocolate", "Wicked Choccy's"),
    ("Chocolate", "Wonka Bar - Triple Dazzle Caramel", "Wicked Choccy's"),
    ("Sugar", "Laffy Taffy", "Sugar Shack"),
    ("Sugar", "SweeTARTS", "Sugar Shack"),
    ("Sugar", "Nerds", "Sugar Shack"),
    ("Sugar", "Fun Dip", "Sugar Shack"),
    ("Other", "Fizzy Lifting Drinks", "Sugar Shack"),
    ("Sugar", "Everlasting Gobstopper", "Secret Factory"),
    ("Sugar", "Hair Toffee", "The Other Factory"),
    ("Other", "Lickable Wallpaper", "Secret Factory"),
    ("Other", "Wonka Gum", "Secret Factory"),
    ("Other", "Kazookles", "The Other Factory"),
]

_DASH_PATTERN = re.compile(r"[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]+")
_HYPHEN_SPACING_PATTERN = re.compile(r"\s*-\s*")
_WHITESPACE_PATTERN = re.compile(r"\s+")


def standardize_label(value: Any) -> str:
    """Clean display labels by normalizing unicode, dashes, and spacing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = unicodedata.normalize("NFKC", str(value)).strip()
    text = _DASH_PATTERN.sub("-", text)
    text = _HYPHEN_SPACING_PATTERN.sub(" - ", text)
    text = _WHITESPACE_PATTERN.sub(" ", text)
    return text.strip()


def normalize_product_key(value: Any) -> str:
    """Return a canonical lowercase key for resilient product-name joins."""
    standardized = standardize_label(value)
    # Remove spaces around hyphens and non-alphanumeric variation for matching
    compact = re.sub(r"\s*-\s*", "-", standardized).lower()
    compact = _WHITESPACE_PATTERN.sub(" ", compact).strip()
    return compact


def get_factories_df() -> pd.DataFrame:
    """Return a DataFrame of factory names and geographic coordinates."""
    rows = [
        {
            "Factory": factory_name,
            "Factory Latitude": coords["latitude"],
            "Factory Longitude": coords["longitude"],
        }
        for factory_name, coords in FACTORIES_COORDINATES.items()
    ]
    return pd.DataFrame(rows)


def get_product_factory_mapping_df() -> pd.DataFrame:
    """Return a normalized product-to-factory reference DataFrame with coordinates."""
    records = []
    for division, raw_product_name, factory in PRODUCT_FACTORY_RECORDS:
        coords = FACTORIES_COORDINATES.get(factory, {})
        canonical_product = standardize_label(raw_product_name)
        records.append(
            {
                "Mapped Division": standardize_label(division),
                "Canonical Product Name": canonical_product,
                "Raw Mapping Product Name": raw_product_name,
                "_product_key": normalize_product_key(raw_product_name),
                "Factory": factory,
                "Factory Latitude": coords.get("latitude"),
                "Factory Longitude": coords.get("longitude"),
            }
        )
    return pd.DataFrame(records)


def join_product_factory_mappings(df: pd.DataFrame, product_col: str = "Product Name") -> pd.DataFrame:
    """
    Merge transaction data with hardcoded product-factory and coordinate mappings.

    Handles minor whitespace and hyphen variations on Product Name during join.
    """
    if df.empty:
        enriched = df.copy()
        for col in ["Factory", "Factory Latitude", "Factory Longitude", "Mapped Division"]:
            if col not in enriched.columns:
                enriched[col] = pd.Series(dtype="object" if col in {"Factory", "Mapped Division"} else "float64")
        return enriched

    mapping_df = get_product_factory_mapping_df()
    enriched = df.copy()
    enriched["_product_key"] = enriched[product_col].map(normalize_product_key)

    merged = enriched.merge(
        mapping_df[
            [
                "_product_key",
                "Canonical Product Name",
                "Mapped Division",
                "Factory",
                "Factory Latitude",
                "Factory Longitude",
            ]
        ],
        on="_product_key",
        how="left",
    )

    # Use canonical product label where matched, otherwise keep standardized original
    merged[product_col] = merged["Canonical Product Name"].fillna(
        merged[product_col].map(standardize_label)
    )
    if "Division" in merged.columns:
        merged["Division"] = merged["Division"].map(standardize_label)
        empty_div = merged["Division"].eq("") | merged["Division"].isna()
        merged.loc[empty_div, "Division"] = merged.loc[empty_div, "Mapped Division"]
        merged["Division"] = merged["Division"].fillna("Unassigned").replace("", "Unassigned")
    else:
        merged["Division"] = merged["Mapped Division"].fillna("Unassigned")

    merged["Factory"] = merged["Factory"].fillna("Unassigned")
    merged = merged.drop(columns=["_product_key", "Canonical Product Name"], errors="ignore")
    return merged
