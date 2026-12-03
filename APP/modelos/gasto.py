from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey, func

from APP.database import Base


class Gasto(Base):
    __tablename__ = "gasto"

    gasto_id = Column(Integer, primary_key=True, index=True)
    monto = Column(Numeric(10, 2), nullable=False)
    descripcion = Column(String(100), nullable=True)
    fecha = Column(DateTime, nullable=False, server_default=func.now())
    categoria_id = Column(Integer,ForeignKey("categoria.categoria_id", ondelete="SET NULL"), nullable=True)
