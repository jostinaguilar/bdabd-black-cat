# -*- coding: utf-8 -*-
"""
Solución 3 - Población Masiva de MongoDB desde SQL Server (10,532 documentos)
1. Lee las 10,532 líneas reales de pedido desde BDABD_BlackCatDB usando mssql-python.
2. Genera especificaciones técnicas polimórficas realistas según la categoría de cada servicio.
3. Crea la colección EspecificacionesDetalleCotizaciones en MongoDB con validación $jsonSchema.
4. Inserta los 10,532 documentos en lotes y exporta especificaciones_mongodb.jsonl para PySpark.
"""

from datetime import datetime, timezone
from pathlib import Path
import json
import random
import mssql_python
import pymongo


SQL_CONN_STR = (
    "Server=localhost;"
    "Database=BDABD_BlackCatDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB = "BDABD_BlackCatDB"
MONGO_COL = "EspecificacionesDetalleCotizaciones"

QUERY_DETALLES_SQL = """
SELECT
    dc.IdDetalle,
    dc.IdCotizacion,
    p.IdPedido,
    s.IdServicio,
    cat.Nombre AS categoria,
    s.Nombre AS servicio,
    cl.NombreRazonSocial AS cliente,
    dc.Cantidad,
    p.Estado AS estado_pedido,
    p.FechaPedido
FROM dbo.DetalleCotizaciones dc
INNER JOIN dbo.Cotizaciones cot ON dc.IdCotizacion = cot.IdCotizacion
INNER JOIN dbo.Clientes cl ON cot.IdCliente = cl.IdCliente
INNER JOIN dbo.Pedidos p ON cot.IdCotizacion = p.IdCotizacion
INNER JOIN dbo.Servicios s ON dc.IdServicio = s.IdServicio
INNER JOIN dbo.Categorias cat ON s.IdCategoria = cat.IdCategoria
ORDER BY dc.IdDetalle;
"""

SCHEMA_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "id_detalle",
            "id_cotizacion",
            "id_pedido",
            "id_servicio",
            "categoria",
            "servicio",
            "cliente",
            "especificaciones",
            "estado_produccion",
            "fecha_creacion",
        ],
        "properties": {
            "id_detalle": {"bsonType": ["int", "long", "double"]},
            "id_cotizacion": {"bsonType": ["int", "long", "double"]},
            "id_pedido": {"bsonType": ["int", "long", "double"]},
            "id_servicio": {"bsonType": ["int", "long", "double"]},
            "categoria": {
                "enum": [
                    "Impresión Publicitaria",
                    "Producción Audiovisual",
                    "Diseño Gráfico",
                    "Merchandising",
                ]
            },
            "servicio": {"bsonType": "string", "minLength": 3},
            "cliente": {"bsonType": "string", "minLength": 2},
            "especificaciones": {"bsonType": "object", "minProperties": 1},
            "estado_produccion": {
                "enum": [
                    "EN_COLA",
                    "EN_EDICION",
                    "EN_PRODUCCION",
                    "EN_MONTAJE",
                    "APROBADO",
                    "FINALIZADO",
                ]
            },
            "fecha_creacion": {"bsonType": "date"},
        },
    }
}


def generar_especificaciones(categoria: str, cantidad: int) -> dict:
    """Construye un subdocumento polimorfico realista segun la categoria creativa."""
    if categoria == "Impresión Publicitaria":
        ancho = round(random.choice([1.5, 2.0, 3.0, 4.0, 6.0, 8.0]), 2)
        alto = round(random.choice([1.0, 1.5, 2.0, 2.5, 3.5]), 2)
        area = round(ancho * alto * max(1, cantidad), 2)
        req_inst = random.random() < 0.35
        acabados_pool = [
            "Termosellado perimetral",
            "Ojalillos metálicos cada 50 cm",
            "Laminado mate UV",
            "Bolsillos tubulares",
            "Corte troquelado digital",
        ]
        espec = {
            "tipo_material": random.choice(["Lona Frontlight 13oz", "Vinil Arclad UV", "Celtex 5mm", "Couché 150g"]),
            "dimensiones": {"ancho_metros": ancho, "alto_metros": alto, "area_total_m2": area},
            "resolucion_dpi": random.choice([720, 1440, 2400]),
            "acabados": random.sample(acabados_pool, k=random.randint(1, 3)),
            "requiere_instalacion": req_inst,
        }
        if req_inst:
            espec["detalles_instalacion"] = {
                "altura_montaje_metros": round(random.uniform(2.5, 9.0), 1),
                "requiere_andamio": random.random() < 0.55,
            }
        return espec

    if categoria == "Producción Audiovisual":
        return {
            "cantidad_piezas": max(1, cantidad),
            "duracion_segundos": random.choice([30, 60, 120, 180, 300]),
            "resolucion": random.choice(["4K (3840x2160)", "Full HD (1920x1080)"]),
            "fps": random.choice([24, 30, 60]),
            "locucion": {
                "requerida": random.random() < 0.65,
                "idioma": "Español neutro",
            },
            "entregables": random.sample(
                ["Master ProRes 422", "MP4 H.264 optimizado", "Reels 9:16", "Miniatura PNG"],
                k=2,
            ),
        }

    if categoria == "Diseño Gráfico":
        return {
            "iteraciones_incluidas": random.choice([2, 3, 4]),
            "manual_paginas": random.choice([0, 12, 24, 42]),
            "formatos_entrega": random.sample(["AI", "SVG", "PDF CMYK", "EPS", "PNG 300dpi"], k=3),
            "acabados": random.sample(["Paleta Pantone/CMYK", "Mockup 3D", "Troquel a escala 1:1"], k=2),
        }

    # Merchandising
    tallas_total = max(12, cantidad * 12)
    s = int(tallas_total * 0.20)
    m = int(tallas_total * 0.40)
    l = int(tallas_total * 0.25)
    xl = tallas_total - (s + m + l)
    return {
        "material": random.choice(["Algodón Jersey 30/1", "Notex 80g", "Biocuero italiano", "Acero inoxidable"]),
        "tipo_estampado": random.choice(["Serigrafía plastisol", "Bordado 3D", "Grabado láser", "Sublimado full color"]),
        "distribucion_tallas": {"S": s, "M": m, "L": l, "XL": xl},
        "total_unidades": tallas_total,
        "acabados": ["Control de calidad textil", "Empaque individual sellado"],
    }


