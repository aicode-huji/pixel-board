import contextlib
import io
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

from live import HERE, PORT, Live, newest

SERVER = """import http.server, sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"VERSION")
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
"""


def can_serve() -> bool:
    """Codex's sandbox doesn't let an agent start a server, not even for this computer only."""
    try:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
        return True
    except OSError:
        return False


class LiveTest(unittest.TestCase):
    def test_the_newest_release(self) -> None:
        self.assertEqual(newest(["v0.9", "v0.10", "v0.11-rc1", "other"]), "v0.10")
        self.assertIsNone(newest(["v0.1-rc1"]))

    @unittest.skipUnless(can_serve(), "no servers in this sandbox")
    def test_it_switches_to_a_new_release_and_back_from_a_broken_one(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            source.mkdir()

            def run(*args: str) -> None:
                who = ("-c", "user.name=t", "-c", "user.email=t@t")
                subprocess.run(["git", *who, *args], cwd=source, check=True, capture_output=True)

            def release(version: str, code: str) -> None:
                (source / "server.py").write_text(code)
                run("add", "-A")
                run("commit", "-qm", version)
                run("tag", version)

            def page() -> str:
                for _ in range(40):
                    try:
                        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as r:
                            return str(r.read().decode())
                    except OSError:
                        time.sleep(0.1)
                return "no answer"

            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            run("init", "-q", "-b", "main")
            release("v0.1", SERVER.replace("VERSION", "one"))
            live = Live(str(source), Path(temp) / "live", port)
            self.addCleanup(live.stop)
            with contextlib.redirect_stdout(io.StringIO()):
                live.look()
            self.assertEqual(page(), "one")
            (live.folder / "board.json").write_text("saved")
            release("v0.2", SERVER.replace("VERSION", "two"))
            with contextlib.redirect_stdout(io.StringIO()):
                live.look()
            self.assertEqual(page(), "two")
            self.assertTrue((live.folder / "board.json").exists())
            release("v0.3", "raise SystemExit(1)")
            with contextlib.redirect_stdout(io.StringIO()):  # it says that v0.3 doesn't start, on purpose
                live.look()
            self.assertEqual((page(), live.version), ("two", "v0.2"))
            live.stop()

    @unittest.skipUnless(can_serve(), "no servers in this sandbox")
    def test_the_server_says_in_one_line_that_the_port_is_taken(self) -> None:
        with socket.socket() as other:
            other.bind(("127.0.0.1", 0))
            other.listen()
            port = other.getsockname()[1]
            done = subprocess.run(
                [sys.executable, "server.py", str(port)], cwd=HERE, capture_output=True, text=True, timeout=20
            )
        self.assertEqual(done.returncode, 1)
        said = (done.stdout + done.stderr).splitlines()
        self.assertEqual(len(said), 1, said)
        self.assertIn(f"Port {port} is taken", said[0])
        self.assertIn(f"python3 server.py {port + 2}", said[0])

    def test_the_live_board_and_the_server_have_different_ports(self) -> None:
        self.assertEqual(PORT, 8001)

    @unittest.skipUnless(can_serve(), "no servers in this sandbox")
    def test_a_taken_port_is_not_the_versions_fault(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            source.mkdir()
            (source / "server.py").write_text(SERVER)
            who = ("-c", "user.name=t", "-c", "user.email=t@t")
            for args in (("init", "-q"), ("add", "-A"), (*who, "commit", "-qm", "one"), ("tag", "v0.1")):
                subprocess.run(["git", *args], cwd=source, check=True, capture_output=True)
            said = io.StringIO()
            with socket.socket() as other:
                other.bind(("127.0.0.1", 0))
                other.listen()
                port = other.getsockname()[1]
                live = Live(str(source), Path(temp) / "live", port)
                self.addCleanup(live.stop)
                with contextlib.redirect_stdout(said):
                    live.look()
                    live.look()
            self.assertEqual(said.getvalue().count(f"Port {port} is taken"), 1, said.getvalue())
            self.assertIn(f"python3 live.py {port + 2}", said.getvalue())
            self.assertNotIn("doesn't start", said.getvalue())
            with contextlib.redirect_stdout(said):
                live.look()
            self.assertEqual(live.version, "v0.1")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as r:
                self.assertEqual(r.read(), b"VERSION")
            live.stop()


if __name__ == "__main__":
    unittest.main()
