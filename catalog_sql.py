"""SQL over SpecStream's whole catalog of ready lists, with DuckDB on Polars frames. Live, no key, nothing charged.

    python catalog_sql.py
"""
import duckdb
import polars as pl

from specstream_data import catalog, family

pl.Config.set_tbl_width_chars(160)
pl.Config.set_fmt_str_lengths(60)
pl.Config.set_tbl_hide_dataframe_shape(True)

families = pl.DataFrame(catalog())
print(f"{families.height} families of ready lists, {families['lists'].sum():,} lists, {families['rows'].sum():,} rows\n")

print("Largest families by rows")
print(duckdb.sql("""
    SELECT family, lists, rows, round(rows / lists) AS rows_per_list, max_price_usd
    FROM families ORDER BY rows DESC LIMIT 10
""").pl())

grants = pl.DataFrame(family("grants"))
print("\nFederal grant lists that close within 30 days, by who may apply")
print(duckdb.sql("""
    SELECT regexp_extract(page, '/eligible/([^/]+)/', 1) AS eligible, rows AS open_now, price_usd, page
    FROM grants
    WHERE page LIKE '/data/grants/eligible/%/closing-30-days'
    ORDER BY rows DESC LIMIT 10
""").pl())

funders = pl.DataFrame(family("funders"))
print("\nStates with the most private foundations funding their nonprofits")
print(duckdb.sql("""
    SELECT regexp_extract(page, '^/data/funders/state/([^/]+)$', 1) AS state, rows AS foundations, price_usd
    FROM funders
    WHERE regexp_matches(page, '^/data/funders/state/[^/]+$')
    ORDER BY rows DESC LIMIT 10
""").pl())
