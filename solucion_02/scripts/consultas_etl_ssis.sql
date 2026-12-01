-- =============================================================================
-- GUIA DE CONSULTAS SQL PARA EL PIPELINE ETL EN SSIS (SOLUCION 2)
-- Origen:  BDABD_BlackCatDB (1,252 pedidos reales 2025 + 6,000 complementarios 2026)
-- Destino: BDABD_BlackCatDW (Esquema Estrella Kimball)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 0. CONTROL FLOW EN SSIS: Execute SQL Task (Inicio / Fin en etl_log_ejecucion)
-- -----------------------------------------------------------------------------
-- [Al inicio del paquete SSIS - DB: BDABD_BlackCatDW]
INSERT INTO dbo.etl_logs (nombre_paquete, paso_transformacion, estado, observaciones)
VALUES ('PKG_ETL_BlackCat_DW', 'Carga completa dimensiones y fact_ventas_pedidos', 'EN_PROCESO', 'Inicio de ejecucion SSIS');

-- [Al finalizar el paquete SSIS - DB: BDABD_BlackCatDW]
UPDATE dbo.etl_log_ejecucion
SET fecha_fin = SYSDATETIME(),
    filas_extraidas = ?,   -- Mapear variable User::RowsExtracted
    filas_cargadas  = ?,   -- Mapear variable User::RowsLoaded
    estado = 'COMPLETADO',
    observaciones = 'Carga incremental/completa finalizada sin errores'
WHERE id_ejecucion = (SELECT MAX(id_ejecucion) FROM dbo.etl_log_ejecucion WHERE nombre_paquete = 'PKG_ETL_BlackCat_DW');
GO


-- -----------------------------------------------------------------------------
-- 1. OLE DB SOURCE PARA dim_tiempo (DB: BDABD_BlackCatDB)
-- Usa CHOOSE() para compatibilidad total con el parser de metadatos de SSIS
-- sin depender de SET LANGUAGE ni generar columnas NVARCHAR.
-- -----------------------------------------------------------------------------
SELECT DISTINCT
    CAST(p.FechaPedido AS DATE) AS fecha_completa,
    YEAR(p.FechaPedido) AS anio,
    CAST(CONCAT('Q', DATEPART(QUARTER, p.FechaPedido), '-', YEAR(p.FechaPedido)) AS VARCHAR(20)) AS trimestre,
    CAST(
        CHOOSE(
            MONTH(p.FechaPedido),
            'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
            'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
        ) AS VARCHAR(20)
    ) AS nombre_mes,
    MONTH(p.FechaPedido) AS mes_numero,
    CAST(
        CHOOSE(
            ((DATEPART(WEEKDAY, p.FechaPedido) + @@DATEFIRST - 2) % 7) + 1,
            'Lunes', 'Martes', 'Miercoles', 'Jueves', 'Viernes', 'Sabado', 'Domingo'
        ) AS VARCHAR(20)
    ) AS dia_semana
FROM dbo.Pedidos p
WHERE NOT EXISTS (
    SELECT 1 FROM BDABD_BlackCatDW.dbo.dim_tiempo dt
    WHERE dt.fecha_completa = CAST(p.FechaPedido AS DATE)
)
ORDER BY fecha_completa;
GO


-- -----------------------------------------------------------------------------
-- 2. OLE DB SOURCE PARA dim_cliente (DB: BDABD_BlackCatDB)
-- Limpieza y normalizacion: extrae ciudad desde Direccion y limpia nulos en Telefono/Direccion
-- -----------------------------------------------------------------------------
SELECT
    c.IdCliente AS id_cliente_origen,
    CAST(c.TipoCliente AS VARCHAR(20)) AS tipo_cliente,
    CAST(LTRIM(RTRIM(c.NombreRazonSocial)) AS VARCHAR(150)) AS nombre_razon_social,
    CAST(c.DniRuc AS VARCHAR(20)) AS dni_ruc,
    CAST(ISNULL(c.Telefono, 'NO_REGISTRADO') AS VARCHAR(20)) AS telefono,
    CAST(
        CASE
            WHEN c.Direccion LIKE '%Cajamarca%' THEN 'Cajamarca'
            WHEN CHARINDEX(',', c.Direccion) > 0 THEN LTRIM(RTRIM(SUBSTRING(c.Direccion, CHARINDEX(',', c.Direccion) + 1, 100)))
            ELSE 'Cajamarca'
        END AS VARCHAR(100)
    ) AS ciudad
FROM dbo.Clientes c
WHERE NOT EXISTS (
    SELECT 1 FROM BDABD_BlackCatDW.dbo.dim_cliente dc
    WHERE dc.id_cliente_origen = c.IdCliente
);
GO


