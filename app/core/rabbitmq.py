import pika
import time

def get_connection():
    for i in range(10):
        try:
            print(f"Intento {i+1} de conexión a RabbitMQ...")
            
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(host='rabbitmq')
            )
            
            print("Conectado a RabbitMQ")
            return connection

        except pika.exceptions.AMQPConnectionError:
            print("RabbitMQ no disponible, reintentando...")
            time.sleep(3)

    raise Exception("No se pudo conectar a RabbitMQ después de varios intentos")