# The pixel board: design

**What it is.** A shared 64x64 board in the browser. Each player paints one pixel at a time, then waits a few seconds.
**Who uses it.** Players, many at once.

## What matters most
1. Nobody's drawing is lost.
2. Everyone plays by the same rules. Nobody can paint faster than the others.
3. Everyone sees the same board.

## How it is built
- Small on purpose: Python's standard library, one web page, no build step, nothing to install.
- Rules go in `game.py` and get a test. `server.py` and `web/` stay thin.
- `paint.log` has one line for each pixel painted, written to the disk before the pixel shows on the board.
  Writing it must not hold up players who paint other pixels.
- The README always says how to run it, and it always works.

## Rules we decided
(Add one line each time two features disagree and you choose.)
- A new pixel is safe for a second. If two players click the same pixel together, the first one gets it: their color and
  their name. The other is told who was first, keeps their turn, and can paint somewhere else at once.
