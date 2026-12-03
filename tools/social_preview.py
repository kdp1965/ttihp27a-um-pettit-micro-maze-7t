#!/usr/bin/env python3
"""social_preview.py - docs/social-preview.svg (1280 x 640) with a frame of maze.py's model.
   rsvg-convert -w 1280 docs/social-preview.svg -o docs/social-preview.png"""
import os
import maze


def runs(rows):
    """the picture as one path: a rectangle per run of 1s in a row"""
    d = []
    for y, r in enumerate(rows):
        x = 0
        while x < len(r):
            if r[x]:
                e = x
                while e < len(r) and r[e]:
                    e += 1
                d.append("M%d %dh%dv1h-%dz" % (x, y, e - x, e - x))
                x = e
            else:
                x += 1
    return "".join(d)


# the squares of 2 x 2 pixels of a frame, and the two cells
SCREEN = [r[::2] for r in maze.frame(0)[::2]]
CELL = [[[1 if ((7 - u if s else u) - v) & 7 < 2 else 0 for u in range(8)] for v in range(8)] for s in (0, 1)]

S = 460 / 640.0                       # the screen in the panel
SX, SY = 80, 78
pins = "".join('<rect x="%d" y="30" width="14" height="16" rx="2"/><rect x="%d" y="594" width="14" height="16" rx="2"/>' % (x, x)
               for x in range(120, 520, 62))
