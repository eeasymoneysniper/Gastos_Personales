from sqlalchemy import Column, Integer, String, ForeignKey,UniqueConstraint

from APP.database import Base


class Categoria(Base):
    __tablename__ = "categoria"

    categoria_id = Column(Integer,primary_key=True,index=True)
    nombre = Column(String(100),nullable=False)
    usuario_id = Column(Integer,ForeignKey("usuario.usuario_id"),nullable=False)
    UniqueConstraint("usuario_id","nombre")