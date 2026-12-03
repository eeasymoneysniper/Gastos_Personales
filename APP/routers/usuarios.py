from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from APP.database import get_db
from APP.modelos.usuarios import Usuario
from APP.schemas import UsuarioCreate, UsuarioResponse
from APP.hash import get_password_hashed

router = APIRouter()

@router.get("/usuarios",response_model=list[UsuarioResponse],status_code=status.HTTP_200_OK)
async def obtener_usuarios(db : Annotated[Session,Depends(get_db)],skip = 0,limit = 5):
    return db.query(Usuario).offset(skip).limit(limit).all()

@router.post("/usuarios", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
async def crear_usuario(usuario: UsuarioCreate, db: Annotated[Session, Depends(get_db)]):
    if db.query(Usuario).filter(Usuario.dni == usuario.dni).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El DNI ya está registrado")
    if db.query(Usuario).filter(Usuario.email == usuario.email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado")

    nuevo_usuario = Usuario(
        nombre=usuario.nombre,
        dni=usuario.dni,
        email=usuario.email,
        contraseña_hash=get_password_hashed(usuario.contraseña)
    )

    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)

    return nuevo_usuario