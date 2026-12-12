"""Synthetic-only local static export / API proxy for deployment.js; not a production server."""
import argparse
import http.client
import http.server
import json
import re
from pathlib import Path
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=3023)
    parser.add_argument('--backend-port', type=int, default=8029)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    # Refuse a live History service before making this temporary test proxy reachable.
    connection = http.client.HTTPConnection('127.0.0.1', args.backend_port, timeout=10)
    connection.request('GET', '/api/history/session')
    response = connection.getresponse()
    disabled = response.status == 200 and json.loads(response.read()).get('status') == 'disabled'
    connection.close()
    if not disabled:
        raise SystemExit('This test requires a History-disabled backend.')

    class Proxy(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *positional, **kwargs):
            super().__init__(*positional, directory=str(args.site), **kwargs)

        def log_message(self, *unused):
            pass

        def do_GET(self):
            path = urlsplit(self.path).path
            if path.startswith('/api/'):
                return self.api()
            if path != '/' and not (args.site / path.lstrip('/')).is_file():
                if (args.site / (path.strip('/') + '.html')).is_file():
                    self.path = '/' + path.strip('/') + '.html'
            super().do_GET()

        def do_POST(self):
            self.api()

        def api(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            headers = {k: v for k, v in self.headers.items() if k.lower() not in ('host', 'connection', 'content-length')}
            upstream = http.client.HTTPConnection('127.0.0.1', args.backend_port, timeout=30)
            try:
                upstream.request(self.command, self.path, body=body, headers=headers)
                result = upstream.getresponse()
                data = result.read()
                self.send_response(result.status)
                for key, value in result.getheaders():
                    if key.lower() not in ('transfer-encoding', 'connection', 'server', 'date', 'content-length'):
                        self.send_header(key, value)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                record = {'path': urlsplit(self.path).path, 'status': result.status,
                          'request_id': self.headers.get('X-Request-ID'),
                          'request_id_valid': bool(re.fullmatch('[0-9a-f]{32}', self.headers.get('X-Request-ID', '')))}
                with args.evidence.open('a') as log:
                    log.write(json.dumps(record) + '\n')
            except OSError:
                self.send_error(502, 'Temporary test upstream unavailable')
            finally:
                upstream.close()

    http.server.ThreadingHTTPServer((args.host, args.port), Proxy).serve_forever()


if __name__ == '__main__':
    main()
