USE master
GO

-- 1. Respaldo de la base de datos

-- a. Respaldo Completo (FULL)
BACKUP DATABASE BDABD_BlackCatDB
TO DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_FULL.bak'
WITH INIT, NAME = 'Respaldo Completo Semanal BlackCatDB'
GO

-- b. Respaldo Diferencial (DIFF)
BACKUP DATABASE BDABD_BlackCatDB	
TO DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_DIFF.bak'
WITH DIFFERENTIAL, INIT, NAME = 'Respaldo Diferencial Diario BlackCatDB'
GO


-- 2. Recuperación de la base de datos

-- a: Poner la base de datos en modo usuario único cerrando transacciones activas
ALTER DATABASE BDABD_BlackCatDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE
GO

-- b: Restaurar el FULL dejando la base de datos en estado de espera (NORECOVERY)
RESTORE DATABASE BDABD_BlackCatDB
FROM DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_FULL.bak'
WITH NORECOVERY, REPLACE
GO

-- c: Aplicar el respaldo DIFERENCIAL y finalizar la recuperación para dejar la BD operativa (RECOVERY)
RESTORE DATABASE BDABD_BlackCatDB
FROM DISK = 'D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_DIFF.bak'
WITH RECOVERY
GO

-- d: Devolver la base de datos a modo multiusuario
ALTER DATABASE BDABD_BlackCatDB SET MULTI_USER;
GO