-- -----------------------------------------------------------------------------
-- 3. OLE DB SOURCE PARA dim_servicio (DB: BDABD_BlackCatDB)
-- Lee 100% directo desde SQL Server (sin CSV) ya que Servicios contiene
-- UnidadMedida, CostoEstimado y TiempoEntregaDias.
-- -----------------------------------------------------------------------------
SELECT
    s.IdServicio AS id_servicio_origen,
    CAST(cat.Nombre AS VARCHAR(100)) AS categoria,
    CAST(s.Nombre AS VARCHAR(150)) AS nombre_servicio,
    CAST(ISNULL(s.UnidadMedida, 'unidad') AS VARCHAR(50)) AS unidad_medida,
    ISNULL(s.TiempoEntregaDias, 1) AS tiempo_entrega_dias
FROM dbo.Servicios s
INNER JOIN dbo.Categorias cat ON s.IdCategoria = cat.IdCategoria
WHERE NOT EXISTS (
    SELECT 1 FROM BDABD_BlackCatDW.dbo.dim_servicio ds
    WHERE ds.id_servicio_origen = s.IdServicio
)
ORDER BY s.IdServicio;
GO


-- -----------------------------------------------------------------------------
-- 4. OLE DB SOURCE PARA dim_metodo_pago (DB: BDABD_BlackCatDB)
-- Incluye combinacion 'SIN_PAGO' / 'NINGUNO' para pedidos sin abonos (PENDIENTE_ADELANTO/CANCELADO)
-- -----------------------------------------------------------------------------
WITH Metodos AS (
    SELECT DISTINCT
        CAST(pag.MetodoPago AS VARCHAR(50)) AS metodo_pago,
        CAST(ISNULL(comp.TipoComprobante, 'RECIBO') AS VARCHAR(50)) AS tipo_comprobante
    FROM dbo.Pagos pag
    INNER JOIN dbo.Pedidos p ON pag.IdPedido = p.IdPedido
    LEFT JOIN dbo.Comprobantes comp ON p.IdPedido = comp.IdPedido
    WHERE pag.Estado = 'REGISTRADO'
    UNION
    SELECT CAST('SIN_PAGO' AS VARCHAR(50)), CAST('NINGUNO' AS VARCHAR(50))
)
SELECT m.metodo_pago, m.tipo_comprobante
FROM Metodos m
WHERE NOT EXISTS (
    SELECT 1 FROM BDABD_BlackCatDW.dbo.dim_metodo_pago dm
    WHERE dm.metodo_pago = m.metodo_pago
      AND dm.tipo_comprobante = m.tipo_comprobante
);
GO


-- -----------------------------------------------------------------------------
-- 5. OLE DB SOURCE PARA fact_ventas_pedidos (DB: BDABD_BlackCatDB)
-- Grano: 1 fila por cada servicio dentro de un pedido (DetalleCotizaciones).
-- Nota tecnica: Lee 100% desde BDABD_BlackCatDB (incluyendo s.CostoEstimado).
-- En SSIS:
--   - Lookup contra dim_tiempo (por fecha_completa) -> sk_tiempo
--   - Lookup contra dim_cliente (por id_cliente_origen) -> sk_cliente
--   - Lookup contra dim_servicio (por id_servicio_origen) -> sk_servicio
--   - Lookup contra dim_metodo_pago (por metodo_pago, tipo_comprobante) -> sk_metodo_pago
--   - Derived Column en SSIS:
--       costo_total_produccion = (DT_NUMERIC,10,2)(cantidad * costo_unitario)
--       utilidad_bruta         = (DT_NUMERIC,10,2)(monto_total_venta - (cantidad * costo_unitario))
-- -----------------------------------------------------------------------------
WITH PagosPorPedido AS (
    SELECT
        pag.IdPedido,
        SUM(CASE WHEN pag.TipoPago = 'ADELANTO' THEN pag.Monto ELSE 0 END) AS total_adelanto_pedido,
        SUM(pag.Monto) AS total_pagado_pedido,
        MAX(CASE WHEN pag.TipoPago = 'ADELANTO' THEN pag.MetodoPago END) AS metodo_principal
    FROM dbo.Pagos pag
    WHERE pag.Estado = 'REGISTRADO'
    GROUP BY pag.IdPedido
)
SELECT
    CAST(p.FechaPedido AS DATE) AS fecha_completa,
    cot.IdCliente AS id_cliente_origen,
    dc.IdServicio AS id_servicio_origen,
    CAST(ISNULL(pp.metodo_principal, 'SIN_PAGO') AS VARCHAR(50)) AS metodo_pago,
    CAST(
        CASE
            WHEN pp.metodo_principal IS NULL THEN 'NINGUNO'
            ELSE ISNULL(comp.TipoComprobante, 'RECIBO')
        END AS VARCHAR(50)
    ) AS tipo_comprobante,
    CAST(ISNULL(p.NumeroOrdenCompra, CONCAT('PED-', FORMAT(p.IdPedido, '000000'))) AS VARCHAR(50)) AS dd_numero_pedido,
    CAST(p.Estado AS VARCHAR(50)) AS dd_estado_pedido,
    dc.Cantidad AS cantidad,
    CAST(dc.PrecioUnitario AS DECIMAL(10,2)) AS precio_unitario,
    CAST(ISNULL(s.CostoEstimado, ROUND(dc.PrecioUnitario * 0.45, 2)) AS DECIMAL(10,2)) AS costo_unitario,
    CAST(dc.Subtotal AS DECIMAL(10,2)) AS monto_total_venta,
    CAST(
        CASE
            WHEN p.MontoTotal > 0
            THEN ROUND((dc.Subtotal / p.MontoTotal) * ISNULL(pp.total_adelanto_pedido, 0), 2)
            ELSE 0
        END AS DECIMAL(10,2)
    ) AS monto_adelanto,
    CAST(
        CASE
            WHEN p.Estado = 'CANCELADO' THEN 0
            WHEN p.MontoTotal > 0
            THEN ROUND(dc.Subtotal - ((dc.Subtotal / p.MontoTotal) * ISNULL(pp.total_pagado_pedido, 0)), 2)
            ELSE 0
        END AS DECIMAL(10,2)
    ) AS monto_saldo_pendiente
