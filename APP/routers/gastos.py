from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status,Query
from sqlalchemy.orm import Session
from APP.database import get_db
from APP.modelos.gasto import Gasto
from APP.modelos.categoria import Categoria
from APP.modelos.usuarios import Usuario
from APP.schemas import GastoCreate, GastoResponse, GastoUpdate
from APP.routers.auth import get_current_user
from datetime import datetime
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

router = APIRouter()

def escapar_like(texto: str) -> str:
    texto = texto.replace("\\", "\\\\")
    texto = texto.replace("%", "\\%")
    texto = texto.replace("_", "\\_")
    return texto

@router.post("/gastos", response_model=GastoResponse, status_code=status.HTTP_201_CREATED)
async def crear_gasto(gasto: GastoCreate, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    categoria = db.query(Categoria).filter(Categoria.categoria_id == gasto.categoria_id, Categoria.usuario_id == current_user.usuario_id).first()
    if not categoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria no encontrada")
    
    nuevo_gasto = Gasto(usuario_id=current_user.usuario_id, monto=gasto.monto, descripcion=gasto.descripcion, categoria_id=gasto.categoria_id)
    try:
        db.add(nuevo_gasto)
        db.commit()
        db.refresh(nuevo_gasto)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Error de integridad al crear el gasto")
    
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error al crear el gasto")
    return nuevo_gasto


@router.get("/gastos", response_model=list[GastoResponse], status_code=status.HTTP_200_OK)
async def obtener_gastos(db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)], skip: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1,le=100)] = 20,categoria_id: Annotated[int | None, Query(ge=1)] = None,
    desde: datetime | None = None,
    hasta: datetime | None = None,buscar:Annotated[str | None, Query(min_length=1, max_length=100)] = None):
    query= db.query(Gasto).filter(Gasto.usuario_id == current_user.usuario_id)
    if categoria_id is not None:
        query = query.filter(Gasto.categoria_id == categoria_id)
    if desde is not None:
        query = query.filter(Gasto.fecha >= desde)
    if hasta is not None:
        query = query.filter(Gasto.fecha < hasta)
    if buscar is not None:
        query = query.filter(Gasto.descripcion.ilike(f"%{escapar_like(buscar)}%", escape='\\'))
    return query.order_by(Gasto.fecha.desc(),Gasto.gasto_id.desc()).offset(skip).limit(limit).all()
        
        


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
    
    try:
        if gasto.monto is not None:
            gasto_existente.monto = gasto.monto
        if gasto.descripcion is not None:
            gasto_existente.descripcion = gasto.descripcion
        db.commit()
        db.refresh(gasto_existente)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Error de integridad al actualizar el gasto")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error al actualizar el gasto")
    return gasto_existente

@router.delete("/gastos/{gasto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_gasto(gasto_id: int, db: Annotated[Session, Depends(get_db)], current_user: Annotated[Usuario, Depends(get_current_user)]):
    gasto = db.query(Gasto).filter(Gasto.gasto_id == gasto_id, Gasto.usuario_id == current_user.usuario_id).first()
    if not gasto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gasto no encontrado")
    
    try:
        db.delete(gasto)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Error de integridad al eliminar el gasto")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error al eliminar el gasto")