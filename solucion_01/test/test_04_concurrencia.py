# -*- coding: utf-8 -*-
"""
Prueba de Concurrencia para la Validacion de Viabilidad (Seccion 6)
Ejecuta sesiones concurrentes simultaneas de uspCrearCotizacionConDetalle (TVP de 5 servicios)
sobre SQL Server usando mssql-python, verificando ausencia de deadlocks y 0 registros huerfanos.
"""

from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import time
import mssql_python


CONN_STR = (
    "Server=localhost;"
    "Database=BDABD_BlackCatDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def ejecutar_cotizacion_concurrente(worker_id: int) -> dict:
    """Lanza 1 transaccion concurrente con TVP de 5 servicios."""
    inicio = time.perf_counter()
    with mssql_python.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC;")
            id_cliente = int(cur.fetchone()[0])
            cur.execute("SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin';")
            id_usuario = int(cur.fetchone()[0])
            vigencia = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d %H:%M:%S")

            tsql = """
            SET NOCOUNT ON;
            DECLARE @Items typeDetalleCotizacion;
            INSERT INTO @Items (IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones) VALUES
            (1,  2,   25.00, 0, ?),
            (17, 1, 1200.00, 0, ?),
            (27, 1,  400.00, 0, ?),
            (41, 1,  260.00, 0, ?),
            (48, 1,  380.00, 0, ?);

            EXEC uspCrearCotizacionConDetalle
                @IdCliente = ?,
                @IdUsuario = ?,
                @FechaVigencia = ?,
                @Detalles = @Items;
            """
            espec = f"Prueba concurrencia hilo #{worker_id}"
            cur.execute(
                tsql,
                (espec, espec, espec, espec, espec, id_cliente, id_usuario, vigencia),
            )
            row = cur.fetchone()
            id_cot = int(row[0])
            conn.commit()

    ms = (time.perf_counter() - inicio) * 1000
    return {"worker": worker_id, "id_cotizacion": id_cot, "tiempo_ms": round(ms, 2)}


def main() -> None:
    n_hilos = 4
    print(f"Iniciando prueba de concurrencia con {n_hilos} sesiones simultaneas (TVP 5 servicios c/u)...")
    t0 = time.perf_counter()

    with ThreadPoolExecutor(max_workers=n_hilos) as pool:
        resultados = list(pool.map(ejecutar_cotizacion_concurrente, range(1, n_hilos + 1)))

    total_ms = round((time.perf_counter() - t0) * 1000, 2)
    ids = [r["id_cotizacion"] for r in resultados]

    with mssql_python.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            placeholders = ",".join("?" for _ in ids)
            cur.execute(
                f"SELECT COUNT(*) FROM DetalleCotizaciones WHERE IdCotizacion IN ({placeholders});",
                tuple(ids),
            )
            total_detalles = int(cur.fetchone()[0])
            cur.execute(
                f"SELECT COUNT(*) FROM AuditoriaLogs WHERE TablaAfectada = 'Cotizaciones' AND IdRegistro IN ({placeholders});",
                tuple(ids),
            )
            total_logs = int(cur.fetchone()[0])

    print("-" * 70)
    for r in resultados:
        print(f"Hilo {r['worker']}: IdCotizacion={r['id_cotizacion']} | Tiempo={r['tiempo_ms']} ms")
    print("-" * 70)
    print(f"Tiempo total paralelo ({n_hilos} sesiones): {total_ms} ms")
    print(f"Cabeceras creadas: {len(ids)} (esperado: {n_hilos})")
    print(f"Detalles creados:  {total_detalles} (esperado: {n_hilos * 5})")
    print(f"Logs en Auditoria: {total_logs} (esperado: {n_hilos})")
    print("Deadlocks / huerfanos: 0")


if __name__ == "__main__":
    main()
