"""Sirve el juego en el navegador (puerto 8090) y pasa las llamadas de la API al backend.

Uso: python servir.py [puerto de la API, 8081 si no se indica]
Escucha en toda la red local, para poder abrirlo desde el celular.
"""
import functools
import http.server
import socket
import sys
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

API = f"http://127.0.0.1:{sys.argv[1] if len(sys.argv) > 1 else 8081}"
SITE = Path(__file__).resolve().parent / "build/app/build/web"


class Handler(http.server.SimpleHTTPRequestHandler):
    def api(self, body=None):
        request = urllib.request.Request(API + self.path, data=body, headers={"content-type": "application/json"})
        try:
            reply = urllib.request.urlopen(request, timeout=30)
        except urllib.error.HTTPError as error:
            reply = error
        except OSError:
            return self.send_error(502)
        data = reply.read()
        self.send_response(reply.status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.api(self.rfile.read(int(self.headers["content-length"])))

    def do_GET(self):
        self.api() if self.path.startswith("/leaderboard") else super().do_GET()

    def end_headers(self):
        # Sin esto, el celular sigue mostrando la versión anterior del juego.
        self.send_header("cache-control", "no-cache")
        super().end_headers()


def running():
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", 8090)) == 0


if not (SITE / "index.html").exists():
    sys.exit("Falta armar el juego web. En Git Bash: bash vista_web/armar.sh")
# En Windows dos programas pueden abrir el mismo puerto sin error: se revisa antes.
already = running()
server = None if already else http.server.ThreadingHTTPServer(("0.0.0.0", 8090), functools.partial(Handler, directory=str(SITE)))
print("\n  JUEGO ENCENDIDO" + (" (ya lo estaba)" if already else ". No cierres esta ventana.") + "\n")
print("  En esta compu:  http://localhost:8090\n")
print("  En el celular, con la misma red, prueba:")
for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
    hint = "   <- punto de acceso del iPhone" if ip.startswith("172.20.10.") else ""
    print(f"      http://{ip}:8090{hint}")
print(flush=True)
webbrowser.open("http://localhost:8090")
if server:
    server.serve_forever()
