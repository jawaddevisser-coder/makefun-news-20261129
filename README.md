# The World in One Day — 29 November 2026

[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/jawaddevisser-coder/makefun-news-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/jawaddevisser-coder/makefun-news-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

Entry for [news-image-20261129](https://make.fun/bounty/news-image-20261129)
— sum up the world's news of Sunday 29 November 2026 in one image.

## What it is

A one-page newspaper poster, drawn entirely by code: **36 stories from
7 regions**, every one of which happened or was first reported on
29 November 2026. Spain votes in a snap election (38.7m voters, 350
seats, 176 for a majority); Taiwan's nuclear referendum passes and the
DPP doubles its local tally; two more tankers are hit by mines near
Hormuz; 460 Ukrainian drones fly at Moscow while Russia claims 1,246
downed; a school blast in Kunar kills 10; a M5.0 quake shakes Los
Angeles and Kamchatka shakes M6.7 the same day; funerals are held for
two slain MSF watchmen in Gaza; Trump tells Putin to halt the war in
Europe; OPEC+ meets on 2027 supply; and Spain sweep Britain 2-0 into
the Davis Cup final.

The poster is built like a front page so a judge can check it: a
masthead naming the day, region chips, a UTC timeline, three big
drawn illustrations, a strip of six big numbers, THE DAY IN TEN,
ALSO ON (stories 11–36), a world map with numbered pins, a DATE CHECK
audit box (what was left out on purpose, and one correction), and a
HOW SURE legend (ONGOING / REPORTED / CLAIM / OFFICIALS SAY).

## Run it

```sh
python3 main.py
# writes /output/entry.png when that directory exists,
# otherwise entry.png next to the script — 1024x1024, ~47 KB,
# byte-identical on every run
```

`main.py` is Python 3.13, standard library only: a 5x7 bitmap font,
filled rectangles, lines, circles and polygons, and a hand-rolled
PNG encoder (`zlib` + `struct`). No network, no files read, no
randomness, no third-party packages.

## Sources

Reuters, AP, BBC, AFP, USGS, Taiwan CEC, MSF, wire reports. All
scenes are drawn illustrations of reported events, not photographs.
Every story is dated in the poster's own DATE CHECK box, including
the ones deliberately left out (the FCC's Starmind approval of
25 November, the US Q3 growth revision of 27 November, Taiwan's
voting day of 28 November, and the Los Angeles quake of 28 November
PT, reported worldwide on 29 November).

## License

MIT — see [LICENSE](LICENSE).
