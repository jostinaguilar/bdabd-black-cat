CREATE DATABASE BDABD_BlackCatDW
GO

USE BDABD_BlackCatDW
GO

CREATE TABLE dim_tiempo (
    sk_tiempo INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    fecha_completa DATE NOT NULL,
    anio INT NOT NULL,
    trimestre VARCHAR(20) NOT NULL,
    nombre_mes VARCHAR(20) NOT NULL,
    mes_numero INT NOT NULL,
    dia_semana VARCHAR(20) NOT NULL
)
GO

CREATE TABLE dim_cliente (
    sk_cliente INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    id_cliente_origen INT NOT NULL,
    tipo_cliente VARCHAR(20) NOT NULL,
    nombre_razon_social VARCHAR(150) NOT NULL,
    dni_ruc VARCHAR(20) NULL,
    telefono VARCHAR(20) NULL,
    ciudad VARCHAR(100) NULL
)
GO

CREATE TABLE dim_servicio (
    sk_servicio INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    id_servicio_origen INT NOT NULL,
    categoria VARCHAR(100) NOT NULL,
    nombre_servicio VARCHAR(150) NOT NULL,
    unidad_medida VARCHAR(50) NULL,
    tiempo_entrega_dias INT NULL
)
GO

CREATE TABLE dim_metodo_pago (
    sk_metodo_pago INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
    metodo_pago VARCHAR(50) NOT NULL,
    tipo_comprobante VARCHAR(50) NULL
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
