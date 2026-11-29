USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 05: APROBAR COTIZACIÓN A PEDIDO Y VALIDAR REGLA DE NEGOCIO DE TAREAS
-- =============================================================================

-- 1. Obtener la última cotización registrada (creada en Test 04 en estado BORRADOR)
DECLARE @IdCotizacion INT = (SELECT TOP 1 IdCotizacion FROM Cotizaciones ORDER BY IdCotizacion DESC);
DECLARE @IdUsuarioAdmin INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');

-- Aprobar cotización y convertir exactamente a 1 Pedido nuevo
EXEC uspAprobarCotizacionYConvertirAPedido
    @IdCotizacion = @IdCotizacion,
    @NumeroOrdenCompra = 'OC-2026-TEST01',
    @IdUsuario = @IdUsuarioAdmin;
GO

-- 2. Consultar el último pedido generado (debe nacer en PENDIENTE_ADELANTO con 0 pagos)
SELECT TOP 1 IdPedido, IdCotizacion, FechaPedido, NumeroOrdenCompra, MontoTotal, Estado
FROM Pedidos 
ORDER BY IdPedido DESC;
GO

-- 3. PROBAR REGLA DE NEGOCIO: Intentar asignar una tarea a este pedido sin haber pagado el 50% de anticipo
-- (uspCrearTarea y el trigger trgValidarAsignacionTareasEnPedido DEBEN bloquear la operación con error en rojo)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);
DECLARE @IdDisenador INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'valeria.grafico');
DECLARE @FechaActual DATETIME = SYSDATETIME();
DECLARE @FechaEntregaDiseno DATETIME = DATEADD(DAY, 3, @FechaActual);

EXEC uspCrearTarea
    @IdPedido = @IdPedido,
    @IdDetalle = NULL,
    @IdRevision = NULL,
    @IdUsuario = @IdDisenador,
    @Tipo = 'SERVICIO',
    @Descripcion = N'Diseño publicitario preliminar',
    @FechaAsignacion = @FechaActual,
    @FechaEntrega = @FechaEntregaDiseno;
GO
