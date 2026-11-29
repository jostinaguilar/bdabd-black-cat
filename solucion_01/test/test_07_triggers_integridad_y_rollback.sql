USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 07: TRIGGERS DE INTEGRIDAD, BLOQUEO DE CIERRE Y PROTECCIÓN FINANCIERA
-- =============================================================================

-- 1. PROBAR TRIGGER trgValidarCierrePedido:
-- Intentar cerrar el último pedido mientras tiene tareas pendientes/en curso
-- (Debe fallar arrojando error en rojo por trgValidarCierrePedido)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

UPDATE Pedidos 
SET Estado = 'CERRADO' 
WHERE IdPedido = @IdPedido;
GO

-- 2. Completar las tareas pendientes y ejecutar el cierre formal con uspCerrarPedido
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);
DECLARE @IdUsuarioAdmin INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');

-- Marcar las tareas de este pedido como COMPLETADA
UPDATE Tareas 
SET Estado = 'COMPLETADA' 
WHERE IdPedido = @IdPedido;

-- Ejecutar el procedimiento de cierre formal
EXEC uspCerrarPedido 
    @IdPedido = @IdPedido, 
    @IdUsuario = @IdUsuarioAdmin;
GO

-- 3. Consultar el estado final del pedido (debe estar CERRADO con FechaCierre asignada)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

SELECT IdPedido, MontoTotal, Estado, FechaPedido, FechaCierre, 
       dbo.ufnObtenerSaldoPendientePedido(IdPedido) AS SaldoFinal
FROM Pedidos 
WHERE IdPedido = @IdPedido;
GO

-- 4. PROBAR TRIGGER trgRevertirAnulacionPagoEnPedidoCerrado:
-- Intentar anular un pago perteneciente a este pedido que ya quedó CERRADO
-- (Debe fallar arrojando error en rojo y ejecutando ROLLBACK automático)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);
DECLARE @IdPago INT = (SELECT TOP 1 IdPago FROM Pagos WHERE IdPedido = @IdPedido);

UPDATE Pagos 
SET Estado = 'ANULADO' 
WHERE IdPago = @IdPago;
GO

-- 5. Validar que el pago NO se anuló y se mantiene en estado REGISTRADO
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

SELECT IdPago, IdPedido, Descripcion, TipoPago, Monto, MetodoPago, Estado
FROM Pagos 
WHERE IdPedido = @IdPedido;
GO

-- 6. Consultar la trazabilidad completa en AuditoriaLogs para este pedido
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

SELECT TOP 10 IdLog, TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento
FROM AuditoriaLogs
WHERE IdRegistro = @IdPedido OR TablaAfectada = 'Pedidos'
ORDER BY IdLog DESC;
GO
