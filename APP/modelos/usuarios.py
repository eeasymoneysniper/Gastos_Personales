from sqlalchemy import Column, Integer,String,DateTime, func

from APP.database import Base

class Usuario(Base):
    __tablename__ = "usuario"
    
    usuario_id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100),nullable=False)
    dni = Column(String(20),unique=True,nullable=False)
    email = Column(String(150),unique=True,nullable=False)
    contraseña_hash = Column(String(300),nullable=False)
    created_at = Column(DateTime,server_default=func.now())   
    
    
    

