# SOL HUNTER v1.0

A local web dashboard for Solana token discovery, basic risk screening, and simulated paper trading.

## Safety boundaries
- No wallet connection, private keys, seed phrases, exchange API keys, or transaction signing.
- No real orders and no automatic trading.
- The $15 portfolio is simulated and stored locally in `sol_hunter.db`.
- A BUY label is only a research candidate, not a recommendation or guarantee.
- RugCheck unavailable = fail closed (NO TRADE).
- Public API availability, limits, and response schemas can change.

## Requirements
- Python 3.10+
- Internet connection
- Windows, macOS, or Linux

## Windows setup
1. Install Python 3.10+ from https://www.python.org/downloads/
2. Extract the ZIP.
3. Open Command Prompt in the `sol_hunter_v1` folder.
4. Run:

```bat
py -m venv .venv
.venv\\Scripts\\activate
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

5. Open the local URL Streamlit prints (usually http://localhost:8501).

## How to use
1. Click **Scan latest tokens**.
2. Review token address, liquidity, volume, pair age, score, and risk notes.
3. Only candidates marked BUY can be opened as paper positions.
4. To close a paper position, enter the current USD token price and click Close.
5. The portfolio starts with $15 simulated cash. Deleting `sol_hunter.db` resets it.

## Data sources
- DexScreener latest token profiles and token-pairs endpoints.
- RugCheck public token report endpoint.
- No API keys are required by this starter project.

## Important limitations
- The scanner checks a limited batch of latest token profiles, not every new Solana token.
- The app scans only when you click the button. It does NOT run hourly in the background.
- Pair age is used as a proxy for token age.
- RugCheck's response format and availability may change. Unknown/unavailable security data blocks BUY.
- A clean report does not prove a token is safe. Liquidity can disappear, holders can be linked, and prices can be manipulated.
- Manual paper-trade closing uses a price you enter; it is not a verified executable fill.
- This is an experimental learning tool, not financial advice.

## Next development steps
1. Add a scheduler (e.g. Windows Task Scheduler) for hourly scans.
2. Persist scan snapshots and signal history in SQLite.
3. Add more robust holder concentration and liquidity-lock checks.
4. Add slippage and fee assumptions to paper fills.
5. Backtest against historical snapshots before considering any real-money use.
