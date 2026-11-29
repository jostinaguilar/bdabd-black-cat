USE BDABD_BlackCatDB
GO

-- 1. TRIGGERS DML DE AUDITORÍA (Registran operaciones efectivas en AuditoriaLogs)

-- TRIGGER 1.1: Registrar en AuditoriaLogs los cambios en la tabla Clientes
CREATE OR ALTER TRIGGER trgAuditoriaClientes 
ON Clientes
AFTER UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    -- Auditoría de eliminación (DELETE)
    IF EXISTS (SELECT 1 FROM deleted) AND NOT EXISTS (SELECT 1 FROM inserted)
    BEGIN
        INSERT INTO AuditoriaLogs (TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento)
        SELECT 'Clientes', 'DELETE', d.IdCliente, CONCAT(d.NombreRazonSocial, ' | RUC/DNI: ', d.DniRuc), NULL, SUSER_SNAME(), SYSDATETIME()
        FROM deleted d;
    END

    -- Auditoría de actualización (UPDATE)
    IF EXISTS (SELECT 1 FROM deleted) AND EXISTS (SELECT 1 FROM inserted)
    BEGIN
        INSERT INTO AuditoriaLogs (TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento)
        SELECT 'Clientes', 'UPDATE', i.IdCliente, 
               CONCAT('Tel: ', d.Telefono, ' | Dir: ', ISNULL(d.Direccion, 'S/D'), ' | Correo: ', ISNULL(d.Correo, 'S/C')), 
               CONCAT('Tel: ', i.Telefono, ' | Dir: ', ISNULL(i.Direccion, 'S/D'), ' | Correo: ', ISNULL(i.Correo, 'S/C')), 
               SUSER_SNAME(), SYSDATETIME()
        FROM inserted i 
        INNER JOIN deleted d ON i.IdCliente = d.IdCliente;
    END
END
GO

-- TRIGGER 1.2: Registrar en AuditoriaLogs los cambios de estado en Pedidos
CREATE OR ALTER TRIGGER trgAuditoriaPedidos
ON Pedidos
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    -- Auditar únicamente cuando cambie el Estado del pedido
    IF UPDATE(Estado)
    BEGIN
        INSERT INTO AuditoriaLogs (TablaAfectada, Operacion, IdRegistro, ValorAnterior, ValorNuevo, UsuarioBd, FechaEvento)
        SELECT 'Pedidos', 'UPDATE', i.IdPedido, d.Estado, i.Estado, SUSER_SNAME(), SYSDATETIME()
        FROM inserted i
        INNER JOIN deleted d ON i.IdPedido = d.IdPedido
        WHERE i.Estado <> d.Estado;
    END
END
GO


-- 2. TRIGGERS DE INTEGRIDAD Y REGLAS DE NEGOCIO (Bloquean transacciones inválidas)

-- TRIGGER 2.1: Impedir anular un pago si el pedido ya está CERRADO o COMPLETADO
CREATE OR ALTER TRIGGER trgRevertirAnulacionPagoEnPedidoCerrado
ON Pagos
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF UPDATE(Estado)
    BEGIN
        IF EXISTS (
            SELECT 1 
            FROM inserted i 
            INNER JOIN deleted d ON i.IdPago = d.IdPago 
            INNER JOIN Pedidos p ON i.IdPedido = p.IdPedido
            WHERE i.Estado = 'ANULADO' 
              AND d.Estado <> 'ANULADO' 
              AND p.Estado IN ('COMPLETADO', 'CERRADO')
        )
        BEGIN
            RAISERROR('Regla de integridad violada: No se puede anular un pago perteneciente a un pedido que ya se encuentra COMPLETADO o CERRADO.', 16, 1);
            ROLLBACK TRANSACTION;
            RETURN;
        END
    END
END
GO

-- TRIGGER 2.2: Impedir cerrar un pedido con saldo pendiente o tareas incompletas
CREATE OR ALTER TRIGGER trgValidarCierrePedido
ON Pedidos
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF UPDATE(Estado)
    BEGIN
        -- a. Verificar si se intentó pasar a 'CERRADO' teniendo saldo pendiente
        IF EXISTS (
            SELECT 1 
            FROM inserted i 
            INNER JOIN deleted d ON i.IdPedido = d.IdPedido
            WHERE i.Estado = 'CERRADO' AND d.Estado <> 'CERRADO'
              AND dbo.ufnObtenerSaldoPendientePedido(i.IdPedido) > 0
        )
        BEGIN
            RAISERROR('Regla de integridad violada: No es posible cerrar el pedido porque aún mantiene saldo financiero pendiente de pago.', 16, 1);
            ROLLBACK TRANSACTION;
            RETURN;
        END

        -- b. Verificar si se intentó pasar a 'CERRADO' con tareas no completadas
        IF EXISTS (
            SELECT 1 
            FROM inserted i 
            INNER JOIN deleted d ON i.IdPedido = d.IdPedido
            INNER JOIN Tareas t ON t.IdPedido = i.IdPedido
            WHERE i.Estado = 'CERRADO' AND d.Estado <> 'CERRADO'
              AND t.Estado IN ('PENDIENTE', 'EN_CURSO')
        )
        BEGIN
            RAISERROR('Regla de integridad violada: No es posible cerrar el pedido debido a que existen tareas pendientes o en curso de entrega.', 16, 1);
            ROLLBACK TRANSACTION;
            RETURN;
        END
    END
END
GO

-- TRIGGER 2.3: Impedir asignar tareas a un pedido que aún no cubre el 50% de anticipo
CREATE OR ALTER TRIGGER trgValidarAsignacionTareasEnPedido
ON Tareas
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1 
        FROM inserted i 
        INNER JOIN Pedidos p ON i.IdPedido = p.IdPedido
        WHERE p.Estado = 'PENDIENTE_ADELANTO'
    )
    BEGIN
        RAISERROR('Regla de integridad violada: No es posible crear o asignar tareas operativas en un pedido que aún se encuentra en PENDIENTE_ADELANTO.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END
GO