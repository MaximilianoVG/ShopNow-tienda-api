import json
import time
from datetime import datetime

from app.core.rabbitmq import get_connection

# tus funciones actuales
from app.routers.clientes import leer_clientes
from app.routers.productos import leer_productos, guardar_productos
from app.routers.pedidos import leer_pedidos, guardar_pedidos


def procesar_pedido(ch, method, properties, body):
    try:
        pedido = json.loads(body)

        print("Procesando pedido:", pedido)

        db_pedidos = leer_pedidos()
        db_productos = leer_productos()
        db_clientes = leer_clientes()

        # -------- VALIDAR CLIENTE --------
        cliente_existe = any(
            c["id_cliente"] == pedido["id_cliente"] and c["activo"]
            for c in db_clientes
        )

        if not cliente_existe:
            raise Exception("Cliente no válido")

        total = 0
        productos_procesados = []

        # -------- PROCESAR PRODUCTOS --------
        for item in pedido["productos"]:

            if item["cantidad"] <= 0:
                raise Exception("Cantidad inválida")

            producto = next(
                (p for p in db_productos
                 if p["id_producto"] == item["id_producto"] and p["activo"]),
                None
            )

            if not producto:
                raise Exception(f"Producto {item['id_producto']} no existe")

            if producto["stock"] < item["cantidad"]:
                raise Exception(f"Stock insuficiente para {producto['nombre']}")

            subtotal = producto["precio"] * item["cantidad"]
            total += subtotal

            # descontar stock
            producto["stock"] -= item["cantidad"]

            productos_procesados.append({
                "id_producto": item["id_producto"],
                "cantidad": item["cantidad"],
                "precio_unitario": producto["precio"],
                "subtotal": subtotal
            })

        # -------- CREAR PEDIDO --------
        nuevo_id = max([p["id_pedido"] for p in db_pedidos], default=0) + 1

        nuevo_pedido = {
            "id_pedido": nuevo_id,
            "id_cliente": pedido["id_cliente"],
            "productos": productos_procesados,
            "total": total,
            "fecha_compra": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "activo": True
        }

        db_pedidos.append(nuevo_pedido)

        guardar_pedidos(db_pedidos)
        guardar_productos(db_productos)

        print("Pedido procesado correctamente")

        # confirmar que se procesó
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print("Error procesando pedido:", str(e))

        # devolver a la cola
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

        time.sleep(5)

connection = get_connection()
channel = connection.channel()

channel.queue_declare(queue='cola_pedidos', durable=True)

channel.basic_qos(prefetch_count=1)

channel.basic_consume(
    queue='cola_pedidos',
    on_message_callback=procesar_pedido
)

print("Worker escuchando pedidos...")
channel.start_consuming()