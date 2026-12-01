USE master
GO

-- =============================================================================
-- SEGURIDAD: Parametro de contrasena inyectado en ejecucion (sin secretos en Git)
-- Ejecutar con sqlcmd habilitando variable:
--   sqlcmd -S localhost -C -v SQL_LOGIN_PASSWORD="<ContrasenaFuerte>" -i solucion_01\scripts\roles.sql
-- O en SSMS activar: Query -> SQLCMD Mode y definir :setvar SQL_LOGIN_PASSWORD "..."
-- =============================================================================

-- 1. Creación de logins en el servidor (idempotente)
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'LoginAdmin')
    CREATE LOGIN LoginAdmin WITH PASSWORD = '$(SQL_LOGIN_PASSWORD)', CHECK_POLICY = ON;

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'LoginDisenadorGrafico')
    CREATE LOGIN LoginDisenadorGrafico WITH PASSWORD = '$(SQL_LOGIN_PASSWORD)', CHECK_POLICY = ON;

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'LoginDisenadorAudiovisual')
    CREATE LOGIN LoginDisenadorAudiovisual WITH PASSWORD = '$(SQL_LOGIN_PASSWORD)', CHECK_POLICY = ON;

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'LoginInstalador')
    CREATE LOGIN LoginInstalador WITH PASSWORD = '$(SQL_LOGIN_PASSWORD)', CHECK_POLICY = ON;

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'LoginAuditor')
    CREATE LOGIN LoginAuditor WITH PASSWORD = '$(SQL_LOGIN_PASSWORD)', CHECK_POLICY = ON;

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'LoginAnalista')
    CREATE LOGIN LoginAnalista WITH PASSWORD = '$(SQL_LOGIN_PASSWORD)', CHECK_POLICY = ON;
GO




USE BDABD_BlackCatDB
GO

-- 2. Creación de roles en base de datos
CREATE ROLE DbAdministrador

CREATE ROLE DbDisenador

CREATE ROLE DbInstalador

CREATE ROLE DbAuditor

CREATE ROLE DbAnalista

GO


-- 3. Asignación de privilegios por rol

-- Rol Administrador: Control total y ejecución
GRANT CONTROL ON DATABASE::BDABD_BlackCatDB TO DbAdministrador
GRANT EXECUTE TO DbAdministrador

-- Roles de Diseñador e Instalador: Consultas y avance de tareas
GRANT SELECT ON Tareas TO DbDisenador, DbInstalador
GRANT SELECT ON Pedidos TO DbDisenador, DbInstalador
GRANT SELECT ON DetalleCotizaciones TO DbDisenador, DbInstalador
GRANT SELECT ON Revisiones TO DbDisenador, DbInstalador
GRANT UPDATE ON Tareas TO DbDisenador, DbInstalador

-- Rol Auditor: Auditoria de logs
GRANT SELECT ON AuditoriaLogs TO DbAuditor
GRANT SELECT ON Usuarios TO DbAuditor
GRANT SELECT ON Roles TO DbAuditor
DENY INSERT, UPDATE, DELETE ON AuditoriaLogs TO DbAuditor
DENY SELECT ON Usuarios(Contrasena) TO DbAuditor

-- Rol Analista: Consultas
GRANT SELECT ON Clientes TO DbAnalista
GRANT SELECT ON Cotizaciones TO DbAnalista
GRANT SELECT ON DetalleCotizaciones TO DbAnalista
GRANT SELECT ON Pedidos TO DbAnalista
GRANT SELECT ON Pagos TO DbAnalista
GRANT SELECT ON Comprobantes TO DbAnalista
GRANT SELECT ON Servicios TO DbAnalista
GRANT SELECT ON Categorias TO DbAnalista

-- Restricción de acceso a datos personales sensibles
DENY SELECT ON Clientes(DniRuc, Telefono, Correo, Direccion) TO DbAnalista
DENY SELECT ON Usuarios(Contrasena) TO DbAnalista

GO


-- 4. Creación de usuarios en base de datos y asignación de roles

-- Administrador
CREATE USER uadmin FOR LOGIN LoginAdmin
ALTER ROLE DbAdministrador ADD MEMBER uadmin

-- Diseñador Gráfico
CREATE USER udisenadorgrafico FOR LOGIN LoginDisenadorGrafico
ALTER ROLE DbDisenador ADD MEMBER udisenadorgrafico

-- Diseñador Audiovisual
CREATE USER udisenadoraudiovisual FOR LOGIN LoginDisenadorAudiovisual
ALTER ROLE DbDisenador ADD MEMBER udisenadoraudiovisual

-- Instalador
CREATE USER uinstalador FOR LOGIN LoginInstalador
ALTER ROLE DbInstalador ADD MEMBER uinstalador

-- Auditor
CREATE USER uauditor FOR LOGIN LoginAuditor
ALTER ROLE DbAuditor ADD MEMBER uauditor

-- Analista
CREATE USER uanalista FOR LOGIN LoginAnalista
ALTER ROLE DbAnalista ADD MEMBER uanalista

GO
