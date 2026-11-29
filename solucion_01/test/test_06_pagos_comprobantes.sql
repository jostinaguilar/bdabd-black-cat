USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 06: PAGO DE ANTICIPO (50% -> EN_PROCESO), ASIGNACIÓN DE TAREAS Y LIQUIDACIÓN
-- =============================================================================

-- 1. Obtener el último pedido registrado (creado en Test 05 en estado PENDIENTE_ADELANTO)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);
DECLARE @IdUsuarioAdmin INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');
DECLARE @MontoTotal DECIMAL(10,2) = (SELECT MontoTotal FROM Pedidos WHERE IdPedido = @IdPedido);
DECLARE @MontoAdelanto DECIMAL(10,2) = ROUND(@MontoTotal * 0.50, 2);
DECLARE @NumRecibo VARCHAR(20) = CONCAT('REC-T06-', @IdPedido);

-- Registrar PAGO DE ANTICIPO (50%) -> Cambia automáticamente el pedido a EN_PROCESO
EXEC uspRegistrarPagoConComprobante
    @IdPedido = @IdPedido,
    @Descripcion = N'Pago de anticipo 50% vía BCP',
    @TipoPago = 'ADELANTO',
    @Monto = @MontoAdelanto,
    @MetodoPago = 'Transferencia BCP',
    @TipoComprobante = 'RECIBO',
    @NumeroComprobante = @NumRecibo,
    @IdUsuario = @IdUsuarioAdmin;
GO

-- 2. Consultar el estado del pedido tras registrar el anticipo (debe estar en EN_PROCESO)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

SELECT IdPedido, MontoTotal, Estado, dbo.ufnObtenerSaldoPendientePedido(IdPedido) AS SaldoPendiente
FROM Pedidos 
WHERE IdPedido = @IdPedido;
GO

-- 3. Asignar Tareas operativas y revisión (ahora sí permitido porque el estado es EN_PROCESO)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);
DECLARE @IdDisenador INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'valeria.grafico');
DECLARE @IdInstalador INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'jorge.instalador');
DECLARE @FechaActual DATETIME = SYSDATETIME();
DECLARE @FechaEntregaDiseno DATETIME = DATEADD(DAY, 3, @FechaActual);
DECLARE @FechaEntregaInstalacion DATETIME = DATEADD(DAY, 5, @FechaActual);

EXEC uspCrearTarea
    @IdPedido = @IdPedido,
    @IdDetalle = NULL,
    @IdRevision = NULL,
    @IdUsuario = @IdDisenador,
    @Tipo = 'SERVICIO',
    @Descripcion = N'Diseño y maquetación de artes publicitarios',
    @FechaAsignacion = @FechaActual,
    @FechaEntrega = @FechaEntregaDiseno;

EXEC uspCrearTarea
    @IdPedido = @IdPedido,
    @IdDetalle = NULL,
    @IdRevision = NULL,
    @IdUsuario = @IdInstalador,
    @Tipo = 'GENERAL',
    @Descripcion = N'Impresión y acabados en lona',
    @FechaAsignacion = @FechaActual,
    @FechaEntrega = @FechaEntregaInstalacion;

INSERT INTO Revisiones (IdPedido, NumeroIteracion, FechaEnvio, FechaRespuesta, ObservacionesCliente, Aprobada)
VALUES (@IdPedido, 1, SYSDATETIME(), DATEADD(HOUR, 2, SYSDATETIME()), N'Artes aprobados sin observaciones', 1);
GO

-- Consultar tareas registradas en este pedido
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

SELECT t.IdTarea, u.NombresCompletos AS Responsable, t.Tipo, t.Descripcion, t.Estado, t.FechaEntrega
FROM Tareas t
INNER JOIN Usuarios u ON t.IdUsuario = u.IdUsuario
WHERE t.IdPedido = @IdPedido;
GO

-- 4. Registrar PAGO DE SALDO (Liquidación 100% con FACTURA electrónica)
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);
DECLARE @IdUsuarioAdmin INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');
DECLARE @SaldoPendiente DECIMAL(10,2) = dbo.ufnObtenerSaldoPendientePedido(@IdPedido);
DECLARE @NumFactura VARCHAR(20) = CONCAT('F001-T06-', @IdPedido);

EXEC uspRegistrarPagoConComprobante
    @IdPedido = @IdPedido,
    @Descripcion = N'Liquidación de saldo final 50%',
    @TipoPago = 'SALDO',
    @Monto = @SaldoPendiente,
    @MetodoPago = 'Transferencia BCP',
    @TipoComprobante = 'FACTURA',
    @NumeroComprobante = @NumFactura,
    @IdUsuario = @IdUsuarioAdmin;
GO

-- 5. Consultar el comprobante electrónico generado y verificar que el saldo es 0.00
DECLARE @IdPedido INT = (SELECT TOP 1 IdPedido FROM Pedidos ORDER BY IdPedido DESC);

SELECT p.IdPedido, c.TipoComprobante, c.NumeroComprobante, c.ValorVenta, c.IGV, c.MontoTotal,
       dbo.ufnObtenerSaldoPendientePedido(p.IdPedido) AS SaldoFinal
FROM Pedidos p
INNER JOIN Comprobantes c ON p.IdPedido = c.IdPedido
WHERE p.IdPedido = @IdPedido;
GO
