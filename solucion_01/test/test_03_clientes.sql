USE BDABD_BlackCatDB
GO

-- =============================================================================
-- TEST 03: REGISTRAR 1 CLIENTE Y PROBAR TRIGGER DML DE AUDITORÍA
-- =============================================================================

-- 1. Limpiar el registro si ya existía de una prueba previa
DELETE FROM Clientes WHERE DniRuc = '20777888991';
GO

-- 2. Registrar exactamente 1 Cliente nuevo usando el Procedimiento Almacenado
EXEC uspRegistrarCliente
    @TipoCliente = 'EMPRESA',
    @NombreRazonSocial = 'Inversiones Cajamarca Real S.A.C.',
    @DniRuc = '20777888991',
    @Telefono = '976554433',
    @Correo = 'contacto@cajamarcareal.pe',
    @Direccion = 'Av. Los Héroes 850, Cajamarca';
GO

-- 3. Consultar el último cliente registrado (será el que acabamos de crear)
SELECT TOP 1 IdCliente, TipoCliente, NombreRazonSocial, DniRuc, Telefono, Correo, Direccion
FROM Clientes 
ORDER BY IdCliente DESC;
GO

-- 4. Probar el TRIGGER trgAuditoriaClientes actualizando sus datos
DECLARE @IdCliente INT = (SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC);

UPDATE Clientes 
SET Telefono = '999111222', Direccion = 'Jr. Del Comercio 420, Cajamarca'
WHERE IdCliente = @IdCliente;
GO

-- 5. Verificar que el trigger registró el cambio en AuditoriaLogs
DECLARE @IdCliente INT = (SELECT TOP 1 IdCliente FROM Clientes ORDER BY IdCliente DESC);

SELECT TOP 1 IdLog, TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento
FROM AuditoriaLogs
WHERE TablaAfectada = 'Clientes' AND IdRegistro = @IdCliente
ORDER BY IdLog DESC;
GO
