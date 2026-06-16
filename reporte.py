"""
Reporte Automático de Usuarios
--------------------------------
Consume la API de JSONPlaceholder, guarda usuarios y posts en SQLite,
cruza los datos y genera un reporte en texto con estadísticas.
"""

import sqlite3
import requests
from pathlib import Path
from datetime import datetime

DB = "reporte.db"
ARCHIVO_OUT = Path("reporte_usuarios.txt")

BASE = "https://jsonplaceholder.typicode.com"

# ── Base de datos ─────────────────────────────────────────────────────────────

def crear_tablas(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id       INTEGER PRIMARY KEY,
            nombre   TEXT,
            email    TEXT,
            ciudad   TEXT,
            empresa  TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id       INTEGER PRIMARY KEY,
            userId   INTEGER,
            titulo   TEXT,
            FOREIGN KEY (userId) REFERENCES usuarios(id)
        )
    """)

# ── API ───────────────────────────────────────────────────────────────────────

def obtener_usuarios():
    response = requests.get(f"{BASE}/users", timeout=10)
    response.raise_for_status()
    return response.json()


def obtener_posts():
    response = requests.get(f"{BASE}/posts", timeout=10)
    response.raise_for_status()
    return response.json()

# ── Inserción de datos ────────────────────────────────────────────────────────

def insertar_usuarios(cursor, usuarios):
    for u in usuarios:
        cursor.execute("""
            INSERT OR IGNORE INTO usuarios
            (id, nombre, email, ciudad, empresa)
            VALUES (?, ?, ?, ?, ?)
        """, (
            u["id"],
            u["name"],
            u["email"],
            u["address"]["city"],
            u["company"]["name"]
        ))


def insertar_posts(cursor, posts):
    for p in posts:
        cursor.execute("""
            INSERT OR IGNORE INTO posts
            (id, userId, titulo)
            VALUES (?, ?, ?)
        """, (
            p["id"],
            p["userId"],
            p["title"]
        ))

# ── Consultas SQL ─────────────────────────────────────────────────────────────

def posts_por_usuario(cursor):
    cursor.execute("""
        SELECT u.nombre,
               u.empresa,
               COUNT(p.id) AS total
        FROM usuarios u
        LEFT JOIN posts p
               ON p.userId = u.id
        GROUP BY u.id
        ORDER BY total DESC, u.nombre ASC
    """)

    return cursor.fetchall()


def usuario_mas_activo(cursor):
    cursor.execute("""
        SELECT u.nombre,
               u.email,
               COUNT(p.id) AS total
        FROM usuarios u
        JOIN posts p
             ON p.userId = u.id
        GROUP BY u.id
        ORDER BY total DESC
        LIMIT 1
    """)

    return cursor.fetchone()


def empresa_mas_activa(cursor):
    cursor.execute("""
        SELECT u.empresa,
               COUNT(p.id) AS total
        FROM usuarios u
        JOIN posts p
             ON p.userId = u.id
        GROUP BY u.empresa
        ORDER BY total DESC
        LIMIT 1
    """)

    return cursor.fetchone()

# ── Generación de reporte ─────────────────────────────────────────────────────

def generar_reporte(cursor):

    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")

    ranking = posts_por_usuario(cursor)
    top = usuario_mas_activo(cursor)
    empresa_top = empresa_mas_activa(cursor)

    lineas = [
        "=" * 55,
        f"  REPORTE DE USUARIOS — {ahora}",
        "=" * 55,
        "",
        "RANKING DE PUBLICACIONES POR USUARIO",
        "-" * 55,
        f"{'#':<4} {'Usuario':<22} {'Empresa':<20} {'Posts'}",
        "-" * 55,
    ]

    for i, (nombre, empresa, total) in enumerate(ranking, start=1):
        lineas.append(
            f"{i:<4} {nombre:<22} {empresa:<20} {total}"
        )

    lineas += [
        "",
        "USUARIO MÁS ACTIVO",
        "-" * 55,
        f"  Nombre : {top[0]}",
        f"  Email  : {top[1]}",
        f"  Posts  : {top[2]}",
        "",
        "EMPRESA CON MÁS PUBLICACIONES",
        "-" * 55,
        f"  Empresa : {empresa_top[0]}",
        f"  Posts   : {empresa_top[1]}",
        "",
        "=" * 55,
    ]

    contenido = "\n".join(lineas)

    print(contenido)

    ARCHIVO_OUT.write_text(
        contenido,
        encoding="utf-8"
    )

    print(f"\n✔ Reporte guardado en '{ARCHIVO_OUT}'.")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():

    print("=== Generador de Reporte de Usuarios ===")
    print("Descargando datos...\n")

    conn = None

    try:

        usuarios = obtener_usuarios()
        posts = obtener_posts()

        conn = sqlite3.connect(DB)
        cursor = conn.cursor()

        crear_tablas(cursor)

        insertar_usuarios(cursor, usuarios)
        insertar_posts(cursor, posts)

        conn.commit()

        print(f"✔ {len(usuarios)} usuarios guardados.")
        print(f"✔ {len(posts)} posts guardados.")
        print(
            f"✔ Promedio de posts por usuario: "
            f"{len(posts) / len(usuarios):.1f}\n"
        )

        generar_reporte(cursor)

    except requests.exceptions.RequestException as e:
        print(f"Error al conectar con la API: {e}")

    except sqlite3.Error as e:
        print(f"Error en la base de datos: {e}")

    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    main()