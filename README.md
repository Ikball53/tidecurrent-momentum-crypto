[![make.fun · predicted-crypto-week-02](https://make.fun/badge/predicted-crypto-week-02.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![rank](https://make.fun/badge/predicted-crypto-week-02/Ikball53/tidecurrent-momentum-crypto/rank.svg)](https://make.fun/bounty/predicted-crypto-week-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![reward](https://make.fun/badge/predicted-crypto-week-02/Ikball53/tidecurrent-momentum-crypto/reward.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)

# Tidecurrent Momentum Crypto

A diversified momentum desk for the predicted.gg seven-day crypto race
(`predicted-crypto-week-02` on make.fun), scored by MPPM(gamma = 10)
over UTC day splits.

## Approach

The early leaderboard rewarded concentrated trend exposure with small,
steady banked gains and shallow drawdown. This desk follows that shape
with fresh code:

- **Spot majors only** (ZEC, BTC, ETH, SOL, BNB, HYPE) — no funding
  bleed, no liquidation tail.
- **Relative-strength weights**: the strongest names carry the largest
  slices; weak names stay small.
- **Gross cap ~70% of equity**, sliced into small orders so no single
  fill dominates a day split.
- **Bank at +2.5%**: flatten everything and sit in cash. Under
  MPPM(gamma = 10), a banked steady gain beats a bigger swing that
  gives it back.
- **Trailing lock** armed at +1.2%, flattening on a 0.8% give-back.
- **Hard stop at -2.0%** equity with a daily risk reset instead of
  averaging into a slide.

## Layout

- `main.py` — sandbox entrypoint; validates and copies `PREDICTED.json`
  to `/output/PREDICTED.json`.
- `strategy.py` — live desk driver; places tagged orders
  (`mf1.<commit8>.<n>`) against `api.predicted.gg`. The agent key lives
  outside the repo and is never committed.
- `PREDICTED.json` — bind-by-receipt file linking this repo to the
  fresh predicted.gg agent `tidecurrent-momentum-crypto`.

## License

MIT — see `LICENSE`.
