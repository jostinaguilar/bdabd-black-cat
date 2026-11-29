USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 04: REGISTRAR 1 COTIZACIÓN CON DETALLES (TVP + FUNCIONES + SAVEPOINT)
-- =============================================================================

-- 1. Obtener el último cliente registrado (el creado en Test 03) y el usuario admin
DECLARE @IdCliente INT = (SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC);
DECLARE @IdUsuario INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');
DECLARE @FechaVigencia DATETIME = DATEADD(DAY, 15, SYSDATETIME());

-- 2. Declarar la variable de tipo tabla (TVP) con 2 servicios reales
DECLARE @ItemsCotizacion typeDetalleCotizacion;

-- Servicio 1: Banner y Gigantografías (Precio: 25.00 x 4 = 100.00)
-- Servicio 41: Polos Publicitarios (Precio: 260.00 x 2 = 520.00)
INSERT INTO @ItemsCotizacion (IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones) VALUES
(1, 4, 25.00, 0, N'Lona Frontlight 4x2m con ojalillos perimetrales'),
(41, 2, 260.00, 0, N'2 docenas de polos en algodón jersey con estampado a 2 colores');

-- 3. Ejecutar el Procedimiento Almacenado transaccional
EXEC uspCrearCotizacionConDetalle
    @IdCliente = @IdCliente,
    @IdUsuario = @IdUsuario,
    @FechaVigencia = @FechaVigencia,
    @Detalles = @ItemsCotizacion;
GO

-- 4. Consultar la última cotización registrada (la que acabamos de crear en estado BORRADOR)
SELECT TOP 1 IdCotizacion, IdCliente, IdUsuario, FechaEmision, FechaVigencia, MontoTotal, Estado
FROM Cotizaciones 
ORDER BY IdCotizacion DESC;
GO

-- 5. Consultar los detalles calculados con la función ufnCalcularSubtotal
DECLARE @UltimaCotizacion INT = (SELECT TOP 1 IdCotizacion FROM Cotizaciones ORDER BY IdCotizacion DESC);

SELECT d.IdDetalle, s.Nombre AS Servicio, d.Cantidad, d.PrecioUnitario, d.Subtotal, d.Especificaciones
FROM DetalleCotizaciones d
INNER JOIN Servicios s ON d.IdServicio = s.IdServicio
WHERE d.IdCotizacion = @UltimaCotizacion;
GO

-- 6. Verificar el registro de auditoría en AuditoriaLogs
DECLARE @UltimaCotizacion INT = (SELECT TOP 1 IdCotizacion FROM Cotizaciones ORDER BY IdCotizacion DESC);

SELECT TOP 1 IdLog, TablaAfectada, Operacion, IdRegistro, ValorNuevo, UsuarioBd, FechaEvento
FROM AuditoriaLogs
WHERE TablaAfectada = 'Cotizaciones' AND IdRegistro = @UltimaCotizacion
ORDER BY IdLog DESC;
GO
