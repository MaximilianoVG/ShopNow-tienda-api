import os
import psycopg2


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )
    """
import psycopg2

def get_connection():
    return psycopg2.connect(
        host="postgres",
        database="tienda_dev",
        user="postgres",
        password="1234",
        port="5432"
    )
    Returns:
    """
