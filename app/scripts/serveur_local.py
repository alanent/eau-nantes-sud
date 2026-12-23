"""Sert l'application (app/site/) en local comme en ligne, et accepte d'y écrire les fichiers que la page calcule elle-même sur la carte graphique.

    python3 app/scripts/serveur_local.py            ->  http://localhost:8766/nantes, /redon/, /quimper/, /quimperle/, /rennes/, /brest/

Les adresses sont celles du site (firebase.json) : / et /nantes servent app/site/nantes.html, /nantes/ renvoie vers /nantes.

Seuls les noms de la liste ECRITS peuvent être écrits (PUT), dans app/site/ :
- repos_fin.bin, repos_rapide.bin : l'état des rivières après la mise en eau (ouvrir http://localhost:8766/nantes?ecrire-repos,
  une fois en calcul précis et une fois en calcul rapide) ;
- resultats/fin_<scénario>.bin, resultats/rapide_<scénario>.bin : les images des scénarios connus, calculées d'avance
  (ouvrir http://localhost:8766/nantes?ecrire-resultats, une fois en calcul précis et une fois en calcul rapide ; ?ecrire-resultats=1910,h12345 pour quelques-uns).
"""
import http.server, os, re, sys

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
ECRITS = re.compile(r"^/(repos_(fin|rapide)\.bin|resultats/(fin|rapide)_[a-z0-9-]+\.bin)$")
MAX = 64 * 1024 * 1024


class Gestion(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=APP, **k)

    def translate_path(self, path):                                  # comme firebase.json : / et /nantes, c'est la page de Nantes
        if path.split("?")[0] in ("/", "/nantes", "/index.html"): path = "/nantes.html"
        if path.split("?")[0] == "/jumeau-naoned": path = "/jumeau/index.html"
        return super().translate_path(path)

    def send_head(self):                                             # comme firebase.json : /nantes/ renvoie vers /nantes (sinon meta.json… seraient cherchés dans /nantes/)
        if self.path.split("?")[0] == "/nantes/":
            self.send_response(301); self.send_header("Location", "/nantes" + self.path[len("/nantes/"):]); self.end_headers(); return None
        return super().send_head()

    def end_headers(self):                                           # le navigateur redemande à chaque fois si le fichier a changé : jamais une vieille version pendant qu'on travaille
        self.send_header("Cache-Control", "no-cache"); super().end_headers()

    def do_PUT(self):
        m = ECRITS.match(self.path.split("?")[0]); n = int(self.headers.get("Content-Length") or 0)
        if not m or not 0 < n <= MAX or self.client_address[0] not in ("127.0.0.1", "::1"):
            self.send_error(403); return
        data = self.rfile.read(n)
        dest = os.path.join(APP, m.group(1)); os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f: f.write(data)
        print(f"écrit app/site/{m.group(1)} ({n / 1e6:.1f} Mo)", flush=True)
        self.send_response(204); self.end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Gestion).serve_forever()
