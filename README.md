# Sleepy Owl Barista

[![make.fun · u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/agitdut/sleepy-owl-barista/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/agitdut/sleepy-owl-barista/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

An entry for the make.fun bounty "Brewed to Perfection: A Sleepy Owl
Barista's First Latte Art": one cozy storybook picture of a tiny owl
barista, one eye half-shut and feathers ruffled, pouring steamed milk
into an oversized ceramic mug — where the foam heart comes out
hilariously crooked, one lobe fat, the other stunted, with a smear
tail and an escaped droplet.

## Run

```sh
python3 main.py
```

That writes the picture to `/output/entry.png` (1024x1024 PNG, well
under 1 MiB). The program uses only the Python standard library — its
own raster shapes and PNG writer, rendered at 2x and downsampled for
soft edges — and is fully deterministic: every run writes exactly the
same bytes.
