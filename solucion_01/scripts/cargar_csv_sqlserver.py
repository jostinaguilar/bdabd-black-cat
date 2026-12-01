# -*- coding: utf-8 -*-
"""
Carga Limpia de Datos Reales desde CSV hacia SQL Server (BDABD_BlackCatDB)
Utiliza el driver oficial mssql-python:
  1. Resetea tablas operacionales conservando tablas maestras (Roles, Usuarios, Categorias, Servicios).
  2. Separa en cuarentena los registros con P1 (dni_ruc nulo) -> 00_datos/rechazos_calidad_p1.csv.
  3. Valida y sanea P2/P3 (descuadres de montos y estados) aplicando las reglas de negocio de Black Cat.
  4. Inserta los 1,252 registros validos en Clientes, Cotizaciones, DetalleCotizaciones, Pedidos,
     Pagos, Recibos, Comprobantes y Tareas coherentes.
"""

from datetime import datetime, timedelta
from pathlib import Path
import mssql_python
import pandas as pd


CONN_STR = (
    "Server=localhost;"
    "Database=BDABD_BlackCatDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def limpiar_tablas_operacionales(cur) -> None:
    """Elimina datos operacionales previos y reinicia los contadores IDENTITY."""
    cur.execute("ALTER TABLE Clientes DISABLE TRIGGER ALL;")
    cur.execute("ALTER TABLE Pedidos DISABLE TRIGGER ALL;")
    cur.execute("ALTER TABLE Pagos DISABLE TRIGGER ALL;")
    cur.execute("ALTER TABLE Tareas DISABLE TRIGGER ALL;")

    tablas = [
        "AuditoriaLogs",
        "Comprobantes",
        "Recibos",
        "Pagos",
        "Tareas",
        "Revisiones",
        "Pedidos",
        "DetalleCotizaciones",
        "Cotizaciones",
        "Clientes",
    ]
    for tabla in tablas:
        cur.execute(f"DELETE FROM {tabla};")
        cur.execute(f"DBCC CHECKIDENT ('{tabla}', RESEED, 0);")


def reactivar_triggers(cur) -> None:
    """Reactiva todos los triggers DML de auditoria e integridad."""
    cur.execute("ALTER TABLE Clientes ENABLE TRIGGER ALL;")
    cur.execute("ALTER TABLE Pedidos ENABLE TRIGGER ALL;")
    cur.execute("ALTER TABLE Pagos ENABLE TRIGGER ALL;")
    cur.execute("ALTER TABLE Tareas ENABLE TRIGGER ALL;")


def cargar_clientes(cur, df_valid: pd.DataFrame) -> dict[str, tuple[int, str]]:
    """Inserta clientes unicos aplicando S1 (8 digitos=PERSONA, 11=EMPRESA)."""
    clientes_unicos = (
        df_valid[["dni_ruc", "cliente"]]
        .drop_duplicates(subset=["dni_ruc"])
        .sort_values("dni_ruc")
        .reset_index(drop=True)
    )

    mapa_clientes: dict[str, tuple[int, str]] = {}
    for idx, row in clientes_unicos.iterrows():
        dni_ruc = str(row["dni_ruc"]).strip()
        nombre = str(row["cliente"]).strip()
        tipo = "PERSONA" if len(dni_ruc) == 8 else "EMPRESA"
        telefono = f"976{100000 + idx:06d}"
        slug = dni_ruc
        correo = f"contacto.{slug}@blackcat-clientes.pe"
        direccion = "Cajamarca, Peru (Migrado de registro 2025)"

        cur.execute(
            """
            INSERT INTO Clientes (TipoCliente, NombreRazonSocial, DniRuc, Telefono, Correo, Direccion)
            OUTPUT INSERTED.IdCliente
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (tipo, nombre, dni_ruc, telefono, correo, direccion),
        )
        id_cliente = int(cur.fetchone()[0])
        mapa_clientes[dni_ruc] = (id_cliente, tipo)

    return mapa_clientes


def obtener_mapa_servicios(cur) -> dict[str, tuple[int, int, float]]:
    """Obtiene IdServicio, IdCategoria y Precio base desde BDABD_BlackCatDB."""
    cur.execute("SELECT IdServicio, IdCategoria, Nombre, CAST(Precio AS FLOAT) FROM Servicios;")
    return {r[2]: (int(r[0]), int(r[1]), float(r[3])) for r in cur.fetchall()}


def responsable_por_categoria(id_cat: int) -> int:
    """Asigna IdUsuario operativo segun categoria del servicio."""
    if id_cat == 2:  # Produccion Audiovisual
        return 3     # Carlos Huaman
    if id_cat == 3:  # Diseno Grafico
        return 2     # Valeria Mendoza
    return 4         # Jorge Quispe (Impresion / Merchandising)


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    csv_pedidos = base_dir / "00_datos" / "data_pedidos_2025.csv"
    csv_rechazos = base_dir / "00_datos" / "rechazos_calidad_p1.csv"

    df = pd.read_csv(csv_pedidos, encoding="utf-8-sig", dtype={"dni_ruc": "string"})
    total_csv = len(df)

    # 1. Separar cuarentena P1 (sin dni_ruc)
    mask_sin_doc = df["dni_ruc"].isna()
    df_rechazos = df[mask_sin_doc].copy()
    df_rechazos["motivo_rechazo"] = df_rechazos["cliente"].apply(
        lambda x: "P1: Cliente anonimo sin nombre ni DNI/RUC"
        if pd.isna(x)
        else "P1: Cliente informal sin DNI/RUC"
    )
    df_rechazos.to_csv(csv_rechazos, index=False, encoding="utf-8-sig")

    df_valid = df[~mask_sin_doc].copy().reset_index(drop=True)

    stats = {
        "total_csv": total_csv,
        "rechazados_p1": len(df_rechazos),
        "validos_ingesta": len(df_valid),
        "cerrados": 0,
        "en_proceso": 0,
        "pendiente_adelanto": 0,
        "p2_excedentes_ajustados": 0,
        "p3_falsos_pagados_reclasificados": 0,
        "total_pagos": 0,
        "total_recibos": 0,
        "total_comprobantes": 0,
        "total_tareas": 0,
    }

    with mssql_python.connect(CONN_STR) as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                limpiar_tablas_operacionales(cur)
                mapa_servicios = obtener_mapa_servicios(cur)
                mapa_clientes = cargar_clientes(cur, df_valid)

                recibo_seq = 0
                comp_seq = 0

                for idx, row in df_valid.iterrows():
                    dni_ruc = str(row["dni_ruc"]).strip()
                    id_cliente, tipo_cliente = mapa_clientes[dni_ruc]

                    serv_nombre = str(row["servicio"]).strip()
                    if serv_nombre not in mapa_servicios:
                        raise ValueError(f"Servicio no encontrado en BD: {serv_nombre}")
                    id_servicio, id_categoria, precio_unit = mapa_servicios[serv_nombre]

                    precio = round(float(row["precio"]), 2)
                    cantidad = max(1, int(round(precio / precio_unit)))
                    if abs(cantidad * precio_unit - precio) > 0.01:
                        cantidad = 1
                        precio_unit = precio

                    fecha_ped = datetime.strptime(str(row["fecha_registro"]), "%Y-%m-%d") + timedelta(hours=10)
                    fecha_cot = fecha_ped - timedelta(days=1)
                    fecha_vig = fecha_cot + timedelta(days=15)  # Supuesto S2

                    # Cotizacion (APROBADA)
                    cur.execute(
                        """
                        INSERT INTO Cotizaciones (IdCliente, IdUsuario, FechaEmision, FechaVigencia, MontoTotal, Estado)
                        OUTPUT INSERTED.IdCotizacion
                        VALUES (?, ?, ?, ?, ?, 'APROBADA');
                        """,
                        (id_cliente, 1, fecha_cot, fecha_vig, precio),
                    )
                    id_cot = int(cur.fetchone()[0])

                    # DetalleCotizacion
                    cur.execute(
                        """
                        INSERT INTO DetalleCotizaciones (IdCotizacion, IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones)
                        OUTPUT INSERTED.IdDetalle
                        VALUES (?, ?, ?, ?, ?, ?);
                        """,
                        (id_cot, id_servicio, cantidad, precio_unit, precio, str(row["detalle"])[:500]),
                    )
                    id_det = int(cur.fetchone()[0])

                    estado_csv = str(row["estado"]).strip()
                    adelanto_csv = round(float(row["monto_adelanto"]), 2)
                    saldo_csv = round(float(row["monto_saldo"]), 2)
                    medio_adelanto = str(row["medio_adelanto"]).strip()
                    medio_saldo = (
                        str(row["medio_saldo"]).strip()
                        if pd.notna(row["medio_saldo"])
                        else medio_adelanto
                    )

                    # Determinar pagos reales y estado sano conforme a reglas de negocio
                    pagos_a_insertar = []
                    adelanto_real = min(adelanto_csv, precio)
                    if adelanto_real < adelanto_csv:
                        stats["p2_excedentes_ajustados"] += 1

                    pagos_a_insertar.append(("ADELANTO", adelanto_real, medio_adelanto, fecha_ped))

                    if estado_csv == "Pagado":
                        suma_csv = adelanto_csv + saldo_csv
                        if suma_csv >= precio - 0.01:
                            if suma_csv > precio + 0.01:
                                stats["p2_excedentes_ajustados"] += 1
                            saldo_real = round(precio - adelanto_real, 2)
                            if saldo_real > 0:
                                pagos_a_insertar.append(("SALDO", saldo_real, medio_saldo, fecha_ped + timedelta(days=2)))
                            estado_bd = "CERRADO"
                            fecha_cierre = fecha_ped + timedelta(days=3)
                            stats["cerrados"] += 1
                        else:
                            # P3: marcado Pagado en Excel pero cobro < precio -> no puede cerrarse
                            stats["p3_falsos_pagados_reclasificados"] += 1
                            if saldo_csv > 0:
                                pagos_a_insertar.append(("SALDO", saldo_csv, medio_saldo, fecha_ped + timedelta(days=2)))
                            total_pagado = sum(p[1] for p in pagos_a_insertar)
                            if total_pagado >= round(precio * 0.50, 2):
                                estado_bd = "EN_PROCESO"
                                stats["en_proceso"] += 1
                            else:
                                estado_bd = "PENDIENTE_ADELANTO"
                                stats["pendiente_adelanto"] += 1
                            fecha_cierre = None
                    else:
                        # En Pendiente del CSV, monto_saldo representa deuda pendiente (no cobrada)
                        if adelanto_real >= round(precio * 0.50, 2):
                            estado_bd = "EN_PROCESO"
                            stats["en_proceso"] += 1
                        else:
                            estado_bd = "PENDIENTE_ADELANTO"
                            stats["pendiente_adelanto"] += 1
                        fecha_cierre = None

                    num_oc = f"OC-2025-{int(row['nro_registro']):05d}" if tipo_cliente == "EMPRESA" else None

                    cur.execute(
                        """
                        INSERT INTO Pedidos (IdCotizacion, FechaPedido, NumeroOrdenCompra, MontoTotal, Estado, FechaCierre)
                        OUTPUT INSERTED.IdPedido
                        VALUES (?, ?, ?, ?, ?, ?);
                        """,
                        (id_cot, fecha_ped, num_oc, precio, estado_bd, fecha_cierre),
                    )
                    id_ped = int(cur.fetchone()[0])

                    # Insertar Pagos + Recibos / Comprobante
                    for tipo_p, monto_p, metodo_p, f_pago in pagos_a_insertar:
                        desc_p = (
                            "Pago inicial de anticipo (migrado CSV 2025)"
                            if tipo_p == "ADELANTO"
                            else "Liquidacion / abono de saldo (migrado CSV 2025)"
                        )
                        cur.execute(
                            """
                            INSERT INTO Pagos (IdPedido, Descripcion, TipoPago, Monto, MetodoPago, FechaPago, Estado)
                            OUTPUT INSERTED.IdPago
                            VALUES (?, ?, ?, ?, ?, ?, 'REGISTRADO');
                            """,
                            (id_ped, desc_p, tipo_p, monto_p, metodo_p, f_pago),
                        )
                        id_pago = int(cur.fetchone()[0])
                        stats["total_pagos"] += 1

                        recibo_seq += 1
                        cur.execute(
                            """
                            INSERT INTO Recibos (IdPago, NumeroRecibo, FechaEmision)
                            VALUES (?, ?, ?);
                            """,
                            (id_pago, f"REC-2025-{recibo_seq:06d}", f_pago),
                        )
                        stats["total_recibos"] += 1

                    # Comprobante tributario (S3) solo para pedidos CERRADO (100% pagados)
                    if estado_bd == "CERRADO":
                        comp_seq += 1
                        tipo_comp = "FACTURA" if tipo_cliente == "EMPRESA" else "BOLETA"
                        serie = "F001" if tipo_cliente == "EMPRESA" else "B001"
                        num_comp = f"{serie}-{comp_seq:08d}"
                        igv = round(precio * (0.18 / 1.18), 2)
                        valor_venta = round(precio - igv, 2)
                        cur.execute(
                            """
                            INSERT INTO Comprobantes (IdPedido, TipoComprobante, NumeroComprobante, FechaEmision, ValorVenta, IGV, MontoTotal)
                            VALUES (?, ?, ?, ?, ?, ?, ?);
                            """,
                            (id_ped, tipo_comp, num_comp, fecha_cierre, valor_venta, igv, precio),
                        )
                        stats["total_comprobantes"] += 1

                    # Tareas operativas coherentes (nunca en PENDIENTE_ADELANTO)
                    if estado_bd in ("CERRADO", "EN_PROCESO"):
                        id_resp = responsable_por_categoria(id_categoria)
                        estado_tar = "COMPLETADA" if estado_bd == "CERRADO" else "EN_CURSO"
                        fecha_asig = fecha_ped + timedelta(hours=2)
                        fecha_ent = fecha_ped + timedelta(days=3)
                        cur.execute(
                            """
                            INSERT INTO Tareas (IdPedido, IdDetalle, IdRevision, IdUsuario, Tipo, Descripcion, FechaAsignacion, FechaEntrega, Estado)
                            VALUES (?, ?, NULL, ?, 'SERVICIO', ?, ?, ?, ?);
                            """,
                            (id_ped, id_det, id_resp, f"Ejecucion de {serv_nombre}"[:500], fecha_asig, fecha_ent, estado_tar),
                        )
                        stats["total_tareas"] += 1

                reactivar_triggers(cur)

            conn.commit()
        except Exception:
            conn.rollback()
            raise

    print("=" * 80)
    print("MIGRACION DE DATASET REAL (CSV 2025) A SQL SERVER - RESUMEN")
    print("=" * 80)
    print(f"- Registros totales en CSV:                     {stats['total_csv']:,}")
    print(f"- Cuarentena P1 (sin DNI/RUC -> rechazos CSV):  {stats['rechazados_p1']:,}")
    print(f"- Pedidos validos cargados a BDABD_BlackCatDB:  {stats['validos_ingesta']:,}")
    print(f"    * CERRADO (100% pagado + comprobante):      {stats['cerrados']:,}")
    print(f"    * EN_PROCESO (>= 50% con saldo pendiente):  {stats['en_proceso']:,}")
    print(f"    * PENDIENTE_ADELANTO (< 50%, sin tareas):   {stats['pendiente_adelanto']:,}")
    print(f"- Saneamiento P2 (sobrepagos ajustados):        {stats['p2_excedentes_ajustados']:,}")
    print(f"- Saneamiento P3 (falsos Pagado reclasif.):     {stats['p3_falsos_pagados_reclasificados']:,}")
    print(f"- Total Pagos registrados:                      {stats['total_pagos']:,}")
    print(f"- Total Recibos registrados:                    {stats['total_recibos']:,}")
    print(f"- Total Comprobantes (Factura/Boleta):          {stats['total_comprobantes']:,}")
    print(f"- Total Tareas operativas creadas:              {stats['total_tareas']:,}")
    print(f"- Archivo de cuarentena generado: {csv_rechazos.relative_to(base_dir)}")
    print("=" * 80)


if __name__ == "__main__":
    main()
