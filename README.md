# Binance Futures Testnet Trading Bot

A lightweight Python CLI application to place **Market**, **Limit**, and **Stop-Limit** orders
on the Binance Futures Demo Trading environment (USDT-M) using direct REST API calls.

---

## Design Decisions

### Why direct REST (`requests`) over `python-binance`?
The `python-binance` library is a third-party wrapper that abstracts away HTTP internals.
For this project, direct REST calls via `requests` were chosen because:
- **Full URL control**: The demo environment requires a specific base URL (`https://demo-fapi.binance.com`).
  The `python-binance` library has known URL mapping issues for testnet/demo keys, often causing
  `-2015 Invalid API-key` errors when pointed at the wrong endpoint.
- **Logging transparency**: With raw `requests`, every parameter, header, and response body
  is directly accessible for structured logging. A wrapper hides these internals.
- **No version lag**: Official Binance API changes (new fields, deprecated params) appear in
  the REST docs immediately; third-party wrappers may take weeks to update.
- **Fewer dependencies**: Only `requests` + `python-dotenv` — nothing else.

### Why Stop-Limit (`STOP`) over OCO / TWAP / Grid?
| Type | Reason not chosen |
|---|---|
| **OCO** | Not supported on USDT-M Futures — OCO is a Spot-only feature |
| **TWAP** | Requires time-sliced execution loops; out of scope for a simplified bot |
| **Grid** | Requires multiple concurrent orders + state management; out of scope |

`STOP` maps directly to Binance's native `type=STOP` on `/fapi/v1/order` — a single API call
with `stopPrice` (trigger) and `price` (limit execution price). It is the cleanest, most
practical third order type for a futures bot.

### Why `https://demo-fapi.binance.com` and not `https://testnet.binancefuture.com`?

This is a critical distinction that caused real errors during development. Here is the full history:

#### The original URL — `https://testnet.binancefuture.com`
The task brief originally specified `https://testnet.binancefuture.com` as the testnet base URL.
This URL was Binance's **old Futures Testnet** — a standalone environment (similar to
`testnet.binance.vision` for Spot) where you could register a separate account and generate
isolated testnet API keys. It was primarily scoped to **COIN-M (delivery) futures**, not
USDT-M perpetuals.

**This environment has since been retired by Binance.** The login/registration page is defunct,
key generation is no longer available, and the API endpoint itself is unreliable. Attempting
to use it results in connection failures or empty responses.

#### The first wrong turn — `testnet.binance.vision` keys
Because `testnet.binancefuture.com` was defunct, the natural fallback was
`https://testnet.binance.vision` — Binance's **Spot Testnet**. However, Spot Testnet keys
are scoped exclusively to Spot endpoints (`api.binance.com`). Using them against any Futures
endpoint — old or new — returns:
```
{"code": -2015, "msg": "Invalid API-key, IP, or permissions for action"}
```
This is a hard environment mismatch, not a permissions issue.

#### The second wrong turn — live account API keys with `enableFutures: true`
The next attempt was generating a real Binance account API key from
`binance.com/en/my/settings/api-management` and enabling the **"Enable Futures"** permission.
All permission flags showed correctly:
```
enableFutures: True
enableSpotAndMarginTrading: True
enablePortfolioMarginTrading: False
ipRestrict: False
```
Yet the same `-2015` error persisted against `demo-fapi.binance.com`. This is because
`demo-fapi.binance.com` is a **completely isolated demo environment** — it does not share
its authentication layer with the live Binance account system. Live account API keys are
rejected at the network layer before any permission check even runs.

#### The correct solution — Demo Trading API keys
Binance's Demo Trading environment (`demo-fapi.binance.com`) has its **own separate API key
system**, accessible only from inside the Demo Trading interface itself:

1. Navigate to the Futures Demo Trading dashboard on Binance
2. Open **API Management from within the Demo Trading interface**
3. Generate a key there specifically

These demo-scoped keys are the only ones accepted by `demo-fapi.binance.com`. They cannot
be used on live endpoints, and live keys cannot be used on the demo endpoint — the two
systems are fully isolated by design.

#### Summary of URL/Key compatibility
| Environment | Base URL | Key Source | Works? |
|---|---|---|---|
| Old Futures Testnet | `testnet.binancefuture.com` | Defunct — no longer available | ❌ |
| Spot Testnet | `testnet.binance.vision` | `testnet.binance.vision` account | ❌ Spot only |
| Live Futures | `fapi.binance.com` | `binance.com` API Management | ✅ Real money |
| **Futures Demo** | **`demo-fapi.binance.com`** | **Demo Trading API Management** | ✅ This project |

---

## Project Structure
```
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # HTTP client: signing, requests, error handling
│   ├── orders.py            # Order placement functions (Market, Limit, Stop)
│   ├── validators.py        # Input validation and precision enforcement
│   └── logging_config.py   # Rotating file logger setup
├── logs/                    # Auto-created; contains trading_bot.log
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt
├── .env.example             # Template for credentials
├── .gitignore
└── README.md
```

---

## Setup Steps

### 1. Get Binance Futures Demo Trading API Keys

> ⚠️ You must use **Demo Trading API keys** — not your regular Binance account API keys.
> These are two separate key systems. Regular account keys will be rejected by `demo-fapi.binance.com`
> even if "Enable Futures" is ticked.

