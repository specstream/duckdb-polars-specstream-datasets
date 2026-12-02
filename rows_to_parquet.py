"""Pull rows of any list with your key into Polars, query them with DuckDB and save Parquet.

    export SPECSTREAM_API_KEY=your_key
    python rows_to_parquet.py /data/grants --max-cents 0                      # prices the rows, charges nothing
    python rows_to_parquet.py /data/grants --max-cents 300 --since 2026-11-01  # rows up to $3, then grants.parquet
"""
import argparse

import duckdb
import polars as pl

from specstream_data import SpecStreamError, rows

parser = argparse.ArgumentParser()
parser.add_argument("page", help="a list path, such as /data/funders/state/texas")
parser.add_argument("--max-cents", type=int, default=0, help="the most this run may cost; 0 only prices the rows")
parser.add_argument("--since", default="", help="rows dated on or after YYYY-MM-DD")
parser.add_argument("--new-only", action="store_true", help="only rows this key has not had")
parser.add_argument("--out", default="", help="Parquet file to write (default: the list's last path part)")
args = parser.parse_args()

try:
    found = rows(args.page, args.max_cents, since=args.since, new_only=args.new_only)
except SpecStreamError as error:
    raise SystemExit(str(error)) from None
if isinstance(found, dict):
    print(f"{found.get('rows_waiting', 0):,} rows waiting, ${(found.get('price_cents_all') or 0) / 100:,.2f} in all. "
          "Run again with --max-cents to take them.")
    raise SystemExit

frame = pl.DataFrame(found, infer_schema_length=None)
out = args.out or args.page.rstrip("/").rsplit("/", 1)[-1] + ".parquet"
frame.write_parquet(out)
print(duckdb.sql("SELECT count(*) AS rows FROM frame").pl())
print(f"Wrote {out}: {frame.height:,} rows, {frame.width} columns")
