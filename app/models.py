from datetime import date, datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Etudiant(Base):
    __tablename__ = "etudiants"
    id: Mapped[int] = mapped_column(primary_key=True)
    matricule: Mapped[str] = mapped_column(String(40), unique=True)
    nom: Mapped[str]
    prenom: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    date_naissance: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Formation(Base):
    __tablename__ = "formations"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    nom: Mapped[str]
    description: Mapped[str]
    duree_mois: Mapped[int]
    capacite: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Inscription(Base):
    __tablename__ = "inscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiants.id"), index=True)
    formation_id: Mapped[int] = mapped_column(ForeignKey("formations.id"), index=True)
    date_inscription: Mapped[date] = mapped_column(default=date.today)
    statut: Mapped[str]
    __table_args__ = (
        Index(
            "une_inscription_active",
            "etudiant_id",
            "formation_id",
            unique=True,
            postgresql_where=text("statut = 'ACTIVE'"),
            sqlite_where=text("statut = 'ACTIVE'"),
        ),
    )
