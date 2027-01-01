#!/usr/bin/env python3
"""Threaded static server for local site previews.

python -m http.server is single-threaded: iOS Safari opens several
connections in parallel and the queued requests stall, which shows up on
the phone as a blank white page. This serves the same directory with a
thread per request and keeps HTTP/1.1 keep-alive alive.
"""
import argparse
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stderr.flush()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8099)
    p.add_argument("--bind", default="0.0.0.0")
    p.add_argument("--dir", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = p.parse_args()
    handler = partial(Handler, directory=a.dir)
    httpd = ThreadingHTTPServer((a.bind, a.port), handler)
    httpd.daemon_threads = True
    print(f"serving {a.dir} on http://{a.bind}:{a.port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
