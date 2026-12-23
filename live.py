"""The live board: python3 live.py [port]

Runs the newest release, and watches GitHub for the next one. When there is one, it switches to it and
restarts the server. It keeps its own copy in .live/, so your working folder is not touched.
"""

from __future__ import annotations

import re
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = 8001  # server.py has 8000, so both can run
EVERY = 15  # seconds between two looks at GitHub


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr.strip()[-300:]}")
    return done.stdout.strip()


def newest(tags: list[str]) -> str | None:
    """The newest release: v0.10 comes after v0.9, and v0.3-rc1 is only a candidate."""
    found = [(int(m[1]), int(m[2]), m[0]) for m in (re.fullmatch(r"v(\d+)\.(\d+)", t) for t in tags) if m]
    return max(found)[2] if found else None


class Live:
    def __init__(self, source: str, folder: Path, port: int) -> None:
        self.folder, self.port = folder, port
        self.version = ""  # the one that runs now
        self.good = ""  # the last one that started
        self.failed = ""  # the newest one, if it doesn't start
        self.said = ""
        self.server: subprocess.Popen[bytes] | None = None
        if not folder.exists():
            git(folder.parent, "clone", "-q", source, str(folder))

    def start(self, version: str) -> bool:
        """Get a version and start it. False if its server doesn't answer."""
        git(self.folder, "checkout", "-q", "-f", version)  # files that git ignores stay, like a saved board
        self.server = subprocess.Popen([sys.executable, "server.py", str(self.port)], cwd=self.folder)
        if self.answers(self.server):
            self.version = version
        return self.version == version

    def answers(self, server: subprocess.Popen[bytes]) -> bool:
        """Wait until the server answers. False if it ended, or took more than 10 seconds."""
        for _ in range(100):
            time.sleep(0.1)
            if server.poll() is not None:
                return False
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                return True
            except OSError:
                pass
        return False

    def stop(self) -> None:
        if self.server and self.server.poll() is None:
            self.server.terminate()
            self.server.wait(10)
        self.version = ""

    def taken(self) -> bool:
        """Does another program use the port? Ask only when our own server is stopped."""
        try:
            socket.create_connection(("127.0.0.1", self.port), 1).close()
            return True
        except OSError:
            return False

    def port_message(self) -> str:
        return (
            f"Port {self.port} is taken. Perhaps the board already runs in another terminal. "
            f"To use another port: python3 live.py {self.port + 2}"
        )

    def say(self, message: str) -> None:
        """Print a message, but not the same one again at every look."""
        if message != self.said:
            print(f"--- {message}", flush=True)
        self.said = message

    def look(self) -> None:
        """Is there a newer release? If it doesn't start, go back to the one before."""
        git(self.folder, "fetch", "-q", "--tags", "origin")
        version = newest(git(self.folder, "tag").splitlines())
        if not version:
            return self.say(
                self.port_message() if self.taken() else "No release yet. Waiting for the first one."
            )
        if version == self.failed:
            version = self.good
        if version and version != self.version:
            self.switch(version)

    def switch(self, version: str) -> None:
        """Run this version. When the port is taken, the version is not to blame: the next look tries it again."""
        self.stop()
        if not self.taken():
            self.say(f"Starting {version}.")
            if self.start(version):
                self.good = version
                return
            self.stop()
        if self.taken():
            return self.say(self.port_message())
        self.say(f"{version} doesn't start.")
        if version != self.good:
            self.failed = version
            if self.good:
                self.say(f"Going back to {self.good}.")
                self.switch(self.good)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    live = Live(git(HERE, "remote", "get-url", "origin"), HERE / ".live", port)
    try:
        while True:
            try:
                live.look()
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                print(f"Can't look for a new release, trying again soon: {e}", flush=True)
            time.sleep(EVERY)
    except KeyboardInterrupt:
        pass
    finally:
        live.stop()


if __name__ == "__main__":
    main()
