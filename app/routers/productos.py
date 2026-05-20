import csv
import os
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from app.core.db import get_connection
from app.core.security import validar_token

# ======================================================
# CONFIGURACIÓN Y ROUTER
# ======================================================

router = APIRouter(
    tags=["Productos"],
    dependencies=[Depends(validar_token)]
)

ARCH_PRODUCTOS = "data/productos.csv"


# ======================================================
# FUNCIONES AUXILIARES (MANEJO DE CSV)
# ======================================================

# -------- CREAR ARCHIVO SI NO EXISTE --------
def inicializar_archivo():
    if not os.path.exists(ARCH_PRODUCTOS):
        with open(ARCH_PRODUCTOS, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id_producto","nombre","precio","stock","categoria","activo"])

# -------- LEER CSV --------
def leer_productos():
    inicializar_archivo()
    productos = []

    with open(ARCH_PRODUCTOS, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            row["id_producto"] = int(row["id_producto"])
            row["precio"] = float(row["precio"])
            row["stock"] = int(row["stock"])
            row["categoria"] = row.get("categoria") or "General"  # asegurar categoria    
            row["activo"] = row["activo"] == "True"
            productos.append(row)

    return productos

# -------- GUARDAR CSV --------
def guardar_productos(productos):
    with open(ARCH_PRODUCTOS, mode="w", newline="", encoding="utf-8") as f:
        campos = ["id_producto","nombre","precio","stock","categoria","activo"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(productos)


# ======================================================
# MODELOS PYDANTIC
# ======================================================

# -------- MODELOS V1 --------
class ProductoCreate(BaseModel):
    nombre: str
    precio: float
    stock: int

class ProductoUpdate(BaseModel):
    id_producto: int
    nombre: Optional[str] = None
    precio: Optional[float] = None
    stock: Optional[int] = None

class ProductoDelete(BaseModel):
    id_producto: int

# -------- MODELOS V2 --------
class ProductoCreateV2(BaseModel):
    nombre: str = Field(..., example="Laptop HP")
    precio: float = Field(..., example=15000)
    stock: int = Field(..., example=10)
    categoria: str = Field(..., example="Tecnología")

    class Config:
        json_schema_extra = {
            "example": {
                "nombre": "Laptop HP",
                "precio": 15000,
                "stock": 10,
                "categoria": "Tecnología"
            }
        }

class ProductoUpdatev2(BaseModel):
    id_producto: int
    nombre: Optional[str] = None
    precio: Optional[float] = None
    stock: Optional[int] = None
    categoria: Optional[str] = None

class ProductoDeleteV2(BaseModel):
    id_producto: int


# ======================================================
# RUTAS V1
# ======================================================

# -------- OBTENER PRODUCTOS V1 --------
@router.get("/v1/productos")
def obtener_productos_v1():
    db_productos = leer_productos()
    return [p for p in db_productos if p["activo"]]

# -------- CREAR PRODUCTO V1 --------
@router.post("/v1/productos", status_code=201)
def crear_producto_v1(producto: ProductoCreate):
    db_productos = leer_productos()

    if producto.precio <= 0 or producto.stock < 0:
        raise HTTPException(status_code=400, detail="Valores inválidos")

    for p in db_productos:
        if p["activo"] and p["nombre"].lower() == producto.nombre.lower():
            raise HTTPException(status_code=400, detail="El producto ya existe")

    nuevo_id = max([p["id_producto"] for p in db_productos], default=0) + 1

    nuevo_producto = {
        "id_producto": nuevo_id,
        "nombre": producto.nombre,
        "precio": producto.precio,
        "stock": producto.stock,
        "activo": True
    }

    db_productos.append(nuevo_producto)
    guardar_productos(db_productos)

    return {"mensaje": "Producto agregado", "datos": nuevo_producto}

# -------- MODIFICAR PRODUCTO V1 --------
@router.patch("/v1/productos")
def modificar_producto_v1(producto: ProductoUpdate):
    db_productos = leer_productos()

    for p in db_productos:
        if p["id_producto"] == producto.id_producto and p["activo"]:

            if producto.nombre:
                for otro in db_productos:
                    if otro["id_producto"] != p["id_producto"] and otro["activo"] and otro["nombre"].lower() == producto.nombre.lower():
                        raise HTTPException(status_code=400, detail="Nombre ocupado")
                p["nombre"] = producto.nombre

            if producto.precio is not None:
                p["precio"] = producto.precio

            if producto.stock is not None:
                p["stock"] = producto.stock

            guardar_productos(db_productos)

            return {"mensaje": "Producto modificado", "datos": p}

    raise HTTPException(status_code=404, detail="Producto no encontrado")


# ======================================================
# RUTAS V2
# ======================================================

# --------- OBTENER PRODUCTOS V2 --------
"""""
@router.get("/v2/productos")
def obtener_productos_v2():
    db_productos = leer_productos()
    productos_v2 = []

    for p in db_productos:
        if p["activo"]:
            nuevo = p.copy()

            # asegurar categoria (compatibilidad con datos viejos)
            nuevo["categoria"] = nuevo.get("categoria", "General")

            # disponible SIEMPRE calculado
            nuevo["disponible"] = p["stock"] > 0

            productos_v2.append(nuevo)

    return {
        "total_productos": len(productos_v2),
        "productos": productos_v2
    }
"""
@router.get("/v2/productos")
def obtener_productos_v2():

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM MVG_Productos()")

    rows = cur.fetchall()

    productos = []

    for row in rows:
        productos.append({
            "id_producto": row[0],
            "nombre": row[1],
            "precio": float(row[2]),
            "stock": row[3],
            "categoria": row[4],
            "activo": row[5],
            "disponible": row[6]
        })

    cur.close()
    conn.close()

    return {
        "total_productos": len(productos),
        "productos": productos
    }

# --------- CREAR PRODUCTOS V2 --------
"""
@router.post("/v2/productos", status_code=201)
def crear_producto_v2(producto: ProductoCreateV2):
    db_productos = leer_productos()

    if len(producto.nombre) < 3:
        raise HTTPException(status_code=400, detail="Nombre muy corto")

    if producto.precio <= 0:
        raise HTTPException(status_code=400, detail="Precio inválido")

    if producto.stock < 0:
        raise HTTPException(status_code=400, detail="Stock inválido")

    for p in db_productos:
        if p["activo"] and p["nombre"].lower().strip() == producto.nombre.lower().strip():
            raise HTTPException(status_code=400, detail="El producto ya existe")

    nuevo_id = max([p["id_producto"] for p in db_productos], default=0) + 1

    nuevo_producto = {
        "id_producto": nuevo_id,
        "nombre": producto.nombre.strip(),
        "precio": producto.precio,
        "stock": producto.stock,
        "categoria": producto.categoria or "General",  # nuevo campo
        "activo": True
    }

    db_productos.append(nuevo_producto)
    guardar_productos(db_productos)

    return {
        "mensaje": "Producto creado correctamente",
        "producto": nuevo_producto
    }
"""
@router.post("/v2/productos", status_code=201)
def crear_producto_v2(producto: ProductoCreateV2):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            CALL MVG_productos_agregar(%s,%s,%s,%s)
        """, (
            producto.nombre,
            producto.precio,
            producto.stock,
            producto.categoria
        ))

        conn.commit()

        return {
            "mensaje": "Producto creado correctamente"
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        cur.close()
        conn.close()
    """_
   
# --------- MODIFICAR PRODUCTO V2 --------
@router.patch("/v2/productos")
def modificar_producto_v2(producto: ProductoUpdatev2):
    db_productos = leer_productos()

    for p in db_productos:
        if p["id_producto"] == producto.id_producto and p["activo"]:

            actualizado = False

            if producto.nombre:
                if len(producto.nombre) < 3:
                    raise HTTPException(status_code=400, detail="Nombre muy corto")

                for otro in db_productos:
                    if otro["id_producto"] != p["id_producto"] and otro["activo"] and otro["nombre"].lower() == producto.nombre.lower():
                        raise HTTPException(status_code=400, detail="Nombre ocupado")

                p["nombre"] = producto.nombre.strip()
                actualizado = True

            if producto.precio is not None:
                if producto.precio <= 0:
                    raise HTTPException(status_code=400, detail="Precio inválido")
                p["precio"] = producto.precio
                actualizado = True

            if producto.stock is not None:
                if producto.stock < 0:
                    raise HTTPException(status_code=400, detail="Stock inválido")
                p["stock"] = producto.stock
                actualizado = True
            
            if producto.categoria:
                 p["categoria"] = producto.categoria
                 actualizado = True

            if not actualizado:
                raise HTTPException(status_code=400, detail="No se enviaron datos para actualizar")

            guardar_productos(db_productos)

            return {
                "mensaje": "Producto modificado correctamente",
                "datos": p
            }

    # NOTA: También agregué el retorno 404 que faltaba al final del método
    raise HTTPException(status_code=404, detail="Producto no encontrado")
"""

@router.patch("/v2/productos")
def modificar_producto_v2(producto: ProductoUpdatev2):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            CALL MVG_productos_modificar(%s,%s,%s,%s,%s)
        """, (
            producto.id_producto,
            producto.nombre,
            producto.precio,
            producto.stock,
            producto.categoria
        ))

        conn.commit()

        return {
            "mensaje": "Producto actualizado correctamente"
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        cur.close()
        conn.close()

@router.delete("/v2/productos")
def eliminar_producto_v2(producto: ProductoDeleteV2):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            CALL MVG_productos_eliminar(%s)
        """, (
            producto.id_producto,
        ))

        conn.commit()

        return {
            "mensaje": "Producto eliminado"
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        cur.close()
        conn.close()