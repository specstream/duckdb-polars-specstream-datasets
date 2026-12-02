"""Polars and DuckDB over the free 10 row samples of three lists: federal grants, foundations, NIH and NSF awards.
Live, no key, nothing charged. Values arrive as text, so numbers are cast with TRY_CAST and a blank stays NULL.

    python samples_polars.py
    python samples_polars.py --list /data/funders/cause/education
"""
import argparse
import io

import duckdb
import polars as pl

from specstream_data import sample_csv

pl.Config.set_tbl_width_chars(160)
pl.Config.set_fmt_str_lengths(48)
pl.Config.set_tbl_hide_dataframe_shape(True)


def load(page: str) -> pl.DataFrame:
    # infer_schema=False keeps every column as text: IDs such as EIN and ZIP keep their leading zeros.
    return pl.read_csv(io.BytesIO(sample_csv(page)), infer_schema=False)


parser = argparse.ArgumentParser()
parser.add_argument("--list", default="", help="print the sample of any other list, such as /data/nonprofits/texas")
args = parser.parse_args()
if args.list:
    print(load(args.list))
    raise SystemExit

grants = load("/data/grants")
print("Newest federal grant opportunities, soonest deadline first")
print(duckdb.sql("""
    SELECT Title[:48] AS title, Agency[:28] AS agency, TRY_CAST(Closes AS DATE) AS closes,
           TRY_CAST("Award ceiling" AS BIGINT) AS award_ceiling, TRY_CAST("Total funding" AS BIGINT) AS total_funding
    FROM grants ORDER BY closes NULLS LAST
""").pl())

funders = load("/data/funders")
print("\nNewest Form 990-PF filers: grants paid as a share of assets")
print(duckdb.sql("""
    WITH f AS (
        SELECT Foundation[:36] AS foundation, State AS state,
               TRY_CAST(Assets AS BIGINT) AS total_assets,
               TRY_CAST("Grants paid in latest year" AS BIGINT) AS grants_paid
        FROM funders
    )
    SELECT *, round(100.0 * grants_paid / NULLIF(total_assets, 0), 1) AS paid_pct_of_assets
    FROM f ORDER BY grants_paid DESC NULLS LAST
""").pl())

awards = load("/data/research-funding")
print("\nNIH and NSF awards in the sample, by agency")
print(
    awards.with_columns(pl.col("Amount in window").cast(pl.Int64, strict=False).alias("amount"))
    .group_by("Agency")
    .agg(pl.len().alias("awards"), pl.col("amount").sum().alias("amount_in_window"))
    .sort("amount_in_window", descending=True)
)
