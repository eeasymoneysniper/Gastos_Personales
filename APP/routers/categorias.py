from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError,SQLAlchemyError
from APP.database import get_db
from APP.modelos.categoria import Categoria
from APP.modelos.usuarios import Usuario
from APP.modelos.gasto import Gasto
from APP.schemas import CategoriaCreate, CategoriaResponse,CategoriaUpdate
from APP.routers.auth import get_current_user


router = APIRouter()

@router.get("/categorias", response_model=list[CategoriaResponse], status_code=status.HTTP_200_OK)
async def categorias(db: Annotated[Session, Depends(get_db)],current_user: Annotated[Usuario, Depends(get_current_user)], skip: int = 0, limit: int = 5):
    return db.query(Categoria).filter(Categoria.usuario_id == current_user.usuario_id).offset(skip).limit(limit).all()


@router.post("/categorias", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED)
async def crear_categoria(categoria: CategoriaCreate, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    nueva_categoria = Categoria(nombre=categoria.nombre,usuario_id=current_user.usuario_id)
    
    try:
        db.add(nueva_categoria)
        db.commit()
        db.refresh(nueva_categoria)
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe una categoria con ese nombre")
    
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error al crear la categoria")

    return nueva_categoria

@router.get("/categorias/{categoria_id}", response_model=CategoriaResponse, status_code=status.HTTP_200_OK)
async def obtener_categoria(categoria_id: int, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    categoria = db.query(Categoria).filter(Categoria.categoria_id == categoria_id,Categoria.usuario_id == current_user.usuario_id).first()
    if not categoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")
    return categoria


@router.put("/categorias/{categoria_id}", response_model=CategoriaResponse, status_code=status.HTTP_200_OK)
async def actualizar_categoria(categoria_id: int, categoria: CategoriaUpdate, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    categoria_existente = db.query(Categoria).filter(Categoria.categoria_id == categoria_id,Categoria.usuario_id == current_user.usuario_id).first()
    if not categoria_existente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")
    if categoria.nombre is not None:
        categoria_existente.nombre = categoria.nombre
    db.commit()
    db.refresh(categoria_existente)
    return categoria_existente


@router.delete("/categorias/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_categoria(categoria_id: int, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    categoria = db.query(Categoria).filter(Categoria.categoria_id == categoria_id,Categoria.usuario_id == current_user.usuario_id).first()
    if not categoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")
    
    tiene_gastos = db.query(Gasto).filter(Gasto.categoria_id == categoria_id).first()
    if tiene_gastos:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No se puede eliminar una categoria que tiene gastos asociados")
    db.delete(categoria)
    db.commit()
