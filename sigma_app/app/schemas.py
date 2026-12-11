"""Formato e limites dos dados que o navegador pode enviar."""
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegistroIn(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254)
    senha: str = Field(min_length=8, max_length=128)

    @field_validator("nome")
    @classmethod
    def _nome(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("nome vazio")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if not _EMAIL.match(v):
            raise ValueError("e-mail inválido")
        return v


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    senha: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        return v.strip().lower()


class RespostaIn(BaseModel):
    id_item: int
    escolha: int = Field(ge=0, le=10)


class FinalizarIn(BaseModel):
    respostas: list[RespostaIn] = Field(default_factory=list, max_length=200)


class TrilhaIn(BaseModel):
    assunto: str = Field(min_length=1, max_length=10)
    nivel: int = Field(ge=1, le=3)


class SimDisc(BaseModel):
    assuntos: list[str] = Field(default_factory=list, max_length=20)
    n: int = Field(default=0, ge=0, le=500)


class SimuladoIn(BaseModel):
    pt: SimDisc = Field(default_factory=SimDisc)
    mat: SimDisc = Field(default_factory=SimDisc)


class LetraIn(BaseModel):
    letra: str

    @field_validator("letra")
    @classmethod
    def _letra(cls, v):
        v = v.strip().lower()
        if not re.fullmatch(r"[a-z]", v):
            raise ValueError("letra inválida")
        return v


class ValorIn(BaseModel):
    valor: float = Field(ge=-100000, le=100000)


class RedacaoIn(BaseModel):
    tema: str = Field(min_length=1, max_length=300)
    texto: str = Field(min_length=1, max_length=20000)


class AvaliacaoIn(BaseModel):
    c: list[int] = Field(min_length=5, max_length=5)
    comentario: str = Field(default="", max_length=5000)

    @field_validator("c")
    @classmethod
    def _notas(cls, v):
        if any(n not in (0, 40, 80, 120, 160, 200) for n in v):
            raise ValueError("nota inválida")
        return v


class ConfigIn(BaseModel):
    th: Literal["auto", "light", "dark"]
    sn: int = Field(ge=0, le=1)
    rm: int = Field(ge=0, le=1)


class ZerarIn(BaseModel):
    confirmar: bool