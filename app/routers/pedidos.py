from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List
from app.core.security import validar_token
from datetime import datetime
from app.core.rabbitmq import get_connection
import csv
import os
import json
import pika


router = APIRouter(
    tags=["Pedidos"],
    dependencies=[Depends(validar_token)]
)

ARCH_PEDIDOS = "data/pedidos.csv"
ARCH_PRODUCTOS = "data/productos.csv"
ARCH_CLIENTES = "data/clientes.csv"


# -------- CREAR ARCHIVO SI NO EXISTE --------
def inicializar_archivo():
    if not os.path.exists(ARCH_PEDIDOS):
        with open(ARCH_PEDIDOS, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id_pedido","id_cliente","productos","total","fecha_compra","activo"])

#--------- ENVIAR PEDIDO A COLA ----------
def enviar_pedido_a_cola(pedido: dict):
    connection = get_connection()
    channel = connection.channel()

    channel.queue_declare(queue='cola_pedidos', durable=True)

    channel.basic_publish(
        exchange='',
        routing_key='cola_pedidos',
        body=json.dumps(pedido),
        properties=pika.BasicProperties(
            delivery_mode=2,  # hacer el mensaje persistente
        )
    )
    connection.close()

# -------- LEER CSV --------
def leer_pedidos():
    inicializar_archivo()
    pedidos = []

    with open(ARCH_PEDIDOS, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            row["id_pedido"] = int(row["id_pedido"])
            row["id_cliente"] = int(row["id_cliente"])
            row["total"] = float(row["total"])
            row["productos"] = json.loads(row["productos"])
            row["activo"] = row["activo"] == "True"
            pedidos.append(row)

    return pedidos

#---------- LEER PRODUCTOS --------
def leer_productos():
    if not os.path.exists(ARCH_PRODUCTOS):
        return []

    productos = []

    with open(ARCH_PRODUCTOS, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            row["id_producto"] = int(row["id_producto"])
            row["precio"] = float(row["precio"])
            row["stock"] = int(row["stock"])
            row["activo"] = row["activo"] == "True"
            productos.append(row)

    return productos

#---------- LEER CLIENTES --------
def leer_clientes():
    if not os.path.exists(ARCH_CLIENTES):
        return []

    clientes = []

    with open(ARCH_CLIENTES, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            row["id_cliente"] = int(row["id_cliente"])
            row["activo"] = row["activo"] == "True"
            clientes.append(row)

    return clientes


# -------- GUARDAR CSV --------
def guardar_pedidos(pedidos):
    with open(ARCH_PEDIDOS, mode="w", newline="", encoding="utf-8") as f:
        campos = ["id_pedido","id_cliente","productos","total","fecha_compra","activo"]
        writer = csv.DictWriter(f, fieldnames=campos)

        writer.writeheader()

        for p in pedidos:
            fila = p.copy()
            fila["productos"] = json.dumps(fila["productos"])
            writer.writerow(fila)

#-------- GUARDAR PRODUCTOS --------
def guardar_productos(productos):
    with open(ARCH_PRODUCTOS, mode="w", newline="", encoding="utf-8") as f:
        campos = ["id_producto","nombre","precio","stock","categoria","activo"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(productos)


# -------- MODELOS --------
class ProductoPedido(BaseModel):
    id_producto: int
    cantidad: int
    precio_unitario: float

class PedidoProducto(BaseModel):
    id_producto: int = Field(..., example=1)
    cantidad: int = Field(..., example=2)

class PedidoCreate(BaseModel):
    id_cliente: int
    productos: List[ProductoPedido]
    total: float

class PedidoCreateV2(BaseModel):
    id_cliente: int = Field(..., example=1)
    productos: list[PedidoProducto]

    class Config:
        json_schema_extra = {
            "example": {
                "id_cliente": 1,
                "productos": [
                    {"id_producto": 1, "cantidad": 2},
                    {"id_producto": 2, "cantidad": 1}
                ]
            }
        }

class ProductoPedidoV2(BaseModel):
    id_producto: int
    cantidad: int
    precio_unitario: float
    subtotal: float

class PedidoproductoV2(BaseModel):
    id_producto: int = Field(..., example=1)
    cantidad: int = Field(..., example=2)   

# ======================================================
# RUTAS
# ======================================================

# -------- OBTENER PEDIDOS --------
@router.get("/v1/pedidos")
def obtener_pedidos_v1():
    return leer_pedidos()

#-------- OBTENER PEDIDOS v2 --------
@router.get("/v2/pedidos")
def obtener_pedidos_v2():
    db_pedidos = leer_pedidos()

    pedidos_v2 = []

    for p in db_pedidos:
        nuevo = p.copy()

        # nuevo campo
        nuevo["total_productos"] = sum(prod["cantidad"] for prod in p["productos"])

        pedidos_v2.append(nuevo)

    return {
        "total_pedidos": len(pedidos_v2),
        "pedidos": pedidos_v2
    }

# -------- CREAR PEDIDO --------
@router.post("/v1/pedidos", status_code=201)
def crear_pedido_v1(data: PedidoCreate):

    db_pedidos = leer_pedidos()

    if data.total <= 0:
        raise HTTPException(status_code=400, detail="Total inválido")

    nuevo_id = max([p["id_pedido"] for p in db_pedidos], default=0) + 1

    nuevo_pedido = {
        "id_pedido": nuevo_id,
        "id_cliente": data.id_cliente,
        "productos": [p.model_dump() for p in data.productos],
        "total": data.total,
        "fecha_compra": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    db_pedidos.append(nuevo_pedido)

    guardar_pedidos(db_pedidos)

    return {
        "mensaje": "Pedido registrado",
        "datos": nuevo_pedido
    }

# --------- CREAR PEDIDOS V2 --------

@router.post("/v2/pedidos", status_code=201)
def crear_pedido_v2(data: PedidoCreateV2):

    #  VALIDACIÓN 
    if not data.productos:
        raise HTTPException(status_code=400, detail="Debe incluir productos")

    pedido = {
        "id_cliente": data.id_cliente,
        "productos": [p.model_dump() for p in data.productos]
    }

    enviar_pedido_a_cola(pedido)

    return {
        "mensaje": "Pedido enviado a cola",
        "status": "pendiente"
    }