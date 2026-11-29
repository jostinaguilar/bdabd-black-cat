USE BDABD_BlackCatDB
GO


SET STATISTICS IO ON
SET STATISTICS TIME ON
GO

-- 1. CASO 1: Consulta a pedidos con cotizaciones, clientes y pagos

-- a. Consulta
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
  AND p.FechaPedido >= DATEADD(MONTH, -6, SYSDATETIME())
GROUP BY p.IdPedido, c.NombreRazonSocial, coti.FechaEmision, p.FechaPedido, p.Estado, p.MontoTotal
ORDER BY p.FechaPedido DESC
GO

-- b. Índice en pedidos (Estado y FechaPedido)
CREATE NONCLUSTERED INDEX Idx_Pedidos_Estado_FechaPedido
ON Pedidos (Estado, FechaPedido)
INCLUDE (IdCotizacion, MontoTotal)
GO

-- c. Índice en Pagos (Pedido y Estado)
CREATE NONCLUSTERED INDEX Idx_Pagos_IdPedido_Estado
ON Pagos (IdPedido, Estado)
INCLUDE (Monto)
GO


-- d. Volver a ejecutar la Consulta con los índices 1a


-- 2. CASO 2: Consulta a tareas con usuarios y pedidos

-- a. Consulta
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
ORDER BY t.FechaEntrega ASC
GO

-- b. Índice en tareas (Estado, FechaEntrega y datos del colaborador y pedido)
CREATE NONCLUSTERED INDEX Idx_Tareas_Estado_FechaEntrega
ON Tareas (Estado, FechaEntrega)
INCLUDE (IdUsuario, IdPedido, Tipo, Descripcion, FechaAsignacion)
GO

-- c. Volver a ejecutar la Consulta 2a


-- Limpieza de índices para pruebas de rendimiento

DROP INDEX Idx_Pedidos_Estado_FechaPedido ON Pedidos
DROP INDEX Idx_Pagos_IdPedido_Estado ON Pagos
DROP INDEX Idx_Tareas_Estado_FechaEntrega ON Tareas

GO
