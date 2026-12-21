from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, ProgrammingError

from .models import Etudiant, Formation, Inscription


def obtenir(db, modele, identifiant, verrou=False):
    requete = select(modele).where(modele.id == identifiant)
    objet = db.scalar(requete.with_for_update() if verrou else requete)
    if objet is None:
        raise HTTPException(404, f"{modele.__name__} introuvable.")
    return objet


def compter_actives(db, formation_id, exclure=None):
    requete = (
        select(func.count())
        .select_from(Inscription)
        .where(Inscription.formation_id == formation_id, Inscription.statut == "ACTIVE")
    )
    if exclure is not None:
        requete = requete.where(Inscription.id != exclure)
    return db.scalar(requete)


def valider_inscription(db, data, identifiant):
    formation = obtenir(db, Formation, data.formation_id, verrou=True)
    obtenir(db, Etudiant, data.etudiant_id)
    if data.statut != "ACTIVE":
        return
    doublon = select(Inscription.id).where(
        Inscription.formation_id == data.formation_id,
        Inscription.etudiant_id == data.etudiant_id,
        Inscription.statut == "ACTIVE",
    )
    if identifiant is not None:
        doublon = doublon.where(Inscription.id != identifiant)
    if db.scalar(doublon) is not None:
        raise HTTPException(409, "Cet étudiant est déjà inscrit à cette formation.")
    if compter_actives(db, data.formation_id, identifiant) >= formation.capacite:
        raise HTTPException(409, "Cette formation est complète.")


def enregistrer(db, modele, data, identifiant=None):
    objet = (
        modele()
        if identifiant is None
        else obtenir(db, modele, identifiant, verrou=True)
    )
    if modele is Inscription:
        valider_inscription(db, data, identifiant)
    if (
        modele is Formation
        and identifiant is not None
        and data.capacite < compter_actives(db, identifiant)
    ):
        raise HTTPException(409, "Capacité inférieure au nombre d’inscrits actifs.")
    for cle, valeur in data.model_dump().items():
        setattr(objet, cle, valeur)
    db.add(objet)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        messages = {
            Etudiant: "Matricule ou e-mail déjà utilisé.",
            Formation: "Ce code de formation existe déjà.",
            Inscription: "Inscription en conflit. Vérifiez les références.",
        }
        raise HTTPException(409, messages[modele]) from None
    return objet


def supprimer(db, modele, identifiant):

    db.delete(obtenir(db, modele, identifiant))

    try:
        db.commit()

    except (IntegrityError, ProgrammingError) as exc:
        db.rollback()

        if isinstance(exc, ProgrammingError):
            info = exc.orig.args[0] if exc.orig.args else None

            if not isinstance(info, dict) or info.get("C") != "23503":
                raise

        raise HTTPException(409, "Des inscriptions sont liées à cet élément.") from None
