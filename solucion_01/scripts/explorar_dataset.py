# -*- coding: utf-8 -*-
"""
Script de Perfilado y Exploración de Datos con Pandas (Black Cat)
Genera la tabla exacta de diagnóstico de calidad de datos (nulos, porcentajes, tipos)
para la Sección 4 (Gobernanza del Dato) y Sección 7 (Staging / Ingesta) del informe.
"""

from pathlib import Path
import pandas as pd


def construir_diagnostico(serie: pd.Series, col: str, total_filas: int) -> str:
    """Genera el diagnóstico de calidad de una columna calculado directamente desde los datos."""
    nulos = int(serie.isnull().sum())
    pct_nulos = (nulos / total_filas) * 100

    if col == "dni_ruc":
        longitudes = serie.dropna().str.len().value_counts().to_dict()
        detalle_len = ", ".join(f"{k} digitos: {v}" for k, v in sorted(longitudes.items()))
        return f"{pct_nulos:.2f}% sin DNI/RUC ({nulos} reg.); validos [{detalle_len}]"

    if col == "cliente":
        return f"{pct_nulos:.2f}% sin razon social ({nulos} reg. anonimos)" if nulos > 0 else "Completitud al 100%"

    if col == "medio_saldo":
        return f"{pct_nulos:.2f}% nulos ({nulos} reg. sin segundo medio de pago registrado)"

    if col in ("costo", "precio", "monto_adelanto", "monto_saldo"):
        negativos = int((serie < 0).sum())
        min_val = float(serie.min())
        max_val = float(serie.max())
        return f"Numerico valido (min={min_val:.2f}, max={max_val:.2f}, negativos={negativos})"

    if col == "estado":
        conteos = serie.value_counts(dropna=False)
        partes = [f"'{est}': {cnt} ({cnt / total_filas * 100:.2f}%)" for est, cnt in conteos.items()]
        return "Dominio real observado: " + ", ".join(partes)

    if nulos == 0:
        return "Completitud al 100% (Sin valores nulos)"
    return f"{pct_nulos:.2f}% valores nulos ({nulos} reg.)"


def main():
    base_dir = Path(__file__).resolve().parent.parent
    csv_pedidos = base_dir / "00_datos" / "data_pedidos_2025.csv"
    csv_catalogo = base_dir / "00_datos" / "catalogo_servicios.csv"

    print("=" * 80)
    print("ANALISIS EXPLORATORIO Y PERFILADO DE CALIDAD DE DATOS - BLACK CAT")
    print("=" * 80)

    # 1. Cargar datasets preservando dni_ruc como texto para no perder formato
    df_pedidos = pd.read_csv(csv_pedidos, encoding="utf-8-sig", dtype={"dni_ruc": "string"})
    df_catalogo = pd.read_csv(csv_catalogo, encoding="utf-8-sig")

    total_filas = len(df_pedidos)
    print(f"\n1. DATASET OPERATIVO: {csv_pedidos.relative_to(base_dir)}")
    print(f"- Total de filas evaluadas: {total_filas:,}")
    print(f"- Total de columnas: {len(df_pedidos.columns)}")
    print(f"- Rango de fechas: {df_pedidos['fecha_registro'].min()} a {df_pedidos['fecha_registro'].max()}")

    # 2. Generar tabla de diagnostico dinamico por columna
    tabla_diagnostico = []
    for col in df_pedidos.columns:
        nulos = int(df_pedidos[col].isnull().sum())
        pct_nulos = (nulos / total_filas) * 100
        unicos = int(df_pedidos[col].nunique(dropna=True))
        tipo = str(df_pedidos[col].dtype)
        diagnostico = construir_diagnostico(df_pedidos[col], col, total_filas)

        tabla_diagnostico.append({
            "Campo": col,
            "Tipo": tipo,
            "Total": total_filas,
            "Nulos": nulos,
            "% Nulos": f"{pct_nulos:.2f}%",
            "Valores Unicos": unicos,
            "Diagnostico de Calidad": diagnostico,
        })

    df_diag = pd.DataFrame(tabla_diagnostico)

    print("\n" + "=" * 80)
    print("TABLA DE PERFILADO DE DATOS (Calculada dinamicamente):")
    print("=" * 80)
    headers = list(df_diag.columns)
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")
    for _, row in df_diag.iterrows():
        print("| " + " | ".join(str(val) for val in row.values) + " |")

    # 3. Calculo exacto de problemas de calidad (P1, P2, P3) y metricas de negocio
    p1_sin_dni_ruc = int(df_pedidos["dni_ruc"].isnull().sum())
    p1_sin_cliente = int(df_pedidos["cliente"].isnull().sum())

    suma_pagos = df_pedidos["monto_adelanto"] + df_pedidos["monto_saldo"]
    diff_financiera = suma_pagos - df_pedidos["precio"]

    p2_descuadres = int((diff_financiera.abs() > 0.01).sum())

    es_pagado = df_pedidos["estado"] == "Pagado"
    p3_pagados_descuadre = int((es_pagado & (diff_financiera.abs() > 0.01)).sum())
    p3_pagados_faltante = int((es_pagado & (diff_financiera < -0.01)).sum())
    p3_pagados_excedente = int((es_pagado & (diff_financiera > 0.01)).sum())

    pagados_cnt = int(es_pagado.sum())
    pendientes_cnt = int((df_pedidos["estado"] == "Pendiente").sum())

    print("\n" + "=" * 80)
    print("PROBLEMAS DE CALIDAD DETECTADOS (P1, P2, P3) Y METRICAS DE NEGOCIO:")
    print("=" * 80)
    print(f"- P1 | Sin DNI o RUC (dni_ruc nulo): {p1_sin_dni_ruc} registros ({p1_sin_dni_ruc / total_filas * 100:.2f}%)")
    print(f"       Detalle P1: sin razon social (cliente nulo) = {p1_sin_cliente} registros ({p1_sin_cliente / total_filas * 100:.2f}%)")
    print(f"- P2 | Discrepancia total precio vs (adelanto + saldo): {p2_descuadres} registros ({p2_descuadres / total_filas * 100:.2f}%)")
    print(f"- P3 | Pedidos marcados como 'Pagado' con (adelanto + saldo) != precio: {p3_pagados_descuadre} registros ({p3_pagados_descuadre / total_filas * 100:.2f}%)")
    print(f"       Desglose P3: cobro menor al precio = {p3_pagados_faltante} ({p3_pagados_faltante / total_filas * 100:.2f}%); cobro mayor al precio = {p3_pagados_excedente} ({p3_pagados_excedente / total_filas * 100:.2f}%)")
    print(f"- Distribucion de estados: Pagado = {pagados_cnt} ({pagados_cnt / total_filas * 100:.2f}%), Pendiente = {pendientes_cnt} ({pendientes_cnt / total_filas * 100:.2f}%)")
    print(f"- Ticket Promedio por Pedido: S/ {df_pedidos['precio'].mean():.2f}")
    print(f"- Margen Comercial Promedio: {((df_pedidos['precio'] - df_pedidos['costo']) / df_pedidos['precio'] * 100).mean():.2f}%")

    # 4. Catalogo de Servicios
    print("\n" + "=" * 80)
    print(f"2. CATALOGO DE SERVICIOS: {csv_catalogo.relative_to(base_dir)}")
    print(f"- Total de servicios base: {len(df_catalogo)}")
    print(f"- Total de columnas: {len(df_catalogo.columns)}")
    print(f"- Categorias unicas: {df_catalogo['categoria'].nunique()} ({', '.join(df_catalogo['categoria'].unique())})")
    print("=" * 80)


if __name__ == "__main__":
    main()
