from fastapi import FastAPI
from APP.routers import auth, usuarios,categorias,gastos

app = FastAPI()

app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(categorias.router)
app.include_router(gastos.router)