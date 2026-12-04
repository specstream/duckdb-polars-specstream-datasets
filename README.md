# DuckDB and Polars over SpecStream's ready data lists: live SQL and DataFrames with no key

Python analytics starter for [SpecStream](https://specstream.ai/data?src=gh-duckdb-polars), the live web data engine. Query the whole catalog of ready lists with DuckDB SQL on Polars frames, analyse free CSV samples of any list, and with a key pull rows into Parquet. Every script runs live; the first two need no key and charge nothing.

| Script | Reads | Key |
|---|---|---|
| `catalog_sql.py` | `specstream.ai/data/lists.json` and one file per family: every list with its rows, price and period | no |
| `samples_polars.py` | the free 10 row CSV sample of federal grants, foundations and NIH and NSF awards, or any list | no |
| `rows_to_parquet.py` | rows of any list by API, capped by `--max-cents`, written to Parquet | yes |

## Run

```bash
git clone https://github.com/specstream/duckdb-polars-specstream-datasets
cd duckdb-polars-specstream-datasets
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt          # duckdb, polars, pyarrow
python catalog_sql.py                    # live, no key, nothing charged
python samples_polars.py
```

Run on December 2, 2026 with DuckDB 2.0.1 and Polars 2.2.0:

```
73 families of ready lists, 320,883 lists, 190,241,414 rows

Largest families by rows
┌────────────────────────┬───────┬──────────┬───────────────┬───────────────┐
│ family                 ┆ lists ┆ rows     ┆ rows_per_list ┆ max_price_usd │
╞════════════════════════╪═══════╪══════════╪═══════════════╪═══════════════╡
│ businesses             ┆ 63713 ┆ 39578217 ┆ 621.0         ┆ 2256.43       │
│ uk-companies           ┆ 15876 ┆ 23138387 ┆ 1457.0        ┆ 2330.46       │
│ awards                 ┆ 16066 ┆ 16997664 ┆ 1058.0        ┆ 2528.68       │
│ france-companies       ┆ 31818 ┆ 14619959 ┆ 459.0         ┆ 1641.28       │
│ lei                    ┆ 8097  ┆ 13247294 ┆ 1636.0        ┆ 2537.3        │

States with the most private foundations funding their nonprofits
┌──────────────────────┬─────────────┬───────────┐
│ state                ┆ foundations ┆ price_usd │
╞══════════════════════╪═════════════╪═══════════╡
│ new-york             ┆ 26143       ┆ 341.43    │
│ california           ┆ 19497       ┆ 274.97    │
│ florida              ┆ 14994       ┆ 229.94    │

Newest Form 990-PF filers: grants paid as a share of assets
┌──────────────────────────────────────┬───────┬──────────────┬─────────────┬────────────────────┐
│ foundation                           ┆ state ┆ total_assets ┆ grants_paid ┆ paid_pct_of_assets │
╞══════════════════════════════════════╪═══════╪══════════════╪═════════════╪════════════════════╡
│ Zimmerman Foundation Inc             ┆ FL    ┆ 9195172      ┆ 388350      ┆ 4.2                │
│ Steven Broitman Foundation           ┆ DE    ┆ 6158194      ┆ 251000      ┆ 4.1                │
```

## How the SQL meets the frames

DuckDB reads a Polars DataFrame by its Python name and returns Polars with `.pl()`, through Arrow with no copy:

```python
import duckdb, polars as pl, io
from specstream_data import catalog, family, sample_csv

families = pl.DataFrame(catalog())
duckdb.sql("SELECT family, rows FROM families ORDER BY rows DESC LIMIT 5").pl()

grants = pl.read_csv(io.BytesIO(sample_csv("/data/grants")), infer_schema=False)
duckdb.sql('SELECT Title, TRY_CAST(Closes AS DATE) AS closes, TRY_CAST("Award ceiling" AS BIGINT) AS ceiling FROM grants')
```

Sample values arrive as text, with a blank where the source has none. Read with `infer_schema=False` so an EIN or ZIP keeps its leading zeros, and cast in SQL with `TRY_CAST`, so a blank becomes `NULL` and never fails the query. Amounts can pass two billion, so cast them to `BIGINT`.

Any list's sample works the same way: `python samples_polars.py --list /data/nonprofits/texas`. Find list paths in `catalog_sql.py`'s output or at [specstream.ai/data](https://specstream.ai/data).

## With a key: rows to Parquet

```bash
export SPECSTREAM_API_KEY=your_key
python rows_to_parquet.py /data/grants --max-cents 0                       # prices the rows, charges nothing
python rows_to_parquet.py /data/grants --max-cents 300 --since 2026-11-01   # rows up to $3, writes grants.parquet
python rows_to_parquet.py /data/funders/state/texas --max-cents 500 --new-only
```

Get a key under Agents & API at [specstream.ai/workspace](https://specstream.ai/workspace). A row costs 5¢ the first time your account takes it, and a row it had comes again free; `--max-cents` is the most a run can spend. `--new-only` takes only rows your key has not had, so a nightly run is a feed.

## Prices

| | Price |
|---|---|
| Catalog, list files and 10 row samples | free, no key |
| Rows by API | 5¢ a row the first time, free after |
| A whole list as CSV or Excel, from its page | 5¢ a row for the first 2,000 rows and 1¢ after, $15 at least |
| [Monthly Pro Pass](https://specstream.ai/v1/billing/credit-plans/checkout?plan=starter) | $49 a month: 5,000 ready list rows a month across every list and $49 of API credit |
| Free credit on sign-up | $2, which is 2,000 fast searches, no card |
| Fast web search / Extract API | $1 per 1,000 searches / $0.80 per 1,000 pages |

## Links

* Every ready list: [specstream.ai/data](https://specstream.ai/data)
* The catalog as JSON: [specstream.ai/data/lists.json](https://specstream.ai/data/lists.json)
* Federal grants: [specstream.ai/data/grants](https://specstream.ai/data/grants)
* Foundation funders: [specstream.ai/data/funders](https://specstream.ai/data/funders)
* Prices: [specstream.ai/pricing](https://specstream.ai/pricing)

## Related data and plans

* Open samples with DOIs: [UK new companies 2026](https://zenodo.org/records/24810777), [industrial manufacturers in 45 countries](https://zenodo.org/records/24808956) and [chain store locations across 11 countries](https://zenodo.org/records/24814024)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT. The data keeps the terms of its official source.
