USE BDABD_BlackCatDB
GO

-- =============================================================================
-- OPTIMIZACIÓN DE CONSULTAS MEDIANTE ÍNDICES NONCLUSTERED + INCLUDE
-- Idempotente: mide métricas ANTES (sin índices), crea los índices y mide DESPUÉS.
-- =============================================================================

-- Limpieza previa para medición limpia "ANTES"
DROP INDEX IF EXISTS Idx_Pedidos_Estado_FechaPedido ON Pedidos;
DROP INDEX IF EXISTS Idx_Pagos_IdPedido_Estado ON Pagos;
DROP INDEX IF EXISTS Idx_Tareas_Estado_FechaEntrega ON Tareas;
GO

DBCC DROPCLEANBUFFERS;
SET STATISTICS IO ON;
SET STATISTICS TIME ON;
GO

-- -----------------------------------------------------------------------------
-- 1. CASO 1: Consulta de pedidos activos con saldo pendiente (ventana 18 meses)
-- -----------------------------------------------------------------------------
PRINT '>>> CASO 1: SIN INDICES';
SELECT 
    p.IdPedido,
    c.NombreRazonSocial AS Cliente,
    coti.FechaEmision AS FechaCotizacion,
    p.FechaPedido,
    p.Estado AS EstadoPedido,
    p.MontoTotal AS MontoPedido,
    ISNULL(SUM(pag.Monto), 0) AS TotalCobrado,
    (p.MontoTotal - ISNULL(SUM(pag.Monto), 0)) AS SaldoPendiente
FROM Pedidos p
INNER JOIN Cotizaciones coti ON p.IdCotizacion = coti.IdCotizacion
INNER JOIN Clientes c ON coti.IdCliente = c.IdCliente
LEFT JOIN Pagos pag ON p.IdPedido = pag.IdPedido AND pag.Estado = 'REGISTRADO'
WHERE p.Estado IN ('PENDIENTE_ADELANTO', 'EN_PROCESO')
  AND p.FechaPedido >= DATEADD(MONTH, -18, SYSDATETIME())
GROUP BY p.IdPedido, c.NombreRazonSocial, coti.FechaEmision, p.FechaPedido, p.Estado, p.MontoTotal
ORDER BY p.FechaPedido DESC;
GO

-- Creación de índices covering para Caso 1
CREATE NONCLUSTERED INDEX Idx_Pedidos_Estado_FechaPedido
ON Pedidos (Estado, FechaPedido)
INCLUDE (IdCotizacion, MontoTotal);

CREATE NONCLUSTERED INDEX Idx_Pagos_IdPedido_Estado
ON Pagos (IdPedido, Estado)
INCLUDE (Monto);
GO

PRINT '>>> CASO 1: CON INDICES';
SELECT 
    p.IdPedido,
    c.NombreRazonSocial AS Cliente,
    coti.FechaEmision AS FechaCotizacion,
    p.FechaPedido,
    p.Estado AS EstadoPedido,
    p.MontoTotal AS MontoPedido,
    ISNULL(SUM(pag.Monto), 0) AS TotalCobrado,
    (p.MontoTotal - ISNULL(SUM(pag.Monto), 0)) AS SaldoPendiente
FROM Pedidos p
INNER JOIN Cotizaciones coti ON p.IdCotizacion = coti.IdCotizacion
INNER JOIN Clientes c ON coti.IdCliente = c.IdCliente
LEFT JOIN Pagos pag ON p.IdPedido = pag.IdPedido AND pag.Estado = 'REGISTRADO'
WHERE p.Estado IN ('PENDIENTE_ADELANTO', 'EN_PROCESO')
  AND p.FechaPedido >= DATEADD(MONTH, -18, SYSDATETIME())
GROUP BY p.IdPedido, c.NombreRazonSocial, coti.FechaEmision, p.FechaPedido, p.Estado, p.MontoTotal
ORDER BY p.FechaPedido DESC;
GO

-- -----------------------------------------------------------------------------
-- 2. CASO 2: Consulta operativa de tareas próximas a vencer
-- -----------------------------------------------------------------------------
PRINT '>>> CASO 2: SIN INDICE';
SELECT 
    t.IdTarea,
    u.NombresCompletos AS Colaborador,
    t.Tipo AS TipoTarea,
    t.Descripcion,
    t.Estado AS EstadoTarea,
    t.FechaAsignacion,
    t.FechaEntrega,
    p.IdPedido,
    p.Estado AS EstadoPedido
FROM Tareas t
INNER JOIN Usuarios u ON t.IdUsuario = u.IdUsuario
INNER JOIN Pedidos p ON t.IdPedido = p.IdPedido
WHERE t.Estado IN ('PENDIENTE', 'EN_CURSO')
  AND t.FechaEntrega <= DATEADD(DAY, 7, SYSDATETIME())
ORDER BY t.FechaEntrega ASC;
GO

CREATE NONCLUSTERED INDEX Idx_Tareas_Estado_FechaEntrega
ON Tareas (Estado, FechaEntrega)
INCLUDE (IdUsuario, IdPedido, Tipo, Descripcion, FechaAsignacion);
GO

PRINT '>>> CASO 2: CON INDICE';
SELECT 
    t.IdTarea,
    u.NombresCompletos AS Colaborador,
    t.Tipo AS TipoTarea,
    t.Descripcion,
    t.Estado AS EstadoTarea,
    t.FechaAsignacion,
    t.FechaEntrega,
    p.IdPedido,
    p.Estado AS EstadoPedido
FROM Tareas t
INNER JOIN Usuarios u ON t.IdUsuario = u.IdUsuario
INNER JOIN Pedidos p ON t.IdPedido = p.IdPedido
WHERE t.Estado IN ('PENDIENTE', 'EN_CURSO')
  AND t.FechaEntrega <= DATEADD(DAY, 7, SYSDATETIME())
ORDER BY t.FechaEntrega ASC;
GO

SET STATISTICS IO OFF;
SET STATISTICS TIME OFF;
GO
