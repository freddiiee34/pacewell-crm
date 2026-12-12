"""Test du script de mise en place Klaviyo contre un faux Klaviyo local."""

import json
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


class FauxKlaviyo(BaseHTTPRequestHandler):
    etat: dict = {}

    def log_message(self, *a):
        pass

    def _rep(self, code, corps):
        b = json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/vnd.api+json")
        self.end_headers()
        self.wfile.write(b)

    def _ok(self):
        if self.headers.get("Authorization") != "Klaviyo-API-Key pk_bonne":
            self._rep(401, {"errors": [{"detail": "bad key"}]})
            return False
        assert self.headers.get("revision")
        return True

    def do_GET(self):
        if not self._ok():
            return
        chemin, _, requete = self.path.partition("?")
        ressource = chemin.split("/")[-1]
        filtre = urllib.parse.unquote(urllib.parse.parse_qs(requete)["filter"][0])
        nom = filtre.split('"')[1]
        trouves = [{"id": i, "attributes": {"name": n}} for i, n in self.etat[ressource].items() if n == nom]
        self._rep(200, {"data": trouves})

    def do_POST(self):
        if not self._ok():
            return
        ressource = self.path.split("/")[-1]
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        nouvel_id = f"{ressource[:3]}{len(self.etat[ressource]) + 1}"
        self.etat[ressource][nouvel_id] = corps["data"]["attributes"]["name"]
        self.etat.setdefault("posts", []).append(corps)
        self._rep(201, {"data": {"id": nouvel_id}})


@pytest.fixture
def klaviyo(monkeypatch):
    FauxKlaviyo.etat = {"lists": {"lisX": "Pacewell · Route · Débuter"}, "templates": {}}
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), FauxKlaviyo)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    import setup_klaviyo
    monkeypatch.setattr(setup_klaviyo, "API", f"http://127.0.0.1:{serveur.server_port}/api")
    yield setup_klaviyo
    serveur.shutdown()


def test_cree_ce_qui_manque_et_garde_l_existant(klaviyo):
    r = klaviyo.preparer("pk_bonne", afficher=lambda *_: None)
    assert r["listes"]["ROUTE_DEBUTANT"] == "lisX"
    assert len(FauxKlaviyo.etat["lists"]) == 5
    assert r["modele"]
    modele = [p for p in FauxKlaviyo.etat["posts"] if p["data"]["type"] == "template"][0]
    assert "{{ event.conseil_1 }}" in modele["data"]["attributes"]["html"]


def test_relance_sans_doublon(klaviyo):
    klaviyo.preparer("pk_bonne", afficher=lambda *_: None)
    klaviyo.preparer("pk_bonne", afficher=lambda *_: None)
    assert len(FauxKlaviyo.etat["lists"]) == 5
    assert len(FauxKlaviyo.etat["templates"]) == 1


def test_simulation_ne_cree_rien(klaviyo):
    klaviyo.preparer("pk_bonne", simulation=True, afficher=lambda *_: None)
    assert len(FauxKlaviyo.etat["lists"]) == 1


def test_mauvaise_cle(klaviyo):
    with pytest.raises(klaviyo.ErreurKlaviyo, match="Clé refusée"):
        klaviyo.preparer("pk_fausse", afficher=lambda *_: None)
