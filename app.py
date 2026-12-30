"""Private single-editor desk. Python 3.11+, no third-party runtime packages."""
from argparse import ArgumentParser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from urllib.parse import urlsplit
from desk import Desk,ROOT,public_studies
from engine import CASES

ASSETS={'/':('index.html','text/html'),'/desk.css':('desk.css','text/css'),
        '/draft_trial.js':('draft_trial.js','text/javascript'),'/draft_trial.css':('draft_trial.css','text/css'),
        '/depth.js':('depth.js','text/javascript'),'/depth.css':('depth.css','text/css'),
        '/busan.js':('busan.js','text/javascript'),'/busan.css':('busan.css','text/css'),
        '/shift.js':('shift.js','text/javascript'),'/shift.css':('shift.css','text/css'),
        '/impact.js':('impact.js','text/javascript'),'/impact.css':('impact.css','text/css'),
        '/inspect.js':('inspect.js','text/javascript'),'/lab.js':('lab.js','text/javascript'),
        '/desk.js':('desk.js','text/javascript'),'/mark.svg':('mark.svg','image/svg+xml')}

@lru_cache(maxsize=1)
def board_page():
    from tools.board_review import page
    return page()


@lru_cache(maxsize=1)
def evidence_page():
    # This cache contains only the supplied fictional practice cases.
    from tools.staged_review import build, page
    return page(build())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Don't put queries, user copy or headers into logs.

    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def send(self,body,mime='application/json',code=200):
        if not isinstance(body,bytes):
            body=json.dumps(body,ensure_ascii=True).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def local_editor(self):
        return (self.server.server_address[0] == '127.0.0.1' and
                self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                             f"localhost:{self.server.server_port}"))

    def do_GET(self):
        path=urlsplit(self.path).path
        if self.local_editor() and path in ('/board', '/board.css', '/board.js', '/board-match.js'):
            if path == '/board':
                return self.send(board_page(), 'text/html')
            return self.send((ROOT / 'web' / path[1:]).read_bytes(),
                             'text/css' if path.endswith('.css') else 'text/javascript')
        if self.local_editor() and path in ('/evidence', '/evidence.css', '/evidence.js'):
            if path == '/evidence':
                return self.send(evidence_page(), 'text/html')
            return self.send((ROOT / 'web' / path[1:]).read_bytes(),
                             'text/css' if path.endswith('.css') else 'text/javascript')
        if self.local_editor() and path in ('/changes', '/changes.css', '/changes.js'):
            if path == '/changes':
                page = (ROOT / 'web' / 'changes.html').read_bytes()
                sample = (ROOT / 'data' / 'relations' / 'change-examples.json').read_bytes()
                return self.send(page.replace(b'<!--recorded-->', sample.replace(b'<', b'\\u003c')), 'text/html')
            return self.send((ROOT / 'web' / path[1:]).read_bytes(),
                             'text/css' if path.endswith('.css') else 'text/javascript')
        if path in ASSETS:
            name,mime=ASSETS[path]
            body=(ROOT/'web'/name).read_bytes()
            if name == 'index.html' and self.local_editor():
                # The writable editor stays off the Sprite and offline replay.
                body = body.replace(b'<div id="drafts"></div>',
                                    b'<p><a href="/evidence" target="_blank" rel="noopener">'
                                    b'Check supporting lines in a draft (new tab)</a></p><div id="drafts"></div>')
                body = body.replace(b'<details class="iReader" id="noticeCheck">',
                                    b'<p><a href="/board">Check drafts against two lift reports</a></p>'
                                    b'<p><a href="/changes">Compare revisions of one notice</a></p>'
                                    b'<details class="iReader" id="noticeCheck">')
            if name=='inspect.js':
                body=b'globalThis.DetourRules='+(ROOT/'data/language.json').read_bytes()+b';\n'+body
            return self.send(body,mime)
        if path=='/api/cases': return self.send(CASES)
        if path=='/api/research':
            return self.send(public_studies())
        return self.send({'error':'Not found'},code=404)

    def reject_post(self, message, code):
        # A client can send the body in a second write. Closing an HTTP/1.0
        # socket with that write in flight can lose the response on Windows.
        # Discard only an ordinary, bounded body. Never decode rejected text.
        sizes=self.headers.get_all('Content-Length', [])
        if (len(sizes)==1 and len(sizes[0])<=5 and sizes[0].isascii() and sizes[0].isdigit()
                and 'Transfer-Encoding' not in self.headers and 'Expect' not in self.headers):
            size=int(sizes[0])
            if 0 < size <= 65536:
                try:
                    self.rfile.read(size)
                except (TimeoutError, ConnectionError):
                    return
        self.send({'error':message},code=code)

    def do_POST(self):
        local_notice = self.path == '/api/notice' and self.local_editor()
        local_changes = self.path == '/api/changes' and self.local_editor()
        if self.path!='/api/review' and not (local_notice or local_changes):
            return self.reject_post('Not found',404)
        origin=self.headers.get('Origin')
        if origin and urlsplit(origin).netloc!=self.headers.get('Host'):
            return self.reject_post('Same origin required',403)
        if self.headers.get_content_type()!='application/json' or self.headers.get('X-Desk')!='1':
            return self.reject_post('Invalid request',400)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=(65536 if local_changes else 10000): raise ValueError()
            data=json.loads(self.rfile.read(n))
            if local_changes:
                from revision_check import review
                return self.send(review(data))
            if not isinstance(data,dict) or not isinstance(data.get('decision',{}),dict):
                raise ValueError()
            if local_notice:
                from notice_demo import inspect
                if "text" not in data or set(data)-{"text","draft","lift_ids"} or any(
                        not isinstance(v,str) for v in data.values()):
                    raise ValueError()
                return self.send(inspect(data["text"],data.get("draft"),data.get("lift_ids")))
            state=self.server.desk.run(**data)
        except (ValueError,TypeError,KeyError,RecursionError):
            return self.send({'error':'Invalid or stale review. Reload the selected event.'},code=400)
        except Exception:
            return self.send({'error':'Review unavailable. Hold the draft for manual verification.'},code=503)
        self.send(state)

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--port',default=8765,type=int)
    parser.add_argument('--sprite',action='store_true',help='Bind on a private Sprite only')
    parser.add_argument('--batch',action='store_true',help='Run the entire historical watchlist once')
    parser.add_argument('--state',default=ROOT/'.state'/'desk.sqlite')
    args=parser.parse_args()
    desk=Desk(args.state)
    if args.sprite and os.getenv('DETOUR_PINECONE') not in ('hybrid','bm25'):
        parser.error('Configure the private connector before running in Sprite mode.')
    if args.batch:
        verified=False
        for report in desk.batch(include_ranks=args.sprite):
            print(json.dumps(report))
            if args.sprite and report['connector'] in ('empty','unavailable'):
                parser.error(f"Search {report['connector']} at {report['station']}. "
                             "Stop for connector verification.")
            verified |= report['connector']=='connected'
        if args.sprite and not verified:
            parser.error('No fresh search was observed. Use verify for a live test.')
        return
    address='0.0.0.0' if args.sprite else '127.0.0.1'
    with ThreadingHTTPServer((address,args.port),Handler) as server:
        server.desk=desk
        print(f'Detour Loop running at http://{address}:{server.server_port}',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
