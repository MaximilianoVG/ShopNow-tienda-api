from fastapi import FastAPI
from app.routers import clientes, productos, inventario, pedidos, auth
from dotenv import load_dotenv

load_dotenv()

# Creación de la aplicación FastAPI
app = FastAPI(title="ShopNow API")


app.include_router(auth.router)

app.include_router(clientes.router)
app.include_router(productos.router)
app.include_router(inventario.router)
app.include_router(pedidos.router)