1. Log in to [https://www.binance.com](https://www.binance.com)
2. Navigate to **Futures** in the top menu
3. On the Futures page, find and click **"Demo Trading"** (top-right toggle)
4. Once inside the Demo Trading dashboard, click your **profile/account icon**
5. Select **API Management** — this is the Demo Trading API Management, not the regular one
6. Click **"Create API"** → give it a name (e.g. `demo-bot`) → complete verification
7. Copy and save both your **API Key** and **Secret Key** immediately
   - The Secret Key is shown **only once** — if you lose it, delete and regenerate

### 2. Clone / Download the project
```bash
git clone <your-repo-url>
cd trading_bot
```

### 3. Create and activate a virtual environment
```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure credentials
```bash
cp .env.example .env
```
Open `.env` and fill in your **Demo Trading** keys:
```
BINANCE_API_KEY=your_demo_trading_api_key
BINANCE_API_SECRET=your_demo_trading_api_secret
```

---

## How to Run

### Market Order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Market Order (SELL)
```bash
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.01
```

### Limit Order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 80000
```

### Limit Order (SELL)
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 99000
```

### Stop-Limit Order (SELL — e.g., stop loss)
```bash
# Triggered when price drops to 84000, executes limit sell at 83000
python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.01 --price 83000 --stop-price 84000
```

### Stop-Limit Order (BUY — e.g., breakout entry)
```bash
# Triggered when price rises to 86000, executes limit buy at 87000
python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.01 --price 87000 --stop-price 86000
```

### Help
```bash
python cli.py --help
```

---

## Expected Terminal Output

```
========== ORDER REQUEST ==========
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.01
====================================

========== ORDER RESPONSE ==========
  Order ID     : 12555979831
  Client ID    : Jef57gDGyEodO20nPvNavZ
  Status       : NEW
  Executed Qty : 0.000
  Avg Price    : 0.00
  Time in Force: GTC
  Created At   : 1772213313726
====================================

✅ Order placed successfully!
```

> **Note on `Status: NEW`:** On the demo exchange, MARKET orders are accepted immediately
> but the matching engine fills them asynchronously — so the status at response time shows
> `NEW` rather than `FILLED`. The order transitions to `FILLED` shortly after. You can
> verify the fill on the Binance Futures Demo Trading dashboard.

---

## How to Generate Log Files

The log file is created automatically at `logs/trading_bot.log` the first time you run any command.

### Clear existing logs before a fresh run
```bash
# macOS / Linux
> logs/trading_bot.log

# Windows PowerShell
Clear-Content logs\trading_bot.log
```

### Run all three order types to populate the log
```bash
# Step 1 — Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Step 2 — Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 99000

# Step 3 — Stop-Limit order
python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.01 --price 83000 --stop-price 84000
```

### View the log
```bash
# macOS / Linux
cat logs/trading_bot.log

# Windows PowerShell
Get-Content logs\trading_bot.log
```

### Sample log output
```
2026-02-27 23:00:01 | DEBUG    | trading_bot.client | BinanceClient initialized. Base URL: https://demo-fapi.binance.com
2026-02-27 23:00:01 | INFO     | trading_bot.orders | Placing MARKET order | symbol=BTCUSDT side=BUY qty=0.01
2026-02-27 23:00:01 | DEBUG    | trading_bot.client | POST /fapi/v1/order | params: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.01}
2026-02-27 23:00:02 | DEBUG    | trading_bot.client | Response  from https://demo-fapi.binance.com/fapi/v1/order → {"orderId":12555979831,...}
2026-02-27 23:00:02 | INFO     | trading_bot.orders | MARKET order response | orderId=12555979831 status=NEW
2026-02-27 23:00:02 | INFO     | trading_bot.cli    | Order placed successfully | orderId=12555979831
```

> **Note:** `signature` and `timestamp` fields are intentionally excluded from all log entries
> to protect credentials.

---

## Troubleshooting

| Error | Likely Cause | Fix |
|---|---|---|
| `❌ API credentials not found` | `.env` file missing or empty | Run `cp .env.example .env` and fill in keys |
| `Binance API error -2015` (after correct URL) | Using a live account key instead of Demo Trading key | Generate key from inside the Demo Trading interface — see Setup Step 1 |
| `Binance API error -2015` (live account key, enableFutures: true) | `demo-fapi.binance.com` rejects all live keys regardless of permissions | Same as above — must use Demo Trading key |
| `Binance API error -1121` | Invalid symbol | Check symbol spelling (e.g., `BTCUSDT` not `BTC-USDT`) |
| `Binance API error -1111` | Precision issue | Adjust quantity/price to match symbol precision rules |
| `Status: NEW` on MARKET orders | Demo exchange matching engine is async | Normal behaviour — order fills shortly after; check dashboard |
| `Network connection error` | No internet / demo endpoint down | Check connectivity; demo endpoint has occasional downtime |

---

## Assumptions

1. **Python 3.10+** is required.
2. API keys must be generated from the **Binance Futures Demo Trading interface** — not from regular Binance API Management. The two systems are fully isolated.
3. `demo-fapi.binance.com` is the correct and current base URL for USDT-M Futures demo trading. `testnet.binancefuture.com` is defunct and no longer operational.
4. Symbol precision values in `validators.py` are hardcoded for five common pairs. Add more to the `SYMBOL_PRECISION` dict as needed.
5. `timeInForce` defaults to `GTC` (Good Till Cancelled) for LIMIT and STOP orders.
6. The bot places orders only — it does not manage positions, fetch balances, or cancel orders.
7. Network timeout is set to **10 seconds** per request.
