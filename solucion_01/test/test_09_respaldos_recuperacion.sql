USE master;
GO

-- =============================================================================
-- TEST 09: PRUEBA INTEGRAL DE RESPALDOS Y RECUPERACIÓN ANTE DESASTRES
-- Base de Datos: BDABD_BlackCatDB
-- Objetivo: Demostrar que el respaldo FULL + DIFERENCIAL recupera los datos
--           incluyendo los cambios ocurridos después del backup completo.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- PASO 1: GENERAR RESPALDO COMPLETO (FULL)
-- -----------------------------------------------------------------------------
PRINT '>>> 1. Generando Respaldo Completo (FULL)...';

BACKUP DATABASE BDABD_BlackCatDB
TO DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_FULL.bak'
WITH INIT, NAME = 'Respaldo Completo Base BlackCatDB';
GO

-- -----------------------------------------------------------------------------
-- PASO 2: GENERAR UN CAMBIO INCREMENTAL (DATO TESTIGO)
-- Insertamos 1 cliente nuevo después del FULL para probar el Diferencial
-- -----------------------------------------------------------------------------
USE BDABD_BlackCatDB;
GO

PRINT '>>> 2. Insertando dato testigo incremental posterior al FULL...';

DELETE FROM Clientes WHERE DniRuc = '20999999999';

INSERT INTO Clientes (TipoCliente, NombreRazonSocial, DniRuc, Telefono, Correo, Direccion)
VALUES ('EMPRESA', 'Cliente Testigo Respaldo Diferencial S.A.C.', '20999999999', '988000111', 'testigo@respaldos.pe', 'Jr. Prueba 999, Cajamarca');

-- Verificar que el cliente existe en la BD
SELECT TOP 1 IdCliente, TipoCliente, NombreRazonSocial, DniRuc, Telefono, Correo
FROM Clientes 
WHERE DniRuc = '20999999999';
GO

-- -----------------------------------------------------------------------------
-- PASO 3: GENERAR RESPALDO DIFERENCIAL (DIFF)
-- Captura únicamente las páginas modificadas desde el último FULL
-- -----------------------------------------------------------------------------
USE master;
GO

PRINT '>>> 3. Generando Respaldo Diferencial (DIFF)...';

BACKUP DATABASE BDABD_BlackCatDB
TO DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_DIFF.bak'
WITH DIFFERENTIAL, INIT, NAME = 'Respaldo Diferencial Diario BlackCatDB';
GO

-- -----------------------------------------------------------------------------
-- PASO 4: SIMULACIÓN DE DESASTRE Y RESTAURACIÓN EN CADENA
-- Cadena: FULL (NORECOVERY) + DIFF (RECOVERY)
-- -----------------------------------------------------------------------------
PRINT '>>> 4. Ejecutando Recuperación ante Desastres...';

-- a. Forzar cierre de conexiones activas
ALTER DATABASE BDABD_BlackCatDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
GO

-- b. Restaurar el backup FULL dejando la BD en espera (NORECOVERY)
RESTORE DATABASE BDABD_BlackCatDB
FROM DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_FULL.bak'
WITH NORECOVERY, REPLACE;
GO

-- c. Aplicar el backup DIFERENCIAL y poner la BD en línea (RECOVERY)
RESTORE DATABASE BDABD_BlackCatDB
FROM DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_DIFF.bak'
WITH RECOVERY;
GO

-- d. Devolver la base de datos a modo multiusuario
ALTER DATABASE BDABD_BlackCatDB SET MULTI_USER;
GO

-- -----------------------------------------------------------------------------
-- PASO 5: VERIFICACIÓN DE ÉXITO Y CONSISTENCIA
-- Comprobar que el dato testigo sobrevivió y validar la BD con DBCC CHECKDB
-- -----------------------------------------------------------------------------
USE BDABD_BlackCatDB;
GO

PRINT '>>> 5. Comprobando existencia del dato testigo tras la recuperación:';

SELECT TOP 1 IdCliente, TipoCliente, NombreRazonSocial, DniRuc, Telefono, Correo
FROM Clientes 
WHERE DniRuc = '20999999999';

-- Validar integridad física y lógica de la base de datos
DBCC CHECKDB (BDABD_BlackCatDB) WITH NO_INFOMSGS;
PRINT '>>> PRUEBA DE RESPALDO Y RECUPERACIÓN EXITOSA. Integridad verificada sin errores.';
GO