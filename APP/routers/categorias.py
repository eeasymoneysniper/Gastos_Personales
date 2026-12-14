from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from APP.database import get_db
from APP.modelos.categoria import Categoria
from APP.modelos.usuarios import Usuario
from APP.schemas import CategoriaCreate, CategoriaResponse
from APP.routers.auth import get_current_user


router = APIRouter()

@router.get("/categorias", response_model=list[CategoriaResponse], status_code=status.HTTP_200_OK)
async def categorias(db: Annotated[Session, Depends(get_db)],current_user: Annotated[Usuario, Depends(get_current_user)], skip: int = 0, limit: int = 5):
    return db.query(Categoria).filter(Categoria.usuario_id == current_user.usuario_id).offset(skip).limit(limit).all()


@router.post("/categorias", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED)
async def crear_categoria(categoria: CategoriaCreate, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    nueva_categoria = Categoria(nombre=categoria.nombre,usuario_id=current_user.usuario_id)
    db.add(nueva_categoria)
    db.commit()
    db.refresh(nueva_categoria)
    return nueva_categoria

@router.get("/categorias/{categoria_id}", response_model=CategoriaResponse, status_code=status.HTTP_200_OK)
async def obtener_categoria(categoria_id: int, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    categoria = db.query(Categoria).filter(Categoria.categoria_id == categoria_id,Categoria.usuario_id == current_user.usuario_id).first()
    if not categoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")
    return categoria