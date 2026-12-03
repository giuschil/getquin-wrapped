# data.json schema

All amounts are numbers (not strings), in the portfolio currency.
Percentages are numbers already in percentage points (22.18 = 22.18%).
Optional fields, when missing, make the script skip the slide that uses them.

| Field | Required | From getquin |
|---|---|---|
| `portfolio_name` | no | name of the portfolio tab |
| `title` | no | title of the first slide (default "Your year in the markets") |
| `date` | yes | date the data was read, free text ("4 December 2026") |
| `currency` | no | currency symbol, default "€" |
| `total_value` | yes | Total Net Worth |
| `invested_capital` | yes | Invested capital |
| `cash` | no | Cash row of the Positions table |
| `price_gain` | no | Price gain |
| `dividends` | no | Dividends |
| `realized_gain` | no | Realized gain; negative number if it is a loss |
| `transaction_costs` | no | Transaction costs, **positive** |
| `ongoing_costs` | no | Ongoing costs |
| `total_return` | no | Total return; computed if missing |
| `irr` | no | Internal rate of return (%) |
| `twr` | no | True time-weighted rate of return (%) |
| `holdings` | yes | list of open positions (see below) |
| `sold` | no | list of closed positions (see below) |
| `dividend_payments` | no | list of dividend payments (see below) |

`holdings[]`: `name`, `ticker`, `value` (market value), `cost` (total buy-in),
`group` (category you choose). Cash does **not** go here, it goes in `cash`.

`sold[]`: `name`, `ticker`, `days` (holding period, integer; leave out if missing),
`gain` (amount, signed), `gain_pct` (%, with the same sign as `gain`).

`dividend_payments[]`: `name`, `amount`, `month` ("YYYY-MM", from the payment date).