svg = """<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" viewBox="0 0 1280 640">
<defs>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#12203a" stroke-width="1"/></pattern>
  <radialGradient id="glowL" cx="24%%" cy="52%%" r="60%%"><stop offset="0" stop-color="#0b2a55" stop-opacity=".9"/><stop offset=".55" stop-color="#070d22" stop-opacity=".5"/><stop offset="1" stop-color="#04060f" stop-opacity="0"/></radialGradient>
  <radialGradient id="glowR" cx="88%%" cy="8%%" r="55%%"><stop offset="0" stop-color="#4a1050" stop-opacity=".55"/><stop offset="1" stop-color="#04060f" stop-opacity="0"/></radialGradient>
  <linearGradient id="title" x1="0" x2="1"><stop offset="0" stop-color="#22e6ff"/><stop offset="1" stop-color="#ff4fd8"/></linearGradient>
  <linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1226"/><stop offset="1" stop-color="#060a17"/></linearGradient>
  <filter id="tglow" x="-10%%" y="-30%%" width="120%%" height="160%%"><feGaussianBlur stdDeviation="14"/></filter>
  <filter id="sglow" x="-5%%" y="-5%%" width="110%%" height="110%%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="screen"><rect x="0" y="0" width="640" height="480"/></clipPath>
  <style>.t{font-family:Menlo,'SF Mono',Monaco,monospace} .b{font-weight:bold}</style>
</defs>
<rect width="1280" height="640" fill="#04060f"/>
<rect width="1280" height="640" fill="url(#grid)" opacity=".55"/>
<rect width="1280" height="640" fill="url(#glowL)"/>
<rect width="1280" height="640" fill="url(#glowR)"/>

<g fill="#1b3358">%(pins)s</g>
<rect x="56" y="44" width="508" height="552" rx="22" fill="url(#panel)" stroke="#1f3a66" stroke-width="2"/>
<rect x="68" y="56" width="484" height="528" rx="14" fill="none" stroke="#12233f"/>

<rect x="%(sx)d" y="%(sy)d" width="460" height="345" fill="#0000aa" stroke="#2b5490" stroke-width="2"/>
<g transform="translate(%(sx)d %(sy)d) scale(%(s).5f)" clip-path="url(#screen)"><path transform="scale(2)" d="%(maze)s" fill="#5f5fff"/></g>
<text x="80" y="446" class="t b" font-size="12" fill="#22e6ff" letter-spacing="3">VGA 640 x 480 · 60 Hz</text><text x="540" y="446" class="t" font-size="11" fill="#5b6b8c" letter-spacing="2" text-anchor="end">25.175 MHz</text>
<line x1="80" y1="458" x2="540" y2="458" stroke="#1f3a66"/>

<g transform="translate(92 482) scale(10)"><rect width="8" height="8" fill="#0000aa"/><path d="%(back)s" fill="#5f5fff"/><rect width="8" height="8" fill="none" stroke="#2b5490" stroke-width=".2"/></g>
<g transform="translate(182 482) scale(10)"><rect width="8" height="8" fill="#0000aa"/><path d="%(fwd)s" fill="#5f5fff"/><rect width="8" height="8" fill="none" stroke="#2b5490" stroke-width=".2"/></g>
<text class="t b" font-size="13" letter-spacing="2"><tspan x="284" y="498" fill="#ffe1f8">NOTHING IS STORED</tspan></text>
<text class="t" font-size="12" letter-spacing="1.5" fill="#7c88a3"><tspan x="284" y="522">which diagonal a cell has</tspan><tspan x="284" y="542">is a hash of its column</tspan><tspan x="284" y="562">and its row</tspan></text>

<text x="624" y="138" class="t b" font-size="17" fill="#22e6ff" letter-spacing="5.5">TINY TAPEOUT · ttgf26e · MICRO TILE</text>
<path d="M564 196 H600 L624 172 H1232" fill="none" stroke="#1f3a66" stroke-width="2"/><circle cx="1238" cy="172" r="5" fill="none" stroke="#2b5490" stroke-width="2"/>
<text x="618" y="282" class="t b" font-size="92" fill="url(#title)" filter="url(#tglow)" opacity=".55"><tspan>Micro</tspan><tspan>Maze</tspan></text>
<text x="618" y="282" class="t b" font-size="92"><tspan fill="#f4f8ff">Micro</tspan><tspan fill="url(#title)">Maze</tspan></text>
<rect x="624" y="312" width="72" height="5" rx="2.5" fill="#22e6ff"/><rect x="704" y="312" width="24" height="5" rx="2.5" fill="#ff4fd8"/>
<text class="t" font-size="24" fill="#c3cde0"><tspan x="624" y="366">An endless maze scrolling across a VGA</tspan><tspan x="624" y="400">display, from a quarter of a tile.</tspan></text>
<text class="t b" font-size="15" letter-spacing="2"><tspan x="624" y="448" fill="#5b6b8c">MAZE</tspan><tspan x="680" y="448" fill="#22e6ff">50 x 30 CELLS</tspan><tspan x="848" y="448" fill="#5b6b8c">HASH</tspan><tspan x="904" y="448" fill="#ff4fd8">11 BITS IN, 1 OUT</tspan></text>
<text class="t b" font-size="15" letter-spacing="2"><tspan x="624" y="480" fill="#5b6b8c">COLOURS</tspan><tspan x="714" y="480" fill="#22e6ff">4 x 4</tspan><tspan x="792" y="480" fill="#5b6b8c">SCROLLS</tspan><tspan x="882" y="480" fill="#22e6ff">60 PIXELS A SECOND</tspan></text>
<text class="t" font-size="10.5" letter-spacing="1.5" fill="#5b6b8c"><tspan x="624" y="502">10 PRINT CHR$(205.5+RND(1)); : GOTO 10 · NO MEMORY · NO RANDOM NUMBERS</tspan></text>

<path d="M564 560 H636 L660 538 H1232" fill="none" stroke="#1f3a66" stroke-width="2"/><circle cx="1238" cy="538" r="5" fill="none" stroke="#2b5490" stroke-width="2"/>
<g class="t b" font-size="15" letter-spacing="1.5" text-anchor="middle">
  <rect x="624" y="562" width="176" height="36" rx="18" fill="#081a2c" stroke="#22e6ff" stroke-opacity=".6"/><text x="712" y="585" fill="#d9fbff">38 FLIP-FLOPS</text>
  <rect x="814" y="562" width="156" height="36" rx="18" fill="#081a2c" stroke="#22e6ff" stroke-opacity=".6"/><text x="892" y="585" fill="#d9fbff">~180 GATES</text>
  <rect x="984" y="562" width="100" height="36" rx="18" fill="#1c0a22" stroke="#ff4fd8" stroke-opacity=".6"/><text x="1034" y="585" fill="#ffe1f8">GF180</text>
</g>
<text x="1238" y="622" class="t" font-size="15" fill="#7c88a3" text-anchor="end" letter-spacing="2">Ken Pettit</text>
</svg>
""" % dict(maze=runs(SCREEN), back=runs(CELL[0]), fwd=runs(CELL[1]), pins=pins, sx=SX, sy=SY, s=S)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "social-preview.svg")
open(out, "w").write(svg)
