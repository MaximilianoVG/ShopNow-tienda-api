from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from app.core.security import validar_token
import csv
import os
from datetime import datetime

router = APIRouter(
    tags=["Inventario"],
    dependencies=[Depends(validar_token)]
)

ARCH_PRODUCTOS = "data/productos.csv"
ARCH_MOVIMIENTOS = "data/movimientos.csv"

# INICIALIZAR ARCHIVOS

def inicializar_archivo():
    if not os.path.exists(ARCH_PRODUCTOS):
        with open(ARCH_PRODUCTOS, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id_producto","nombre","precio","stock","categoria","activo"])

def inicializar_movimientos():
    if not os.path.exists(ARCH_MOVIMIENTOS):
        with open(ARCH_MOVIMIENTOS, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "id_movimiento",
                "id_producto",
                "tipo",
                "cantidad",
                "stock_final",
                "fecha"
            ])

# LECTURA

def leer_productos():
    inicializar_archivo()
    productos = []

    with open(ARCH_PRODUCTOS, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            row["id_producto"] = int(row["id_producto"])
            row["precio"] = float(row["precio"])
            row["stock"] = int(row["stock"])
            row["categoria"] = row.get("categoria") or "General"
            row["activo"] = row["activo"] == "True"
            productos.append(row)

    return productos

def leer_movimientos():
    inicializar_movimientos()
    movimientos = []

    with open(ARCH_MOVIMIENTOS, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            row["id_movimiento"] = int(row["id_movimiento"])
            row["id_producto"] = int(row["id_producto"])
            row["cantidad"] = int(row["cantidad"])
            row["stock_final"] = int(row["stock_final"])
            movimientos.append(row)

    return movimientos

# GUARDADO

def guardar_productos(productos):
    with open(ARCH_PRODUCTOS, mode="w", newline="", encoding="utf-8") as f:
        campos = ["id_producto","nombre","precio","stock","categoria","activo"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(productos)

def guardar_movimiento(movimiento):
    movimientos = leer_movimientos()
    nuevo_id = max([m["id_movimiento"] for m in movimientos], default=0) + 1

    movimiento["id_movimiento"] = nuevo_id

    with open(ARCH_MOVIMIENTOS, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "id_movimiento",
            "id_producto",
            "tipo",
            "cantidad",
            "stock_final",
            "fecha"
        ])
        writer.writerow(movimiento)

# MODELOS

class InventarioUpdateV2(BaseModel):
    id_producto: int = Field(..., example=1)
    operacion: str = Field(..., example="agregar")
    cantidad: int = Field(..., example=5)

    class Config:
        json_schema_extra = {
            "example": {
                "id_producto": 1,
                "operacion": "agregar",
                "cantidad": 5
            }
        }

class InventarioUpdate(BaseModel):
    id_producto: int
    operacion: str
    cantidad: int

# ======================================================
# RUTAS
# ======================================================

# -------- REPORTE V1 --------
@router.get("/v1/inventario")
def reporte_inventario_V1():
    db_productos = leer_productos()

    return [
        {
            "id_producto": p["id_producto"],
            "nombre": p["nombre"],
            "stock_actual": p["stock"]
        }
        for p in db_productos if p["activo"]
    ]

# -------- REPORTE V2 --------
@router.get("/v2/inventario")
def reporte_inventario_v2():
    db_productos = leer_productos()

    inventario = []

    for p in db_productos:
        if p["activo"]:
            inventario.append({
                "id_producto": p["id_producto"],
                "nombre": p["nombre"],
                "categoria": p["categoria"],
                "stock_actual": p["stock"],
                "disponible": p["stock"] > 0,
                "nivel": (
                    "agotado" if p["stock"] == 0 else
                    "bajo" if p["stock"] < 5 else
                    "normal"
                )
            })

    return {
        "total_productos": len(inventario),
        "inventario": inventario
    }

# -------- MODIFICAR INVENTARIO V2 --------
@router.patch("/v2/inventario")
def modificar_inventario_v2(data: InventarioUpdateV2):
    db_productos = leer_productos()
    operacion = data.operacion.lower()

    if operacion not in ["agregar", "descontar"]:
        raise HTTPException(status_code=400, detail="Operación inválida")

    if data.cantidad <= 0:
        raise HTTPException(status_code=400, detail="Cantidad inválida")

    for p in db_productos:
        if p["id_producto"] == data.id_producto:

            if not p["activo"]:
                raise HTTPException(status_code=400, detail="Producto inactivo")

            if operacion == "agregar":
                p["stock"] += data.cantidad
                tipo = "entrada"

            else:  # descontar
                if p["stock"] < data.cantidad:
                    raise HTTPException(status_code=400, detail="Stock insuficiente")

                p["stock"] -= data.cantidad
                tipo = "salida"

            # 🔥 GUARDAR MOVIMIENTO
            guardar_movimiento({
                "id_producto": p["id_producto"],
                "tipo": tipo,
                "cantidad": data.cantidad,
                "stock_final": p["stock"],
                "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

            guardar_productos(db_productos)

            return {
                "mensaje": "Inventario actualizado",
                "tipo_movimiento": tipo,
                "stock_actual": p["stock"]
            }

    raise HTTPException(status_code=404, detail="Producto no encontrado")

# -------- VER MOVIMIENTOS --------
@router.get("/v1/movimientos")
def obtener_movimientos():
    movimientos = leer_movimientos()

    return {
        "total_movimientos": len(movimientos),
        "movimientos": movimientos
    }