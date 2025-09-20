# db.py

# punto 1
import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error
# ____________________________

# punto 2
load_dotenv()
# _________________

# punto 3
def create_connection():
    """Crea y devuelve una conexión a MySQL usando .env"""
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", 3306)),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )
        return conn
    except Error as e:
        raise RuntimeError(f"Error conectando a la DB: {e}")
# __________________________________________________

# punto 4
def _find_schema_file():
    """Busca schema.sql en distintos lugares (robusto para distintos layouts)."""
    base = os.path.dirname(__file__) or "."
    candidates = [
        os.path.join(base, "schema.sql"),
        os.path.join(base, "db", "schema.sql"),
        os.path.join(os.getcwd(), "schema.sql")
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None
# ____________________________________________

# punto 5
def create_tables():
    """Ejecuta schema.sql (si existe)."""
    schema_path = _find_schema_file()
    if not schema_path:
        print("AVISO: schema.sql no encontrado. Coloca el archivo en el proyecto.")
        return

    sql_script = open(schema_path, "r", encoding="utf-8").read()
    # separar por ';' pero mantener bloques grandes
    statements = [s.strip() for s in sql_script.split(";") if s.strip()]
    conn = create_connection()
    try:
        cursor = conn.cursor()
        for stmt in statements:
            try:
                cursor.execute(stmt)
            except Exception as e:
                # algunos comandos (e.g. CREATE USER / GRANT) pueden fallar si no hay permisos,
                # no romperemos todo por eso: informamos y seguimos.
                print(f"SQL SKIPPED (posible privilegios/otro): {e}\nStmt: {stmt[:80]}...")
        conn.commit()
        cursor.close()
    finally:
        conn.close()
# ______________________________________________________________

# punto 6
def fetch_all(table):
    conn = create_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM `{table}`")
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        conn.close()
# ___________________________________________

# punto 7
def fetch_by_id(table, id_name, id_value):
    conn = create_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM `{table}` WHERE `{id_name}` = %s", (id_value,))
        row = cur.fetchone()
        cur.close()
        return row
    finally:
        conn.close()
# __________________________________________________________-

# punto 8
def insert(table, columns, values):
    """Inserta en `table`. columns = lista de nombres de columnas (strings),
       values = tupla/lista de valores."""
    conn = create_connection()
    try:
        cur = conn.cursor()
        cols = ",".join([f"`{c}`" for c in columns])
        placeholders = ",".join(["%s"] * len(values))
        sql = f"INSERT INTO `{table}` ({cols}) VALUES ({placeholders})"
        cur.execute(sql, values)
        conn.commit()
        last_id = cur.lastrowid
        cur.close()
        return last_id
    finally:
        conn.close()
# _____________________________________________

# punto 9
def update(table, columns, values, id_name, id_value):
    """Actualiza columnas en table donde id_name=id_value.
       columns = lista de columnas a actualizar (orden corresponde a values)."""
    conn = create_connection()
    try:
        cur = conn.cursor()
        set_expr = ", ".join([f"`{c}`=%s" for c in columns])
        sql = f"UPDATE `{table}` SET {set_expr} WHERE `{id_name}`=%s"
        cur.execute(sql, (*values, id_value))
        conn.commit()
        cur.close()
    finally:
        conn.close()
# _______________________________________________________


# punto 10
def delete(table, id_name, id_value):
    conn = create_connection()
    try:
        cur = conn.cursor()
        sql = f"DELETE FROM `{table}` WHERE `{id_name}`=%s"
        cur.execute(sql, (id_value,))
        conn.commit()
        cur.close()
    finally:
        conn.close()