def mapear_estado_produccion(estado_pedido: str, categoria: str) -> str:
    """Asigna un estado de taller coherente con el estado comercial del pedido."""
    if estado_pedido in ("CERRADO", "COMPLETADO"):
        return "FINALIZADO"
    if estado_pedido == "EN_PROCESO":
        if categoria == "Producción Audiovisual":
            return "EN_EDICION"
        if categoria == "Impresión Publicitaria":
            return random.choice(["EN_PRODUCCION", "EN_MONTAJE"])
        return "EN_PRODUCCION"
    return "EN_COLA"


def main() -> None:
    random.seed(42)
    base_dir = Path(__file__).resolve().parent.parent
    datos_dir = base_dir / "00_datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    jsonl_out = datos_dir / "especificaciones_mongodb.jsonl"

    # 1. Leer los 10,532 detalles reales desde SQL Server
    with mssql_python.connect(SQL_CONN_STR) as sql_conn:
        with sql_conn.cursor() as cur:
            cur.execute(QUERY_DETALLES_SQL)
            filas = cur.fetchall()

    # 2. Construir documentos polimorficos
    docs = []
    for row in filas:
        id_det, id_cot, id_ped, id_serv, cat, serv, cli, cant, est_ped, f_ped = row
        fecha_dt = f_ped if isinstance(f_ped, datetime) else datetime.fromisoformat(str(f_ped))
        fecha_dt = fecha_dt.replace(tzinfo=timezone.utc)

        docs.append({
            "id_detalle": int(id_det),
            "id_cotizacion": int(id_cot),
            "id_pedido": int(id_ped),
            "id_servicio": int(id_serv),
            "categoria": str(cat),
            "servicio": str(serv),
            "cliente": str(cli),
            "especificaciones": generar_especificaciones(str(cat), int(cant)),
            "estado_produccion": mapear_estado_produccion(str(est_ped), str(cat)),
            "fecha_creacion": fecha_dt,
        })

    # 3. Cargar en MongoDB 9.0.4 con $jsonSchema estricto e indices
    client = pymongo.MongoClient(MONGO_URI)
    db = client[MONGO_DB]
    db.drop_collection(MONGO_COL)
    db.create_collection(
        MONGO_COL,
        validator=SCHEMA_VALIDATOR,
        validationLevel="strict",
        validationAction="error",
    )
    col = db[MONGO_COL]

    lote = 1000
    for i in range(0, len(docs), lote):
        col.insert_many(docs[i : i + lote])

    col.create_index("id_detalle", unique=True)
    col.create_index("categoria")
    col.create_index("estado_produccion")

    total_mongo = col.count_documents({})

    # 4. Exportar JSON Lines directo desde MongoDB para consumo en PySpark
    with open(jsonl_out, "w", encoding="utf-8") as f:
        for d in col.find({}, {"_id": 0}):
            d["fecha_creacion"] = d["fecha_creacion"].isoformat()
            f.write(json.dumps(d, ensure_ascii=False) + "\n")

    print("=" * 80)
    print("POBLACION MASIVA MONGODB COMPLETADA")
    print("=" * 80)
    print(f"- Documentos insertados en {MONGO_DB}.{MONGO_COL}: {total_mongo:,}")
    print(f"- Archivo JSONL exportado para PySpark: {jsonl_out}")
    print("=" * 80)


if __name__ == "__main__":
    main()
