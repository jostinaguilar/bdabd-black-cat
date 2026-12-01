# -*- coding: utf-8 -*-
"""
Solución 3 - Demostración CRUD y Validación $jsonSchema en MongoDB 9.0.4
Ejecuta Create, Read (anidado, arreglos y agregacion), Update y Delete controlado
sobre la coleccion BDABD_BlackCatDB.EspecificacionesDetalleCotizaciones (10,532 docs).
"""

from datetime import datetime, timezone
import pymongo


MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB = "BDABD_BlackCatDB"
MONGO_COL = "EspecificacionesDetalleCotizaciones"


def main() -> None:
    client = pymongo.MongoClient(MONGO_URI)
    col = client[MONGO_DB][MONGO_COL]

    print("=" * 80)
    print("DEMOSTRACION CRUD + $jsonSchema EN MONGODB 9.0.4")
    print("=" * 80)
    print(f"Documentos iniciales en coleccion: {col.count_documents({}):,}")

    # 1. CREATE + prueba negativa de $jsonSchema
    col.delete_one({"id_detalle": 999999})
    doc_test = {
        "id_detalle": 999999,
        "id_cotizacion": 999999,
        "id_pedido": 999999,
        "id_servicio": 1,
        "categoria": "Impresión Publicitaria",
        "servicio": "Banner y Gigantografías en Lona Frontlit (m2)",
        "cliente": "Cliente Prueba CRUD S.A.C.",
        "especificaciones": {
            "tipo_material": "Lona Frontlight 13oz",
            "dimensiones": {"ancho_metros": 5.0, "alto_metros": 2.0, "area_total_m2": 10.0},
            "acabados": ["Termosellado perimetral", "Ojalillos metálicos cada 50 cm"],
            "requiere_instalacion": True,
            "detalles_instalacion": {"altura_montaje_metros": 4.5, "requiere_andamio": True},
        },
        "estado_produccion": "EN_COLA",
        "fecha_creacion": datetime.now(timezone.utc),
    }
    res_ins = col.insert_one(doc_test)
    print(f"\n[CREATE] Documento testigo insertado (_id={res_ins.inserted_id})")

    try:
        col.insert_one({"id_detalle": 999998, "categoria": "Invalida", "especificaciones": {}})
    except pymongo.errors.WriteError as e:
        print(f"[VALIDACION $jsonSchema] Documento invalido rechazado (codigo {e.code})")

    # 2. READ (anidado, arreglos y agregacion)
    con_instalacion = col.count_documents({"especificaciones.requiere_instalacion": True})
    con_ojalillos = col.count_documents({"especificaciones.acabados": "Ojalillos metálicos cada 50 cm"})
    resumen_cat = list(
        col.aggregate([
            {"$group": {"_id": "$categoria", "total_docs": {"$sum": 1}}},
            {"$sort": {"total_docs": -1}},
        ])
    )
    print(f"\n[READ] Requieren instalacion en sitio: {con_instalacion:,}")
    print(f"[READ] Con acabado 'Ojalillos metalicos cada 50 cm': {con_ojalillos:,}")
    print("[READ - Aggregate] Documentos por categoria:")
    for item in resumen_cat:
        print(f"  - {item['_id']}: {item['total_docs']:,}")

    # 3. UPDATE
    res_upd = col.update_one(
        {"id_detalle": 999999},
        {
            "$set": {
                "estado_produccion": "EN_MONTAJE",
                "especificaciones.detalles_instalacion.altura_montaje_metros": 6.0,
            }
        },
    )
    print(f"\n[UPDATE] Documentos modificados: {res_upd.modified_count}")

    # 4. DELETE controlado del documento testigo
    res_del = col.delete_one({"id_detalle": 999999})
    print(f"\n[DELETE] Documento testigo eliminado: {res_del.deleted_count}")
    print(f"Documentos finales en coleccion (intactos): {col.count_documents({}):,}")
    print("=" * 80)


if __name__ == "__main__":
    main()
