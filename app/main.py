from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import ROOT, Base, engine, get_db
from .models import Etudiant, Formation, Inscription
from .schemas import (
    EtudiantIn,
    EtudiantOut,
    FormationIn,
    FormationOut,
    InscriptionIn,
    InscriptionOut,
    Statut,
)
from .services import enregistrer, obtenir, supprimer


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="UniFlow",
    version="0.1.0",
    lifespan=lifespan,
    description="Étudiants, formations et inscriptions",
)
DB = Annotated[Session, Depends(get_db)]
static = ROOT / "app" / "static"
app.mount("/static", StaticFiles(directory=static), name="static")


@app.get("/", include_in_schema=False)
def accueil():
    return FileResponse(static / "index.html")


@app.get("/health", tags=["Santé"])
@app.get("/health/live", tags=["Santé"])
def health():
    return {"status": "ok", "application": "uniflow"}


@app.get("/health/ready", tags=["Santé"])
def ready(db: DB):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Base de données indisponible.") from None
    return {"status": "ok", "database": engine.dialect.name}


@app.get("/api/etudiants", tags=["Étudiants"], response_model=list[EtudiantOut])
def etudiants(db: DB, nom: str = "", formation_id: int | None = None):
    q = select(Etudiant)
    if nom.strip():
        q = q.where(
            (Etudiant.prenom + " " + Etudiant.nom).icontains(
                nom.strip(), autoescape=True
            )
        )
    if formation_id is not None:
        q = q.where(
            Etudiant.id.in_(
                select(Inscription.etudiant_id).where(
                    Inscription.formation_id == formation_id,
                    Inscription.statut == "ACTIVE",
                )
            )
        )
    return db.scalars(q.order_by(Etudiant.id.desc())).all()


@app.get("/api/formations", tags=["Formations"], response_model=list[FormationOut])
def formations(db: DB, nom: str = ""):
    return db.scalars(
        select(Formation)
        .where(Formation.nom.icontains(nom.strip(), autoescape=True))
        .order_by(Formation.id.desc())
    ).all()


@app.get(
    "/api/inscriptions", tags=["Inscriptions"], response_model=list[InscriptionOut]
)
def inscriptions(db: DB, statut: Statut | None = None, formation_id: int | None = None):
    q = select(Inscription)
    if statut:
        q = q.where(Inscription.statut == statut)
    if formation_id is not None:
        q = q.where(Inscription.formation_id == formation_id)
    return db.scalars(q.order_by(Inscription.id.desc())).all()


@app.get("/api/etudiants/{identifiant}", tags=["Étudiants"], response_model=EtudiantOut)
def lire_etudiant(identifiant: int, db: DB):
    return obtenir(db, Etudiant, identifiant)


@app.post(
    "/api/etudiants", tags=["Étudiants"], response_model=EtudiantOut, status_code=201
)
def creer_etudiant(data: EtudiantIn, db: DB):
    return enregistrer(db, Etudiant, data)


@app.put("/api/etudiants/{identifiant}", tags=["Étudiants"], response_model=EtudiantOut)
def modifier_etudiant(identifiant: int, data: EtudiantIn, db: DB):
    return enregistrer(db, Etudiant, data, identifiant)


@app.delete("/api/etudiants/{identifiant}", tags=["Étudiants"], status_code=204)
def supprimer_etudiant(identifiant: int, db: DB):
    supprimer(db, Etudiant, identifiant)


@app.get(
    "/api/formations/{identifiant}", tags=["Formations"], response_model=FormationOut
)
def lire_formation(identifiant: int, db: DB):
    return obtenir(db, Formation, identifiant)


@app.post(
    "/api/formations", tags=["Formations"], response_model=FormationOut, status_code=201
)
def creer_formation(data: FormationIn, db: DB):
    return enregistrer(db, Formation, data)


@app.put(
    "/api/formations/{identifiant}", tags=["Formations"], response_model=FormationOut
)
def modifier_formation(identifiant: int, data: FormationIn, db: DB):
    return enregistrer(db, Formation, data, identifiant)


@app.delete("/api/formations/{identifiant}", tags=["Formations"], status_code=204)
def supprimer_formation(identifiant: int, db: DB):
    supprimer(db, Formation, identifiant)


@app.get(
    "/api/inscriptions/{identifiant}",
    tags=["Inscriptions"],
    response_model=InscriptionOut,
)
def lire_inscription(identifiant: int, db: DB):
    return obtenir(db, Inscription, identifiant)


@app.post(
    "/api/inscriptions",
    tags=["Inscriptions"],
    response_model=InscriptionOut,
    status_code=201,
)
def creer_inscription(data: InscriptionIn, db: DB):
    return enregistrer(db, Inscription, data)


@app.put(
    "/api/inscriptions/{identifiant}",
    tags=["Inscriptions"],
    response_model=InscriptionOut,
)
def modifier_inscription(identifiant: int, data: InscriptionIn, db: DB):
    return enregistrer(db, Inscription, data, identifiant)


@app.delete("/api/inscriptions/{identifiant}", tags=["Inscriptions"], status_code=204)
def supprimer_inscription(identifiant: int, db: DB):
    supprimer(db, Inscription, identifiant)
