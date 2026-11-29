USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 08: PROCESAMIENTO POR LOTES CON CURSOR (cursorVencerCotizaciones)
-- =============================================================================

-- 1. Insertar exactamente 1 cotización con FechaVigencia en el pasado para vencerla
DECLARE @IdCliente INT = (SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC);
DECLARE @IdUsuarioAdmin INT = (SELECT TOP 1 IdUsuario FROM Usuarios WHERE NombreUsuario = 'admin');

INSERT INTO Cotizaciones (IdCliente, IdUsuario, FechaEmision, FechaVigencia, MontoTotal, Estado)
VALUES (@IdCliente, @IdUsuarioAdmin, DATEADD(DAY, -30, SYSDATETIME()), DATEADD(DAY, -15, SYSDATETIME()), 450.00, 'ENVIADA');
GO

-- 2. Consultar la cotización que acabamos de crear (se encuentra en estado ENVIADA y vencida)
SELECT TOP 1 IdCotizacion, IdCliente, FechaEmision, FechaVigencia, MontoTotal, Estado
FROM Cotizaciones 
ORDER BY IdCotizacion DESC;
GO

-- 3. Ejecutar el CURSOR para evaluar y vencer cotizaciones expiradas
DECLARE @IdCotizacion INT;
DECLARE @FechaVigencia DATETIME;
DECLARE @ContadorActualizados INT = 0;

DECLARE cursorVencerCotizaciones CURSOR FOR
    SELECT IdCotizacion, FechaVigencia FROM Cotizaciones
    WHERE Estado IN ('BORRADOR', 'ENVIADA') AND FechaVigencia < CAST(SYSDATETIME() AS DATE);

OPEN cursorVencerCotizaciones;
FETCH NEXT FROM cursorVencerCotizaciones INTO @IdCotizacion, @FechaVigencia;

WHILE @@FETCH_STATUS = 0
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        DECLARE @EstadoAnterior VARCHAR(10);
        SELECT @EstadoAnterior = Estado FROM Cotizaciones WHERE IdCotizacion = @IdCotizacion;

        UPDATE Cotizaciones 
        SET Estado = 'VENCIDA' 
        WHERE IdCotizacion = @IdCotizacion;

        INSERT INTO AuditoriaLogs (TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento)
        VALUES ('Cotizaciones', 'UPDATE', @IdCotizacion, @EstadoAnterior, 'VENCIDA', SUSER_SNAME(), SYSDATETIME());

        COMMIT TRANSACTION;
        SET @ContadorActualizados = @ContadorActualizados + 1;

    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0
        BEGIN
            ROLLBACK TRANSACTION;
        END
    END CATCH;

    FETCH NEXT FROM cursorVencerCotizaciones INTO @IdCotizacion, @FechaVigencia;
END

CLOSE cursorVencerCotizaciones;
DEALLOCATE cursorVencerCotizaciones;

-- 4. Mostrar el total de cotizaciones procesadas por el cursor
SELECT @ContadorActualizados AS TotalCotizacionesVencidasPorCursor;
GO

-- 5. Verificar que la última cotización pasó a estado VENCIDA
SELECT TOP 1 IdCotizacion, IdCliente, FechaEmision, FechaVigencia, MontoTotal, Estado
FROM Cotizaciones 
ORDER BY IdCotizacion DESC;
GO

-- 6. Verificar que el cambio quedó registrado en AuditoriaLogs
DECLARE @UltimaCotizacion INT = (SELECT TOP 1 IdCotizacion FROM Cotizaciones ORDER BY IdCotizacion DESC);

SELECT TOP 1 IdLog, TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento
FROM AuditoriaLogs
WHERE TablaAfectada = 'Cotizaciones' AND IdRegistro = @UltimaCotizacion
ORDER BY IdLog DESC;
GO
