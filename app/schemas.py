from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Statut = Literal["ACTIVE", "ANNULEE", "TERMINEE"]
Nom = Annotated[str, Field(min_length=1, max_length=120)]
Code = Annotated[str, Field(min_length=1, max_length=40)]


class Schema(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True, extra="forbid", from_attributes=True
    )


class EtudiantIn(Schema):
    matricule: Code
    nom: Nom
    prenom: Nom
    email: EmailStr
    date_naissance: date

    @field_validator("date_naissance")
    @classmethod
    def date_passee(cls, valeur):
        if valeur >= date.today():
            raise ValueError("La naissance doit être antérieure à aujourd’hui.")
        return valeur

    @field_validator("matricule")
    @classmethod
    def normaliser_matricule(cls, valeur):
        return valeur.upper()

    @field_validator("email")
    @classmethod
    def normaliser_email(cls, valeur):
        return valeur.lower()


class EtudiantOut(EtudiantIn):
    id: int
    created_at: datetime


class FormationIn(Schema):
    code: Code
    nom: Nom
    description: str = Field(default="", max_length=2000)
    duree_mois: int = Field(gt=0, le=1200)
    capacite: int = Field(gt=0, le=1000000)

    @field_validator("code")
    @classmethod
    def normaliser_code(cls, valeur):
        return valeur.upper()


class FormationOut(FormationIn):
    id: int
    created_at: datetime


class InscriptionIn(Schema):
    etudiant_id: int = Field(gt=0)
    formation_id: int = Field(gt=0)
    statut: Statut = "ACTIVE"


class InscriptionOut(InscriptionIn):
    id: int
    date_inscription: date
