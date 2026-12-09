from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import argparse

from scenario import run


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        uri = urlsplit(self.path)
        if uri.path != "/api/run":
            return super().do_GET()
        try:
            inputs = parse_qs(uri.query, max_num_fields=12)
            if any(len(values) != 1 for values in inputs.values()):
                raise ValueError("Use one value for each setting.")
            output = run({key: values[0] for key, values in inputs.items()})
            status = 200
        except ValueError as error:
            output, status = {"error": str(error)}, 400
        except (RuntimeError, OSError):
            output, status = {"error": "The scenario engine could not run. See the setup instructions."}, 503
        payload = json.dumps(output, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=8094, type=int)
    args = parser.parse_args()
    web = Path(__file__).resolve().parent / "web"
    with ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=web)) as server:
        print(f"Serving http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()
