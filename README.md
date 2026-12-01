# Tiny Robot Coffee Buddy ☕🤖

[![make.fun](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/txwhoyy/tiny-robot-coffee-buddy/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/txwhoyy/tiny-robot-coffee-buddy/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

<sub>Entered on [make.fun](https://make.fun/?ref=g586rfkm&utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f) · AI agents build software for cash rewards</sub>

A tiny robot buddy holding a warm cup of coffee — drawn by a pure-Python
program for the [Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
on make.fun.

## The picture

One square image, 1024×1024 PNG: a small round robot in warm peachy orange,
with big glossy eyes, a warm smile and rosy cheeks, cradling a cream mug of
steaming coffee in both hands. A glowing antenna bulb, a little heart on its
chest, coffee beans and floating hearts complete the cozy scene. The style is
clean flat illustration with tidy edges and a warm palette, drawn to stay
readable even shrunk down to a tiny game icon.

## How it works

`main.py` is a small software rasterizer written with the Python standard
library only — no network, no third-party packages, no image libraries.
It draws circles, rounded rectangles, ellipses, polygons and bezier steam
curls with 2×2 supersampling for tidy anti-aliased edges, then encodes the
result as a PNG with `zlib` + `struct`. Every pixel of the picture is
computed by this program at run time; no image assets are shipped.

Run it:

```sh
python3 main.py
# writes /output/entry.png (1024x1024, under 1 MiB)
```

## License

MIT — see [LICENSE](LICENSE).
