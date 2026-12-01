USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 04: PRUEBA AISLADA DE VIABILIDAD (TVP 5 SERVICIOS + SAVEPOINT + FALLO CONTROLADO)
-- Valida que un error real en AuditoriaLogs sea atrapado por el SAVEPOINT
-- LogAuditoria manteniendo XACT_STATE() = 1 y confirmando cabecera y 5 detalles.
-- =============================================================================

-- 0. Asegurar limpieza previa de restriccion de prueba si existiera
IF OBJECT_ID('CK_Prueba_Fallo_Auditoria', 'C') IS NOT NULL
    ALTER TABLE AuditoriaLogs DROP CONSTRAINT CK_Prueba_Fallo_Auditoria;
GO

-- 1. Obtener cliente valido y usuario admin
DECLARE @IdCliente INT = (SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC);
DECLARE @IdUsuario INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');
DECLARE @FechaVigencia DATETIME = DATEADD(DAY, 15, SYSDATETIME());

-- 2. Declarar TVP con 5 servicios reales de Black Cat (Impresion, Audiovisual, Diseno, Merchandising)
DECLARE @ItemsNormal typeDetalleCotizacion;
INSERT INTO @ItemsNormal (IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones) VALUES
(1,  4,   25.00, 0, N'Banner Lona Frontlit 4x2m con ojalillos'),
(17, 1, 1200.00, 0, N'Video institucional Full HD con locucion'),
(27, 1,  400.00, 0, N'Diseno de logotipo y variantes vectoriales'),
(41, 2,  260.00, 0, N'2 docenas de polos algodon jersey estampados'),
(48, 1,  380.00, 0, N'1 ciento de mouse pads ergonomicos sublimados');

-- 3. Parte A: Flujo normal (debe registrar 1 cabecera, 5 detalles y 1 log en AuditoriaLogs)
EXEC uspCrearCotizacionConDetalle
    @IdCliente = @IdCliente,
    @IdUsuario = @IdUsuario,
    @FechaVigencia = @FechaVigencia,
    @Detalles = @ItemsNormal;
GO

DECLARE @CotNormal INT = (SELECT TOP 1 IdCotizacion FROM Cotizaciones ORDER BY IdCotizacion DESC);
SELECT 'PARTE_A_NORMAL' AS Prueba,
       @CotNormal AS IdCotizacion,
       (SELECT COUNT(*) FROM Cotizaciones WHERE IdCotizacion = @CotNormal) AS Cabeceras,
       (SELECT COUNT(*) FROM DetalleCotizaciones WHERE IdCotizacion = @CotNormal) AS Detalles,
       (SELECT COUNT(*) FROM AuditoriaLogs WHERE TablaAfectada = 'Cotizaciones' AND IdRegistro = @CotNormal) AS LogsAuditoria;
GO

-- =============================================================================
-- 4. Parte B: FALLO FORZADO EN AuditoriaLogs + VERIFICACION DE XACT_STATE() = 1
-- =============================================================================
-- Provocamos un error real en INSERT INTO AuditoriaLogs mediante CHECK temporal
ALTER TABLE AuditoriaLogs WITH NOCHECK
ADD CONSTRAINT CK_Prueba_Fallo_Auditoria CHECK (TablaAfectada <> 'Cotizaciones');
GO

DECLARE @IdCliente INT = (SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC);
DECLARE @IdUsuario INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');
DECLARE @FechaVigencia DATETIME = DATEADD(DAY, 15, SYSDATETIME());

DECLARE @ItemsFallo typeDetalleCotizacion;
INSERT INTO @ItemsFallo (IdServicio, Cantidad, PrecioUnitario, Subtotal, Especificaciones) VALUES
(1,  2,   25.00, 0, N'Gigantografia 2x1m prueba savepoint'),
(17, 1, 1200.00, 0, N'Video corporativo prueba savepoint'),
(27, 1,  400.00, 0, N'Diseno de logotipo prueba savepoint'),
(41, 1,  260.00, 0, N'Polos publicitarios prueba savepoint'),
(48, 1,  380.00, 0, N'Mouse pads prueba savepoint');

-- Abrimos transaccion externa para inspeccionar XACT_STATE() tras el SAVEPOINT del SP
BEGIN TRANSACTION;

EXEC uspCrearCotizacionConDetalle
    @IdCliente = @IdCliente,
    @IdUsuario = @IdUsuario,
    @FechaVigencia = @FechaVigencia,
    @Detalles = @ItemsFallo;

-- Verificamos que la transaccion sigue activa y confirmable (XACT_STATE() = 1)
SELECT XACT_STATE() AS XactStateDespuesDeFalloAuditoria,
       @@TRANCOUNT AS TranCountActivo;

COMMIT TRANSACTION;
GO

-- 5. Retirar la restriccion temporal de prueba
ALTER TABLE AuditoriaLogs DROP CONSTRAINT CK_Prueba_Fallo_Auditoria;
GO

-- 6. Verificar conteos persistidos de Parte B:
--    1 Cabecera, 5 Detalles, 0 Logs en AuditoriaLogs (el savepoint aislo el fallo!)
DECLARE @CotSavepoint INT = (SELECT TOP 1 IdCotizacion FROM Cotizaciones ORDER BY IdCotizacion DESC);

SELECT 'PARTE_B_SAVEPOINT_AISLADO' AS Prueba,
       @CotSavepoint AS IdCotizacion,
       (SELECT MontoTotal FROM Cotizaciones WHERE IdCotizacion = @CotSavepoint) AS MontoTotalCalculado,
       (SELECT COUNT(*) FROM Cotizaciones WHERE IdCotizacion = @CotSavepoint) AS CabecerasPersistidas,
       (SELECT COUNT(*) FROM DetalleCotizaciones WHERE IdCotizacion = @CotSavepoint) AS DetallesPersistidos,
       (SELECT COUNT(*) FROM AuditoriaLogs WHERE TablaAfectada = 'Cotizaciones' AND IdRegistro = @CotSavepoint) AS LogsAuditoria;

SELECT d.IdDetalle, s.Nombre AS Servicio, d.Cantidad, d.PrecioUnitario, d.Subtotal
FROM DetalleCotizaciones d
INNER JOIN Servicios s ON d.IdServicio = s.IdServicio
WHERE d.IdCotizacion = @CotSavepoint
ORDER BY d.IdDetalle;
GO
