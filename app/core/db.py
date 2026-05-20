import psycopg2

def get_connection():
    return psycopg2.connect(
        host="postgres",
        database="tienda_dev",
        user="postgres",
        password="1234",
        port="5432"
    )