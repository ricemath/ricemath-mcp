# Run ricemath-mcp on Apify Standby

The hosted server exposes the same functions as the free local package. The local package runs on your machine; Standby sends requests to a server. Your numbers go to that server. The server does not store them, and it does not write request bodies or arguments to a log.

## First deployment

1. Install the Apify command line tool: `npm install -g apify-cli`.
2. Sign in: `apify login`.
3. From the repository root, run `apify push`.
4. In the Apify Console, test the probe at `/` and call `tools/list` at `/mcp` with an Apify token. The server checks the token before the request reaches it.
5. Keep the first deployment private and leave charging off.

The page of the Actor is `.actor/README.md`. For a Console field that takes 2000 characters, paste `docs/apify-readme-short.md`.

## Optional event prices

In the Console under **Publishing, Monetization**, add these events:

- `math-search`: 0 USD, or leave it out.
- `math-call`: 0.001 USD.
- `math-heavy`: 0.005 USD.

Event prices live in the Console and in no file of this repository. Apify keeps 20 percent of the price. After setting the events, enable charging by setting `RICEMATH_CHARGE=on`. The server also requires Apify's `APIFY_IS_AT_HOME=1`; charging stays off by default. `ACTOR_WEB_SERVER_PORT` selects the hosted HTTP port. `RICEMATH_CALL_SECONDS` sets the time limit for a calculation, and `RICEMATH_CALL_MEMORY_MB` sets its memory room (default 150 MB). The local package does not charge and has the same functions.
