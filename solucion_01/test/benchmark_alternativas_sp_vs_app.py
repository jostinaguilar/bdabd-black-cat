# -*- coding: utf-8 -*-
"""
Benchmark Comparativo Real (Seccion 7.2):
  Alternativa Elegida: Logica en Base de Datos (SP uspCrearCotizacionConDetalle + TVP en 1 round-trip)
  Alternativa Descartada: Logica en Capa de Aplicacion (calculo en Python + N round-trips INSERT/COMMIT)

Ejecuta N transacciones reales sobre BDABD_BlackCatDB (limpiando los registros de prueba al final)
y reporta latencia promedio, minima, maxima y percentil 95 medidos en el entorno local.
"""

from datetime import datetime, timedelta
import statistics
import time
import mssql_python


CONN_STR = (
    "Server=localhost;"
    "Database=BDABD_BlackCatDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

ITEMS = [
    (1,  4,   25.00, "Banner Lona Frontlit 4x2m"),
    (17, 1, 1200.00, "Video institucional Full HD"),
    (27, 1,  400.00, "Diseno de logotipo corporativo"),
    (41, 2,  260.00, "Polos publicitarios estampados"),
    (48, 1,  380.00, "Mouse pads ergonomicos"),
]


def medir_sp_tvp(conn, id_cliente: int, id_usuario: int, items: list[tuple], iteraciones: int) -> tuple[list[float], list[int]]:
    """Ejecuta la alternativa elegida: 1 llamada SP con TVP de N servicios."""
    tiempos = []
    ids_creados = []
    vigencia = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d %H:%M:%S")
    values_sql = ",\n    ".join(["(?, ?, ?, 0, ?)"] * len(items))
    tsql = f"""
    SET NOCOUNT ON;
    DECLARE @Items typeDetalleCotizacion;
    INSERT INTO @Items (IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones) VALUES
    {values_sql};

    EXEC uspCrearCotizacionConDetalle
        @IdCliente = ?,
        @IdUsuario = ?,
        @FechaVigencia = ?,
        @Detalles = @Items;
    """
    params = []
    for sid, cant, pu, esp in items:
        params.extend([sid, cant, pu, esp])
    params.extend([id_cliente, id_usuario, vigencia])

    with conn.cursor() as cur:
        for _ in range(iteraciones):
            t0 = time.perf_counter()
            cur.execute(tsql, tuple(params))
            row = cur.fetchone()
            conn.commit()
            tiempos.append((time.perf_counter() - t0) * 1000)
            ids_creados.append(int(row[0]))
    return tiempos, ids_creados


def medir_capa_aplicacion(conn, id_cliente: int, id_usuario: int, items: list[tuple], iteraciones: int) -> tuple[list[float], list[int]]:
    """Simula la alternativa descartada: validacion/calculo en Python y multiples round-trips SQL."""
    tiempos = []
    ids_creados = []
    vigencia = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d %H:%M:%S")

    with conn.cursor() as cur:
        for _ in range(iteraciones):
            t0 = time.perf_counter()
            subtotales = [(sid, cant, pu, round(cant * pu, 2), esp) for sid, cant, pu, esp in items]
            monto_total = round(sum(x[3] for x in subtotales), 2)

            cur.execute(
                """
                INSERT INTO Cotizaciones (IdCliente, IdUsuario, FechaEmision, FechaVigencia, MontoTotal, Estado)
                OUTPUT INSERTED.IdCotizacion
                VALUES (?, ?, SYSDATETIME(), ?, ?, 'BORRADOR');
                """,
                (id_cliente, id_usuario, vigencia, monto_total),
            )
            id_cot = int(cur.fetchone()[0])

            for sid, cant, pu, subt, esp in subtotales:
                cur.execute(
                    """
                    INSERT INTO DetalleCotizaciones (IdCotizacion, IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones)
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (id_cot, sid, cant, pu, subt, esp),
                )

            cur.execute(
                """
                INSERT INTO AuditoriaLogs (TablaAfectada, Operacion, IdRegistro, IdUsuario, FechaEvento)
                VALUES ('Cotizaciones', 'INSERT', ?, ?, SYSDATETIME());
                """,
                (id_cot, id_usuario),
            )
            conn.commit()
            tiempos.append((time.perf_counter() - t0) * 1000)
            ids_creados.append(id_cot)
    return tiempos, ids_creados


def limpiar_pruebas(conn, ids: list[int]) -> None:
    """Elimina las cotizaciones sinteticas del benchmark para mantener limpio el dataset."""
    if not ids:
        return
    placeholders = ",".join("?" for _ in ids)
    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM AuditoriaLogs WHERE TablaAfectada = 'Cotizaciones' AND IdRegistro IN ({placeholders});",
            tuple(ids),
        )
        cur.execute(f"DELETE FROM DetalleCotizaciones WHERE IdCotizacion IN ({placeholders});", tuple(ids))
        cur.execute(f"DELETE FROM Cotizaciones WHERE IdCotizacion IN ({placeholders});", tuple(ids))
    conn.commit()


def resumir(nombre: str, datos: list[float]) -> None:
    ordenados = sorted(datos)
    p95 = ordenados[min(len(ordenados) - 1, int(0.95 * len(ordenados)))]
    print(
        f"- {nombre:<36} | Promedio: {statistics.mean(datos):6.2f} ms | "
        f"p95: {p95:6.2f} ms | Min: {min(datos):6.2f} ms | Max: {max(datos):6.2f} ms | "
        f"Total: {sum(datos):7.2f} ms"
    )


def main() -> None:
    iteraciones = 30
    items_50 = ITEMS * 10
    with mssql_python.connect(CONN_STR) as conn:
        conn.autocommit = False
        with conn.cursor() as cur:
            cur.execute("SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC;")
            id_cliente = int(cur.fetchone()[0])
            cur.execute("SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin';")
            id_usuario = int(cur.fetchone()[0])

        _, warm_ids = medir_sp_tvp(conn, id_cliente, id_usuario, ITEMS, 2)
        limpiar_pruebas(conn, warm_ids)

        print("=" * 100)
        print(f"BENCHMARK REAL SOBRE SQL SERVER 2025 ({iteraciones} transacciones por escenario)")
        print("=" * 100)
        for etiqueta, lote in [("Lote pequeno (5 items)", ITEMS), ("Lote masivo (50 items)", items_50)]:
            t_sp, ids_sp = medir_sp_tvp(conn, id_cliente, id_usuario, lote, iteraciones)
            t_app, ids_app = medir_capa_aplicacion(conn, id_cliente, id_usuario, lote, iteraciones)
            limpiar_pruebas(conn, ids_sp + ids_app)

            mejora_pct = ((statistics.mean(t_app) - statistics.mean(t_sp)) / statistics.mean(t_app)) * 100
            print(f"\n[{etiqueta}]")
            resumir("Logica en BD (SP + TVP, 1 round-trip)", t_sp)
            resumir(f"Logica en App ({len(lote) + 2} round-trips)", t_app)
            print(f"Diferencia promedio con SP + TVP: {mejora_pct:.1f}%")
        print("=" * 100)


if __name__ == "__main__":
    main()
