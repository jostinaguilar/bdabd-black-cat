CREATE DATABASE BDABD_BlackCatDW
GO

USE BDABD_BlackCatDW
GO

CREATE TABLE dim_tiempo (
    sk_tiempo INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    fecha_completa DATE UNIQUE NOT NULL,
    anio INT NOT NULL,
    trimestre VARCHAR(20) NOT NULL,
    nombre_mes VARCHAR(20) NOT NULL,
    mes_numero INT NOT NULL,
    dia_semana VARCHAR(20) NOT NULL
)
GO

CREATE TABLE dim_cliente (
    sk_cliente INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    id_cliente_origen INT UNIQUE NOT NULL,
    tipo_cliente VARCHAR(20) NOT NULL,
    nombre_razon_social VARCHAR(150) NOT NULL,
    dni_ruc VARCHAR(20) NULL,
    telefono VARCHAR(20) NULL,
    ciudad VARCHAR(100) NULL
)
GO

CREATE TABLE dim_servicio (
    sk_servicio INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    id_servicio_origen INT UNIQUE NOT NULL,
    categoria VARCHAR(100) NOT NULL,
    nombre_servicio VARCHAR(150) NOT NULL,
    unidad_medida VARCHAR(50) NULL,
    tiempo_entrega_dias INT NULL
)
GO

CREATE TABLE dim_metodo_pago (
    sk_metodo_pago INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    metodo_pago VARCHAR(50) NOT NULL,
    tipo_comprobante VARCHAR(50) NOT NULL,
    CONSTRAINT UQ_dim_metodo_pago UNIQUE (metodo_pago, tipo_comprobante)
)
GO

CREATE TABLE fact_ventas_pedidos (
    sk_venta BIGINT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    sk_tiempo INT NOT NULL,
    sk_cliente INT NOT NULL,
    sk_servicio INT NOT NULL,
    sk_metodo_pago INT NOT NULL,
    dd_numero_pedido VARCHAR(50) NULL,
    dd_estado_pedido VARCHAR(50) NOT NULL,
    cantidad INT NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    costo_unitario DECIMAL(10,2) NOT NULL,
    monto_total_venta DECIMAL(10,2) NOT NULL,
    costo_total_produccion DECIMAL(10,2) NOT NULL,
    utilidad_bruta DECIMAL(10,2) NOT NULL,
    monto_adelanto DECIMAL(10,2) NOT NULL,
    monto_saldo_pendiente DECIMAL(10,2) NOT NULL,

    CONSTRAINT FK_fact_ventas_pedidos_dim_tiempo FOREIGN KEY (sk_tiempo) REFERENCES dim_tiempo (sk_tiempo),
    CONSTRAINT FK_fact_ventas_pedidos_dim_cliente FOREIGN KEY (sk_cliente) REFERENCES dim_cliente (sk_cliente),
    CONSTRAINT FK_fact_ventas_pedidos_dim_servicio FOREIGN KEY (sk_servicio) REFERENCES dim_servicio (sk_servicio),
    CONSTRAINT FK_fact_ventas_pedidos_dim_metodo_pago FOREIGN KEY (sk_metodo_pago) REFERENCES dim_metodo_pago (sk_metodo_pago)
)
GO

-- Tabla de auditoria y trazabilidad de ejecuciones ETL (SSIS)
CREATE TABLE etl_logs (
    id_ejecucion INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    nombre_paquete VARCHAR(100) NOT NULL,
    paso_transformacion VARCHAR(200) NOT NULL,
    fecha_inicio DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    fecha_fin DATETIME2(0) NULL,
    filas_extraidas INT NULL,
    filas_cargadas INT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'EN_PROCESO',
    observaciones NVARCHAR(500) NULL
)
GO

-- Permiso de solo lectura para la cuenta del servicio de Analysis Services (SSAS)
IF EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'NT SERVICE\MSSQLServerOLAPService')
BEGIN
    IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'NT SERVICE\MSSQLServerOLAPService')
        CREATE USER [NT SERVICE\MSSQLServerOLAPService] FOR LOGIN [NT SERVICE\MSSQLServerOLAPService];
    ALTER ROLE [db_datareader] ADD MEMBER [NT SERVICE\MSSQLServerOLAPService];
END
GO
