from pydantic import BaseModel, Field
from datetime import datetime

class UsuarioCreate(BaseModel):
    nombre: str
    dni: str
    email: str
    contraseña: str


class UsuarioResponse(BaseModel):
    usuario_id: int
    nombre: str


class CategoriaCreate(BaseModel):
    nombre: str


class CategoriaResponse(BaseModel):
    nombre: str


class GastoCreate(BaseModel):
    monto: float
    descripcion: str | None = None
    categoria_id: int 


class GastoResponse(BaseModel):
    monto: float
    descripcion: str | None = None
    fecha : datetime 
    categoria_id: int



class CategoriaResponse(BaseModel):
    categoria_id: int
    nombre: str
    
class CategoriaUpdate(BaseModel):
    nombre: str | None = None
    
class CategoriaCreate(BaseModel):
    nombre: str
        
class CategoriaUpdate(BaseModel):
    nombre: str | None = None


class GastoCreate(BaseModel):
    monto: float = Field(ge=0)
    descripcion: str | None = None
    categoria_id: int
    
class GastoResponse(BaseModel):
    gasto_id: int
    monto: float
    descripcion: str | None = None
    categoria_id: int 
    
class GastoUpdate(BaseModel):
    monto:  float | None = Field(default=None, ge=0)
    descripcion: str | None = None
    
