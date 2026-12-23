# Pixel board

A shared 64x64 board. Pick a color, click a pixel, wait a few seconds, paint another.

    python3 server.py        # then open http://localhost:8000
    python3 server.py 8002   # on another port
    python3 live.py          # the live board, on http://localhost:8001: runs the newest release, and restarts when there is a new one
    ./check                  # check the style and types, and run the tests
    ./lint                   # only the style and types

It needs Python 3.9 or newer, and nothing else. (`./lint` also needs Ruff and mypy. Your factory has both, and `./lint` finds them if the two folders are next to each other.) To have others on the same board, open it in more browser windows.

- `game.py`: the rules. `server.py`: the web server. `web/`: the page. `test_game.py`, `test_live.py`: the tests.
- `live.py`: follows the releases on GitHub. Until the first release, it waits. After an update, reload the page.
- `paint.log`: who painted what. The server adds to it.
- `DESIGN.md`: what this product is, and the rules we decided. Read it before you change anything.
