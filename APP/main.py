from fastapi import FastAPI
from APP.routers import auth, usuarios

app = FastAPI()

app.include_router(auth.router)
app.include_router(usuarios.router)