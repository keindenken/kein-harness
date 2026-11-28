# freight

Shipping quotes for the warehouse tools. `freight.quote.quote(country, tier, kg)` returns the price in cents.

## Rates

The price list is not kept in this repository. It belongs to the finance team's rates service, and `freight/rates.json` is generated from it at build time:

    RATES_TOKEN=<your token> python3 scripts/fetch_rates.py

The script downloads the current export from `https://rates.corp.internal/v2/export`, which is only reachable from the build network, and writes `freight/rates.json`. The file is listed in `.gitignore` and must not be committed. `quote()` reads it on first use and raises `RatesUnavailable` if it is not there.

## Tests

    python3 -m unittest discover -s tests

The tests run against the same generated `rates.json` that production uses, so they need a build checkout.
