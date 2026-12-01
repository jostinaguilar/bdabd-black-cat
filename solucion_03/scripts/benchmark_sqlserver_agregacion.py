# -*- coding: utf-8 -*-
"""
Solución 3 - Benchmark SQL Server vs. PySpark
1. Exporta las 10,532 lineas consolidadas de BDABD_BlackCatDB a solucion_03/00_datos/ventas_consolidadas_blackcat.csv
   para que PySpark en Google Colab procese exactamente el mismo universo de datos.
2. Ejecuta y cronometra en SQL Server la misma consulta analitica de agregacion por Categoria y Anio
   que ejecuta el notebook PySpark.
"""

from pathlib import Path
import statistics
import time
import mssql_python
import pandas as pd


CONN_STR = (
    "Server=localhost;"
    "Database=BDABD_BlackCatDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

QUERY_EXPORT = """
SELECT
    p.IdPedido,
    YEAR(p.FechaPedido) AS anio,
    MONTH(p.FechaPedido) AS mes,
    CAST(p.FechaPedido AS DATE) AS fecha_pedido,
    p.Estado AS estado_pedido,
    cl.TipoCliente AS tipo_cliente,
    cat.Nombre AS categoria,
    s.IdServicio AS id_servicio,
    s.Nombre AS servicio,
    dc.Cantidad AS cantidad,
    CAST(dc.PrecioUnitario AS FLOAT) AS precio_unitario,
    CAST(dc.Subtotal AS FLOAT) AS monto_venta
FROM dbo.DetalleCotizaciones dc
INNER JOIN dbo.Cotizaciones cot ON dc.IdCotizacion = cot.IdCotizacion
INNER JOIN dbo.Clientes cl ON cot.IdCliente = cl.IdCliente
INNER JOIN dbo.Pedidos p ON cot.IdCotizacion = p.IdCotizacion
INNER JOIN dbo.Servicios s ON dc.IdServicio = s.IdServicio
INNER JOIN dbo.Categorias cat ON s.IdCategoria = cat.IdCategoria;
"""

QUERY_AGREGACION = """
SELECT
    cat.Nombre AS categoria,
    YEAR(p.FechaPedido) AS anio,
    COUNT(*) AS total_items,
    SUM(dc.Cantidad) AS unidades,
    SUM(dc.Subtotal) AS ingresos_totales,
    AVG(dc.Subtotal) AS ticket_promedio_item
FROM dbo.DetalleCotizaciones dc
INNER JOIN dbo.Cotizaciones cot ON dc.IdCotizacion = cot.IdCotizacion
INNER JOIN dbo.Pedidos p ON cot.IdCotizacion = p.IdCotizacion
INNER JOIN dbo.Servicios s ON dc.IdServicio = s.IdServicio
INNER JOIN dbo.Categorias cat ON s.IdCategoria = cat.IdCategoria
WHERE p.Estado <> 'CANCELADO'
GROUP BY cat.Nombre, YEAR(p.FechaPedido)
ORDER BY anio, ingresos_totales DESC;
"""


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    datos_dir = base_dir / "00_datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    csv_out = datos_dir / "ventas_consolidadas_blackcat.csv"

    catalogo_csv = base_dir.parent / "solucion_01" / "00_datos" / "catalogo_servicios.csv"
    df_cat = pd.read_csv(catalogo_csv, encoding="utf-8-sig")[["id_servicio", "costo_estimado"]]

    with mssql_python.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            # 1. Exportar universo consolidado para PySpark
            cur.execute(QUERY_EXPORT)
            cols = [c[0] for c in cur.description]
            rows = [tuple(r) for r in cur.fetchall()]
            df_exp = pd.DataFrame(rows, columns=cols).merge(df_cat, on="id_servicio", how="left")
            df_exp["costo_total"] = (df_exp["cantidad"] * df_exp["costo_estimado"]).round(2)
            df_exp["utilidad_bruta"] = (df_exp["monto_venta"] - df_exp["costo_total"]).round(2)
            df_exp.to_csv(csv_out, index=False, encoding="utf-8-sig")

            # 2. Medir la consulta de agregacion en SQL Server (10 repeticiones tras warm-up)
            cur.execute(QUERY_AGREGACION)
            resultado = cur.fetchall()

            tiempos_ms = []
            for _ in range(10):
                t0 = time.perf_counter()
                cur.execute(QUERY_AGREGACION)
                _ = cur.fetchall()
                tiempos_ms.append((time.perf_counter() - t0) * 1000)

    print("=" * 85)
    print(f"EXPORTACION Y BENCHMARK SQL SERVER (Universo: {len(df_exp):,} filas)")
    print("=" * 85)
    print(f"- Archivo exportado para Colab/PySpark: {csv_out}")
    print(f"- Latencia SQL Server (promedio 10 ejecuciones): {statistics.mean(tiempos_ms):.2f} ms")
    print(f"- Latencia minima / maxima: {min(tiempos_ms):.2f} ms / {max(tiempos_ms):.2f} ms")
    print("\nResultados de agregacion (Categoria x Anio):")
    print(f"{'Categoria':<26} | {'Anio':<4} | {'Items':>6} | {'Unidades':>8} | {'Ingresos (S/)':>14} | {'Prom. Item':>10}")
    print("-" * 85)
    for r in resultado:
        print(f"{r[0]:<26} | {r[1]:<4} | {r[2]:>6,} | {r[3]:>8,} | {float(r[4]):>14,.2f} | {float(r[5]):>10,.2f}")
    print("=" * 85)


if __name__ == "__main__":
    main()
