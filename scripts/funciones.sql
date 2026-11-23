USE BDABD_BlackCatDB
GO

-- FUNCIÓN: Calcular el saldo pendiente de un pedido
CREATE OR ALTER FUNCTION ufnObtenerSaldoPendientePedido (
    @IdPedido INT
)
RETURNS DECIMAL(10,2)
AS
BEGIN
    DECLARE @MontoTotal DECIMAL(10,2) = 0;
    DECLARE @TotalPagado DECIMAL(10,2) = 0;

    SELECT @MontoTotal = MontoTotal FROM Pedidos WHERE IdPedido = @IdPedido;

    SELECT @TotalPagado = ISNULL(SUM(Monto), 0) FROM Pagos
    WHERE IdPedido = @IdPedido AND Estado = 'REGISTRADO';

    RETURN ISNULL(@MontoTotal - @TotalPagado, 0);
END
GO

-- FUNCIÓN: Calcular el IGV
CREATE OR ALTER FUNCTION ufnCalcularIGV (
    @Monto DECIMAL(10,2)
)
RETURNS DECIMAL(10,2)
AS
BEGIN
    RETURN ROUND(@Monto * (0.18 / 1.18), 2);
END
GO

-- FUNCIÓN: Calcular el Subtotal
CREATE OR ALTER FUNCTION ufnCalcularSubtotal (
    @Cantidad INT,
    @PrecioUnitario DECIMAL(10,2)
)
RETURNS DECIMAL(10,2)
AS
BEGIN
    RETURN ROUND(@Cantidad * @PrecioUnitario, 2);
END
GO

-- FUNCIÓN: Calcular el Total
CREATE OR ALTER FUNCTION ufnCalcularTotal (
    @IdCotizacion INT
)
RETURNS DECIMAL(10,2)
AS
BEGIN
    DECLARE @Total DECIMAL(10,2) = 0;

    SELECT @Total = ISNULL(SUM(dbo.ufnCalcularSubtotal(Cantidad, PrecioUnitario)), 0) FROM DetalleCotizaciones
    WHERE IdCotizacion = @IdCotizacion;

    RETURN @Total;
END
GO