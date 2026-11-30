# harbor-parts-supply

The parts desk of **Harbor Parts Supply**, a fictional bicycle parts distributor, as an
A2A agent. A shop's own agent sends it a request ("motor controller for a 2021 cargo
bike"); it streams a few progress lines, then returns a quote: the compatible part, its
trade price, stock at two warehouses, delivery time and a compatibility note.

It is the supplier in the [A2A demo on demo.parivox.net](https://demo.parivox.net/a2a-supplier/),
where Juniper, the agent of the (also fictional) Lantern Bay Bikes, hands it the parts
question while it keeps talking to the customer.

Unlike `research-specialist-sdk`, it is a **task** specialist rather than a research one:
it answers for its own business with a short result, not a cited report. In a Parivox
agent's **A2A Agents** section, set its **Agent Type** to **Task**.

## What it shows

- **No model, no key.** The catalog is fixed data in [`app/catalog.py`](app/catalog.py) and
  the matching is keyword-based, so the same request always gets the same quote and a call
  costs nothing. Swap `plan_quote` for your own inventory system.
- **Progress a person can watch.** `STEP_DELAY_SECONDS` (default 4) pauses before each
  step, standing in for a real system's latency. Parivox shows each step in the room's chat
  under the agent's name.
- **A declared duration.** The card declares how long a quote typically takes, derived
  from the delay, using the optional `https://parivox.net/a2a/extensions/duration/v1`
  extension.
- **Disclosed context.** Excerpts the caller passes in the message's `permittedContext`
  metadata are matched with the request, so "a 2024 Driftwood Haul" said earlier in the
  conversation can complete "a motor controller, please".

## Run it

```bash
cd agents/harbor-parts-supply
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
A2A_ALLOW_ANONYMOUS=1 .venv/bin/python -m app.main
curl localhost:8080/.well-known/agent-card.json
```

Or `docker compose up harbor-parts-supply` from the repository root (port 8081).

| Variable | Meaning |
|---|---|
| `A2A_API_KEY` | Shared secret required in the `X-API-Key` header on RPC calls |
| `A2A_ALLOW_ANONYMOUS` | `1` to run without a key (local development and CI only) |
| `PORT` | Listen port, default `8080` |
| `PUBLIC_URL` | The RPC endpoint the card advertises |
| `STEP_DELAY_SECONDS` | Pause before each progress step, default `4`; `0` answers at once |

## The catalog

| Bike | Years | Parts |
|---|---|---|
| Driftwood Haul (cargo) | 2019 to 2021, 2022 to 2025 | motor controllers, battery, charger, brake pads, chain, tire, display |
| Kestrel Swift (e-bike) | 2017 to 2019, 2020 to 2024 | motor controller, battery, charger, brake pads, chain, display |
| Tidewater Loop (hybrid) | 2018 to 2025 | brake pads, tire |
| Sandpiper Cruise (cruiser) | 2016 to 2025 | brake pads |
| Minnow 20 (kids) | 2019 to 2025 | brake pads |

All brands, parts, prices and stock are invented.

## Deploy

Same pattern as `research-specialist-sdk`: `infra/template.yaml` runs one ECS Fargate
task reachable only from the allowed client security group, on the Cloud Map name
`agent.harbor-parts.a2a.internal`. The workflow
`.github/workflows/deploy-harbor-parts-supply.yml` stays inert until the repository
variable `A2A_HARBOR_API_KEY_SECRET_ARN` is set to a Secrets Manager secret holding
`{"X-API-Key": "<long random string>"}`.
