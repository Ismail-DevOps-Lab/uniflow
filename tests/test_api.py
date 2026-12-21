import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ne jamais tester sur DATABASE_URL de l'application.
temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = os.getenv("UNIFLOW_TEST_URL") or (
    "sqlite:///" + (Path(temp.name) / "test.db").as_posix()
)
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def profil(n):
    return {
        "matricule": f"E{n}",
        "nom": "Alaoui",
        "prenom": "Sara",
        "email": f"sara{n}@example.org",
        "date_naissance": "2001-10-15",
    }


def test_sante(client):
    for url in [
        "/",
        "/health",
        "/health/live",
        "/health/ready",
        "/docs",
        "/openapi.json",
    ]:
        assert client.get(url).status_code == 200


def test_erreurs(client):
    assert (
        client.post(
            "/api/etudiants", json={**profil(9), "email": "invalide"}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/etudiants", json={**profil(9), "nom": "   "}).status_code
        == 422
    )
    assert client.get("/api/etudiants/999999").status_code == 404
    assert (
        client.post(
            "/api/inscriptions", json={"etudiant_id": 99999, "formation_id": 99999}
        ).status_code
        == 404
    )


def test_parcours(client):
    def creer(route, data):
        r = client.post("/api/" + route, json=data)
        assert r.status_code == 201, r.text
        return r.json()["id"]

    a = creer("etudiants", profil(1))
    b = creer("etudiants", profil(2))
    assert (
        client.post("/api/etudiants", json={**profil(1), "matricule": "EX"}).status_code
        == 409
    )
    cours = {"code": "WEB", "nom": "Développement", "capacite": 1, "duree_mois": 6}
    f = creer("formations", cours)
    lien = {"formation_id": f, "etudiant_id": a}
    i = creer("inscriptions", lien)
    assert client.get(f"/api/etudiants?nom=Ala&formation_id={f}").json()[0]["id"] == a
    assert client.post("/api/inscriptions", json=lien).status_code == 409
    assert (
        client.post("/api/inscriptions", json={**lien, "etudiant_id": b}).status_code
        == 409
    )
    assert client.delete(f"/api/formations/{f}").status_code == 409
    assert client.delete(f"/api/etudiants/{a}").status_code == 409
    for route, data in [
        (f"etudiants/{a}", {**profil(1), "nom": "Idrissi"}),
        (f"formations/{f}", {**cours, "capacite": 2}),
        (f"inscriptions/{i}", {**lien, "statut": "TERMINEE"}),
    ]:
        assert client.put("/api/" + route, json=data).status_code == 200
        assert client.get("/api/" + route).json().items() >= data.items()
    for route in [
        f"inscriptions/{i}",
        f"etudiants/{a}",
        f"etudiants/{b}",
        f"formations/{f}",
    ]:
        assert client.delete("/api/" + route).status_code == 204
