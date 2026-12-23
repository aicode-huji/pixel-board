"""The rules of the board, with no web code in here."""

from __future__ import annotations

import time
from collections import Counter
from typing import Any, Callable

SIZE = 64
WAIT = 5  # seconds between two pixels of the same player
SAFE = 1  # seconds in which nobody can paint over a new pixel
BLANK = "#ffffff"
COLORS = [
    "#111111", "#666666", "#bbbbbb", "#ffffff", "#b91c1c", "#ef4444", "#f97316", "#facc15",
    "#166534", "#22c55e", "#0e7490", "#38bdf8", "#1d4ed8", "#7c3aed", "#ec4899", "#92400e",
]  # fmt: skip


class Game:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock = clock
        self.pixels = [BLANK] * (SIZE * SIZE)
        self.owners: dict[int, str] = {}  # place on the board -> the name of who painted it
        self.painted_at: dict[int, float] = {}  # place on the board -> when it was last painted
        self.last_try: dict[str, float] = {}  # player -> when they last painted
        self.history: list[dict[str, Any]] = []  # every pixel painted, in order

    def wait_left(self, player: str) -> float:
        """Seconds until this player may paint again."""
        return max(0, self.last_try.get(player, 0) + WAIT - self.clock())

    def too_late(self, x: int, y: int) -> str | None:
        """What to tell a player if someone else has just painted this pixel."""
        place = y * SIZE + x
        if self.clock() - self.painted_at.get(place, 0) >= SAFE:
            return None
        return f"{self.owners[place]} was first here. It's still your turn."

    def start(self, player: str, name: str, x: int, y: int) -> str | None:
        """Take the player's turn for this pixel. Returns None, or the reason it was refused."""
        refused = self.too_late(x, y)
        if refused:
            return refused
        waiting = self.wait_left(player) > 0
        self.last_try[player] = self.clock()
        if waiting:
            return "Wait before you paint again."
        self.owners[y * SIZE + x] = name
        return None

    def finish(self, name: str, x: int, y: int, color: str) -> str | None:
        """Put the color on the board. Returns None, or the reason it was refused."""
        refused = self.too_late(x, y)
        if refused:
            return refused
        self.pixels[y * SIZE + x] = color
        self.painted_at[y * SIZE + x] = self.clock()
        self.history.append({"name": name, "x": x, "y": y, "color": color, "at": self.clock()})
        return None

    def paint(self, player: str, name: str, x: int, y: int, color: str) -> str | None:
        """Paint one pixel. Returns None, or the reason it was refused."""
        return self.start(player, name, x, y) or self.finish(name, x, y, color)

    def top_painters(self) -> list[tuple[str, str]]:
        """The five players who painted the most."""
        counts = Counter(p["name"] for p in self.history)
        rows = [(name, str(count)) for name, count in counts.items()]
        return sorted(rows, key=lambda row: row[1], reverse=True)[:5]

    def view(self) -> dict[str, Any]:
        return {
            "size": SIZE,
            "colors": COLORS,
            "wait": WAIT,
            "pixels": self.pixels,
            "owners": self.owners,
            "painted": len(self.history),
            "top": self.top_painters(),
            "recent": self.history[:8],
        }