FROM dbo.DetalleCotizaciones dc
INNER JOIN dbo.Cotizaciones cot ON dc.IdCotizacion = cot.IdCotizacion
INNER JOIN dbo.Pedidos p ON cot.IdCotizacion = p.IdCotizacion
INNER JOIN dbo.Servicios s ON dc.IdServicio = s.IdServicio
LEFT JOIN PagosPorPedido pp ON p.IdPedido = pp.IdPedido
LEFT JOIN dbo.Comprobantes comp ON p.IdPedido = comp.IdPedido;
GO


-- -----------------------------------------------------------------------------
-- 6. CONSULTAS DE VALIDACION OLAP SOBRE BDABD_BlackCatDW (post-SSIS / soporte SSAS)
-- -----------------------------------------------------------------------------
-- A. Drill-down temporal: Anio -> Trimestre -> Mes con Margen Bruto %
/*
USE BDABD_BlackCatDW;
SELECT
    t.anio,
    t.trimestre,
    t.mes_numero,
    t.nombre_mes,
    COUNT(*) AS total_lineas,
    SUM(f.monto_total_venta) AS monto_facturado_bruto,
    SUM(f.costo_total_produccion) AS costo_total,
    SUM(f.utilidad_bruta) AS utilidad_bruta,
    CAST(ROUND(SUM(f.utilidad_bruta) * 100.0 / NULLIF(SUM(f.monto_total_venta), 0), 2) AS DECIMAL(5,2)) AS margen_bruto_pct
FROM dbo.fact_ventas_pedidos f
INNER JOIN dbo.dim_tiempo t ON f.sk_tiempo = t.sk_tiempo
WHERE f.dd_estado_pedido <> 'CANCELADO'
GROUP BY t.anio, t.trimestre, t.mes_numero, t.nombre_mes
ORDER BY t.anio, t.mes_numero;

-- B. Slice & Dice por Categoria de Servicio y Tipo de Cliente
SELECT
    s.categoria,
    c.tipo_cliente,
    SUM(f.monto_total_venta) AS ingresos,
    SUM(f.monto_saldo_pendiente) AS saldo_pendiente,
    CAST(ROUND((SUM(f.monto_total_venta) - SUM(f.monto_saldo_pendiente)) * 100.0 / NULLIF(SUM(f.monto_total_venta), 0), 2) AS DECIMAL(5,2)) AS tasa_liquidacion_pct
FROM dbo.fact_ventas_pedidos f
INNER JOIN dbo.dim_servicio s ON f.sk_servicio = s.sk_servicio
INNER JOIN dbo.dim_cliente c ON f.sk_cliente = c.sk_cliente
WHERE f.dd_estado_pedido <> 'CANCELADO'
GROUP BY s.categoria, c.tipo_cliente
ORDER BY ingresos DESC;
*/
