# FLAME-Tool
`F`u`L`ly `A`utomate `M`f4 logs analyz`E`r tool : A tool to automate log analysis

- A service that accepts MF4 measurement files, parses them into per-channel summaries, runs configurable failure rules (threshold, stuck value, dropout, rate of change), stores everything in PostgreSQL, and serves results through a versioned FastAPI API.
- Processing happens in a background worker that pulls jobs from a PostgreSQL queue.
