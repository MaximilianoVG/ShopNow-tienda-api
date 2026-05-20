from fastapi import APIRouter, HTTPException,Depends,Request
from pydantic import BaseModel, Field
from typing import Optional
from app.core.security import validar_token
import csv
import os
import re

router = APIRouter(
    tags=["Clientes"],
    dependencies=[Depends(validar_token)]
)

ARCH_CLIENTES = "data/clientes.csv"
ARCH_PEDIDOS = "data/pedidos.csv"

# -------- CREAR ARCHIVO SI NO EXISTE --------
def inicializar_archivo():
    if not os.path.exists(ARCH_CLIENTES):
        with open(ARCH_CLIENTES, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id_cliente","nombre","correo","telefono","direccion","fecha_registro","activo"])

# -------- LEER CSV --------
def leer_clientes():
    inicializar_archivo()
    clientes = []

    with open(ARCH_CLIENTES, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["id_cliente"] = int(row["id_cliente"])
            row["activo"] = row["activo"] == "True"
            row["fecha_registro"] = row.get("fecha_registro") or "2024-01-01" #  asegurar fecha_registro
            clientes.append(row)

    return clientes

# -------- LEER PEDIDOS --------
def leer_pedidos():
    pedidos = []

    if not os.path.exists(ARCH_PEDIDOS):
        return pedidos

    with open(ARCH_PEDIDOS, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["id_cliente"] = int(row["id_cliente"])
            pedidos.append(row)

    return pedidos

# -------- GUARDAR CSV --------
def guardar_clientes(clientes):
    with open(ARCH_CLIENTES, mode="w", newline="", encoding="utf-8") as f:
        campos = ["id_cliente","nombre","correo","telefono","direccion","fecha_registro","activo"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(clientes)

# -------- MODELOS --------
class ClienteCreateV2(BaseModel):
    nombre: str = Field(..., example="Juan Pérez López")
    correo: str = Field(..., example="juan@email.com")
    telefono: str = Field(..., example="4421234567")
    direccion: str = Field(..., example="Querétaro")
    fecha_registro: Optional[str] = Field(None, example="2024-01-01")

    class Config:
        json_schema_extra = {
            "example": {
                "nombre": "Juan Pérez López",
                "correo": "juan@email.com",
                "telefono": "4421234567",
                "direccion": "Querétaro",
                "fecha_registro": "2024-01-01"
            }
        }

class ClienteUpdateV2(BaseModel):
    id_cliente: int = Field(..., example=1)
    nombre: Optional[str] = Field(None, example="Juan Pérez López")
    correo: Optional[str] = Field(None, example="juan@email.com")
    telefono: Optional[str] = Field(None, example="4421234567")
    direccion: Optional[str] = Field(None, example="Querétaro")
    fecha_registro: Optional[str] = Field(None, example="2024-01-01")

class ClienteDeleteV2(BaseModel):
    id_cliente: int = Field(..., example=1)

class ClienteCreate(BaseModel):
    nombre: str
    correo: str
    telefono: Optional[str] = ""
    direccion: Optional[str] = ""

class ClienteUpdate(BaseModel):
    id_cliente: int
    nombre: Optional[str] = None
    correo: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None

class ClienteDelete(BaseModel):
    id_cliente: int

# -------- VALIDAR CORREO --------
def es_correo_valido(correo):
    return re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', correo) is not None


# ======================================================
# RUTAS
# ======================================================

# -------- OBTENER CLIENTES --------
@router.get("/v1/clientes")
def obtener_clientes_v1():
    db_clientes = leer_clientes()
    return [c for c in db_clientes if c["activo"]]

#---------- OBTENER CLIENTE v2 --------
@router.get("/v2/clientes", response_model=dict)
def obtener_clientes_v2():
    db_clientes = leer_clientes()
    db_pedidos = leer_pedidos()

    clientes_v2 = []

    for c in db_clientes:
        if c["activo"]:
            nuevo = c.copy()

            #  asegurar fecha_registro
            nuevo["fecha_registro"] = nuevo.get("fecha_registro", "2024-01-01")

            #  contar pedidos
            total_compras = 0
            for p in db_pedidos:
                if p["id_cliente"] == c["id_cliente"]:
                    total_compras += 1

            nuevo["total_compras"] = total_compras

            clientes_v2.append(nuevo)

    return {
        "total_clientes": len(clientes_v2),
        "clientes": clientes_v2
    }

# -------- CREAR CLIENTE --------
@router.post("/v1/clientes", status_code=201)
def crear_cliente_v1(cliente: ClienteCreate):
    db_clientes = leer_clientes()

    if len(cliente.nombre) < 3 or not es_correo_valido(cliente.correo):
        raise HTTPException(status_code=400, detail="Formato de nombre o correo inválido")

    for c in db_clientes:
        if c["activo"] and c["correo"].lower() == cliente.correo.lower():
            raise HTTPException(status_code=400, detail="El correo ya está registrado")

    nuevo_id = max([c["id_cliente"] for c in db_clientes], default=0) + 1

    nuevo_cliente = {
        "id_cliente": nuevo_id,
        "nombre": cliente.nombre,
        "correo": cliente.correo,
        "telefono": cliente.telefono,
        "direccion": cliente.direccion,
        "fecha_registro": "2024-01-01",  #  valor por defecto
        "activo": True
    }

    db_clientes.append(nuevo_cliente)
    guardar_clientes(db_clientes)

    return {"mensaje": "Cliente registrado", "datos": nuevo_cliente}

# --------- CREAR CLIENTE V2 --------
@router.post("/v2/clientes", status_code=201)
def crear_cliente_v2(cliente: ClienteCreateV2):
    db_clientes = leer_clientes()

    #  validaciones más estrictas
    if not cliente.telefono.isdigit() or len(cliente.telefono) < 7:
        raise HTTPException(status_code=400, detail="Teléfono inválido")

    if len(cliente.nombre) < 5:
        raise HTTPException(status_code=400, detail="El nombre debe tener al menos 5 caracteres")

    if not es_correo_valido(cliente.correo):
        raise HTTPException(status_code=400, detail="Correo inválido")

    for c in db_clientes:
        if c["activo"] and c["correo"].lower() == cliente.correo.lower():
            raise HTTPException(status_code=400, detail="El correo ya está registrado")

    nuevo_id = max([c["id_cliente"] for c in db_clientes], default=0) + 1

    nuevo_cliente = {
        "id_cliente": nuevo_id,
        "nombre": cliente.nombre,
        "correo": cliente.correo,
        "telefono": cliente.telefono,
        "direccion": cliente.direccion,
        "fecha_registro": cliente.fecha_registro or "2024-01-01",  #  nuevo campo
        "activo": True
    }

    db_clientes.append(nuevo_cliente)
    guardar_clientes(db_clientes)

    return {
        "mensaje": "Cliente registrado correctamente",
        "cliente": nuevo_cliente
    }

# -------- MODIFICAR CLIENTE --------
@router.patch("/v1/clientes")
def modificar_cliente_v1(cliente: ClienteUpdate):
    db_clientes = leer_clientes()

    for c in db_clientes:
        if c["id_cliente"] == cliente.id_cliente and c["activo"]:

            if cliente.nombre:
                c["nombre"] = cliente.nombre

            if cliente.telefono:
                c["telefono"] = cliente.telefono

            if cliente.direccion:
                c["direccion"] = cliente.direccion

            if cliente.correo:
                if not es_correo_valido(cliente.correo):
                    raise HTTPException(status_code=400, detail="Correo inválido")

                for otro in db_clientes:
                    if otro["id_cliente"] != c["id_cliente"] and otro["activo"] and otro["correo"].lower() == cliente.correo.lower():
                        raise HTTPException(status_code=400, detail="Correo en uso")

                c["correo"] = cliente.correo

            guardar_clientes(db_clientes)

            return {"mensaje": "Cliente modificado", "datos": c}

    raise HTTPException(status_code=404, detail="Cliente no encontrado")

#--------- MODIFICAR CLIENTE V2 --------
@router.patch("/v2/clientes", response_model=dict)
def modificar_cliente_v2(cliente: ClienteUpdateV2):
    db_clientes = leer_clientes()

    for c in db_clientes:
        if c["id_cliente"] == cliente.id_cliente and c["activo"]:

            actualizado = False  #  control de cambios

            if cliente.nombre:
                if len(cliente.nombre) < 5:
                    raise HTTPException(status_code=400, detail="Nombre muy corto")
                c["nombre"] = cliente.nombre
                actualizado = True

            if cliente.telefono:
                c["telefono"] = cliente.telefono
                actualizado = True

            if cliente.direccion:
                c["direccion"] = cliente.direccion
                actualizado = True

            if cliente.correo:
                if not es_correo_valido(cliente.correo):
                    raise HTTPException(status_code=400, detail="Correo inválido")

                for otro in db_clientes:
                    if otro["id_cliente"] != c["id_cliente"] and otro["activo"] and otro["correo"].lower() == cliente.correo.lower():
                        raise HTTPException(status_code=400, detail="Correo en uso")

                c["correo"] = cliente.correo
                actualizado = True

            if not actualizado:
                raise HTTPException(status_code=400, detail="No se enviaron datos para actualizar")

            guardar_clientes(db_clientes)

            return {
                "mensaje": "Cliente actualizado correctamente",
                "cliente": c
            }

    raise HTTPException(status_code=404, detail="Cliente no encontrado")

# -------- ELIMINAR CLIENTE --------
@router.delete("/v1/clientes")
def eliminar_cliente_v1(cliente: ClienteDelete):
    db_clientes = leer_clientes()

    for c in db_clientes:
        if c["id_cliente"] == cliente.id_cliente and c["activo"]:
            c["activo"] = False
            guardar_clientes(db_clientes)

            return {"mensaje": "Cliente deshabilitado exitosamente"}

    raise HTTPException(status_code=404, detail="Cliente no encontrado")

#--------- ELIMINAR CLIENTE V2 --------
@router.delete("/v2/clientes", response_model=dict)
def eliminar_cliente_v2(cliente: ClienteDeleteV2):
    db_clientes = leer_clientes()

    for c in db_clientes:
        if c["id_cliente"] == cliente.id_cliente:

            if not c["activo"]:
                raise HTTPException(status_code=400, detail="El cliente ya está inactivo")

            c["activo"] = False
            guardar_clientes(db_clientes)

            return {
                "mensaje": "Cliente eliminado (deshabilitado)",
                "cliente": c
            }

    raise HTTPException(status_code=404, detail="Cliente no encontrado")