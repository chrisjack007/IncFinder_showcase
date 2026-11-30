"""Serve only the launchers, their checksums and the public two-record example on localhost."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import shutil

ROOT = Path(__file__).resolve().parent
NAMES = ("incfinder-start.sh", "incfinder-start.zh-CN.sh", "IncFinder-Start.cmd",
         "IncFinder-Start.zh-CN.cmd", "SHA256SUMS")
FILES = {"/launchers/" + name: ROOT / "launchers" / name for name in NAMES}
FILES["/examples/reads.fasta"] = ROOT / "examples" / "reads.fasta"


class Download(BaseHTTPRequestHandler):
    def send_file(self, include_body):
        file = FILES.get(urlsplit(self.path).path)
        if file is None or not file.is_file():
            self.send_error(404)
            return
        with file.open("rb") as source:
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{file.name}"')
            self.send_header("Content-Length", str(file.stat().st_size))
            self.end_headers()
            if include_body:
                shutil.copyfileobj(source, self.wfile)

    def do_GET(self):
        self.send_file(True)

    def do_HEAD(self):
        self.send_file(False)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 18632), Download) as server:
        print("http://127.0.0.1:18632", flush=True)
        server.serve_forever()
