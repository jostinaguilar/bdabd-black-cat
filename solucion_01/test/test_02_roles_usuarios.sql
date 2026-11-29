USE BDABD_BlackCatDB
GO

-- 1. Insertar roles
INSERT INTO Roles (Nombre) VALUES
('Administrador'),
('Diseñador Gráfico'),
('Diseñador Audiovisual'),
('Instalador'),
('Auditor'),
('Analista')
GO

SELECT * FROM Roles
GO


-- 2. Registro de usuarios en tabla usuarios
DECLARE @RolAdmin INT = (SELECT IdRol FROM Roles WHERE Nombre = 'Administrador')
DECLARE @RolDisenadorGrafico INT = (SELECT IdRol FROM Roles WHERE Nombre = 'Diseñador Gráfico')
DECLARE @RolDisenadorAudiovisual INT = (SELECT IdRol FROM Roles WHERE Nombre = 'Diseñador Audiovisual')
DECLARE @RolInstalador INT = (SELECT IdRol FROM Roles WHERE Nombre = 'Instalador')

INSERT INTO Usuarios (NombresCompletos, NombreUsuario, IdRol, Contrasena, Telefono, Correo, Activo) VALUES
(N'Edgar Quiliche', 'admin', @RolAdmin, 'password', '987654321', 'admin@blackcat.pe', 1),
(N'Valeria Mendoza Solís', 'valeria.grafico', @RolDisenadorGrafico, 'password', '981234567', 'vale.mendoza@blackcat.pe', 1),
(N'Carlos Huamán Rivas', 'carlos.audiovisual', @RolDisenadorAudiovisual, 'password', '982345678', 'carlos.human@blackcat.pe', 1),
(N'Jorge Quispe Tello', 'jorge.instalador', @RolInstalador, 'password', '983456789', 'jorge.quispe@blackcat.pe', 1)
GO

SELECT * FROM Usuarios
GO