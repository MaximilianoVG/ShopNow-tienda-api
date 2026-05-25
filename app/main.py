from fastapi import FastAPI
from app.routers import clientes, productos, inventario, pedidos, auth
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

# Creación de la aplicación FastAPI
app = FastAPI(title="ShopNow API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router)

app.include_router(clientes.router)
app.include_router(productos.router)
app.include_router(inventario.router)
app.include_router(pedidos.router)