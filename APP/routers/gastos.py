from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from APP.database import get_db
from APP.modelos.gasto import Gasto
from APP.modelos.categoria import Categoria
from APP.modelos.usuarios import Usuario
from APP.schemas import GastoCreate, GastoResponse, GastoUpdate
from APP.routers.auth import get_current_user


router = APIRouter()


@router.post("/gastos", response_model=GastoResponse, status_code=status.HTTP_201_CREATED)
async def crear_gasto(gasto: GastoCreate, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    categoria = db.query(Categoria).filter(Categoria.categoria_id == gasto.categoria_id, Categoria.usuario_id == current_user.usuario_id).first()
    if not categoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")
    nuevo_gasto = Gasto(usuario_id=current_user.usuario_id, monto=gasto.monto, descripcion=gasto.descripcion, categoria_id=gasto.categoria_id)
    db.add(nuevo_gasto)
    db.commit()
    db.refresh(nuevo_gasto)
    return nuevo_gasto


@router.get("/gastos", response_model=list[GastoResponse], status_code=status.HTTP_200_OK)
async def obtener_gastos(db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)], skip: int = 0, limit: int = 5):
    return db.query(Gasto).filter(Gasto.usuario_id == current_user.usuario_id).offset(skip).limit(limit).all()


@router.get("/gastos/{gasto_id}", response_model=GastoResponse, status_code=status.HTTP_200_OK)
async def obtener_gasto(gasto_id: int, db: Annotated[Session, Depends (get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    gasto = db.query(Gasto).filter(Gasto.gasto_id == gasto_id, Gasto.usuario_id == current_user.usuario_id).first()
    if not gasto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado")
    return gasto

@router.put("/gastos/{gasto_id}", response_model=GastoResponse, status_code=status.HTTP_200_OK) 
async def actualizar_gasto(gasto_id: int, gasto: GastoUpdate, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    gasto_existente = db.query(Gasto).filter(Gasto.gasto_id == gasto_id, Gasto.usuario_id == current_user.usuario_id).first()
    if not gasto_existente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado")
    if gasto.monto is not None:
        gasto_existente.monto = gasto.monto
    if gasto.descripcion is not None:
        gasto_existente.descripcion = gasto.descripcion
    db.commit()
    db.refresh(gasto_existente)
    return gasto_existente

@router.delete("/gastos/{gasto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_gasto(gasto_id: int, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    gasto = db.query(Gasto).filter(Gasto.gasto_id == gasto_id, Gasto.usuario_id == current_user.usuario_id).first()
    if not gasto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado")
    db.delete(gasto)
    db.commit()