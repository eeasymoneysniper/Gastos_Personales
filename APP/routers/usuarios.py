from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from APP.database import get_db
from APP.modelos.usuarios import Usuario
from APP.routers.auth import get_current_user
from APP.schemas import UsuarioCreate, UsuarioResponse
from APP.hash import get_password_hashed

router = APIRouter()

@router.get("/usuarios/me", response_model=UsuarioResponse, status_code=status.HTTP_200_OK)
async def obtener_mi_usuario(current_user: Annotated[Usuario, Depends(get_current_user)]):
    return current_user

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