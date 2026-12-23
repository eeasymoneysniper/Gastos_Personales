from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UsuarioCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    dni: str = Field(min_length=1, max_length=20)
    email: EmailStr = Field(max_length=150)
    contraseña: str = Field(min_length=8, max_length=128)


class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    usuario_id: int
    nombre: str


class CategoriaCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=100)


class CategoriaUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str | None = Field(default=None, min_length=1, max_length=100)


class CategoriaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    categoria_id: int
    nombre: str


class GastoCreate(BaseModel):
    monto: Decimal = Field(ge=0, lt=100_000_000, max_digits=10, decimal_places=2, allow_inf_nan=False)
    descripcion: str | None = Field(default=None, max_length=100)
    categoria_id: int = Field(ge=1)


class GastoUpdate(BaseModel):
    monto: Decimal | None = Field(default=None, ge=0, lt=100_000_000, max_digits=10, decimal_places=2, allow_inf_nan=False)
    descripcion: str | None = Field(default=None, max_length=100)


class GastoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    gasto_id: int
    monto: Decimal
    descripcion: str | None = None
    fecha: datetime
    categoria_id: int 




#DEFINICION model_config = ConfigDict(from_attributes=True)
"""
"Cuando te pase un objeto que no es un diccionario (por ejemplo un objeto SQLAlchemy Usuario), 
no busques usuario["nombre"], buscá usuario.nombre."
"""
