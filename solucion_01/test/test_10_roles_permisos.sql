USE BDABD_BlackCatDB;
GO

-- =============================================================================
-- TEST 10: VALIDACIÓN DE ROLES, PRIVILEGIOS Y RESTRICCIONES DE ACCESO (RBAC)
-- Base de Datos: BDABD_BlackCatDB
-- Objetivo: Probar que cada rol solo puede realizar las acciones permitidas y
--           que las restricciones de privacidad y seguridad arrojan error nativo.
-- =============================================================================

-- =============================================================================
-- 1. PRUEBA DEL ROL: DbDisenador (Usuario: udisenadorgrafico)
-- =============================================================================
EXECUTE AS USER = 'udisenadorgrafico';
PRINT '>>> 1. Sesión iniciada como: ' + CURRENT_USER;
GO

-- a. [PERMITIDO] Consultar sus tareas asignadas y pedidos
SELECT TOP 1 IdTarea, IdPedido, Descripcion, Estado, FechaEntrega 
FROM Tareas;

SELECT TOP 1 IdPedido, MontoTotal, Estado 
FROM Pedidos;
GO

-- b. [PERMITIDO] Actualizar el avance de una tarea
UPDATE Tareas 
SET Estado = 'EN_CURSO' 
WHERE IdTarea = (SELECT TOP 1 IdTarea FROM Tareas);
GO

-- c. [ERROR ESPERADO - DENEGADO] Intentar ver información financiera (Pagos)
-- Debe fallar con Msg 229: The SELECT permission was denied on the object 'Pagos'
SELECT * FROM Pagos;
GO

-- d. [ERROR ESPERADO - DENEGADO] Intentar eliminar una tarea (Sin permiso DELETE)
-- Debe fallar con Msg 229: The DELETE permission was denied on the object 'Tareas'
DELETE FROM Tareas WHERE IdTarea = 99999;
GO

REVERT;
PRINT '>>> Sesión restaurada a Administrador.';
GO


-- =============================================================================
-- 2. PRUEBA DEL ROL: DbAuditor (Usuario: uauditor)
-- =============================================================================
EXECUTE AS USER = 'uauditor';
PRINT '>>> 2. Sesión iniciada como: ' + CURRENT_USER;
GO

-- a. [PERMITIDO] Consultar registros de auditoría y usuarios
SELECT TOP 3 IdLog, TablaAfectada, Operacion, IdRegistro, FechaEvento 
FROM AuditoriaLogs 
ORDER BY IdLog DESC;

SELECT IdUsuario, NombresCompletos, NombreUsuario, IdRol, Activo 
FROM Usuarios;
GO

-- b. [ERROR ESPERADO - DENEGADO] Intentar ver contraseñas de los usuarios
-- Debe fallar por restricción DENY en la columna 'Contrasena'
SELECT Contrasena FROM Usuarios;
GO

-- c. [ERROR ESPERADO - DENEGADO] Intentar manipular o borrar logs de auditoría
-- Debe fallar por restricción DENY DELETE en 'AuditoriaLogs' (Inmutabilidad)
DELETE FROM AuditoriaLogs;
GO

-- d. [ERROR ESPERADO - DENEGADO] Intentar acceder a tablas operativas (Pedidos)
-- Debe fallar por principio de mínimo privilegio
SELECT * FROM Pedidos;
GO

REVERT;
PRINT '>>> Sesión restaurada a Administrador.';
GO


-- =============================================================================
-- 3. PRUEBA DEL ROL: DbAnalista (Usuario: uanalista)
-- =============================================================================
EXECUTE AS USER = 'uanalista';
PRINT '>>> 3. Sesión iniciada como: ' + CURRENT_USER;
GO

-- a. [PERMITIDO] Consultar catálogos, pedidos y nombres comerciales para análisis
SELECT TOP 2 IdServicio, Nombre, Precio FROM Servicios;
SELECT TOP 2 IdPedido, MontoTotal, Estado FROM Pedidos;

-- Puede ver la razón social para agrupar ventas:
SELECT TOP 2 IdCliente, TipoCliente, NombreRazonSocial FROM Clientes;
GO

-- b. [ERROR ESPERADO - DENEGADO] Intentar acceder a datos personales sensibles (PII)
-- Debe fallar por restricción DENY en DniRuc, Telefono, Correo y Direccion
SELECT DniRuc, Telefono, Correo FROM Clientes;
GO

-- c. [ERROR ESPERADO - DENEGADO] Intentar modificar datos (Rol estrictamente de solo lectura)
-- Debe fallar con Msg 229: The UPDATE permission was denied on the object 'Pedidos'
UPDATE Pedidos SET MontoTotal = 500 WHERE IdPedido = 1;
GO

REVERT;
PRINT '>>> Sesión restaurada a Administrador.';
GO


-- =============================================================================
-- 4. PRUEBA DEL ROL: DbAdministrador (Usuario: uadmin)
-- =============================================================================
EXECUTE AS USER = 'uadmin';
PRINT '>>> 4. Sesión iniciada como: ' + CURRENT_USER;
GO

-- a. [PERMITIDO TOTAL] Control total sobre el esquema y datos sensibles
SELECT TOP 1 IdCliente, NombreRazonSocial, DniRuc, Telefono, Correo FROM Clientes;
SELECT TOP 1 IdUsuario, NombreUsuario, Contrasena FROM Usuarios;
SELECT TOP 1 IdPago, IdPedido, Monto, MetodoPago FROM Pagos;
GO

REVERT;
PRINT '>>> VALIDACIÓN DE ROLES Y PRIVILEGIOS FINALIZADA EXITOSAMENTE.';
GO
