# Proyecto Integrador Black Cat — Base de Datos Avanzadas y Big Data

Sistema integrado de base de datos transaccional segura, Business Intelligence (SSIS/SSAS/Power BI) y Big Data (MongoDB + PySpark) aplicado a la agencia de publicidad **Black Cat** (Cajamarca, Perú).

## Stack tecnológico real

- **Motor relacional (OLTP / DW):** Microsoft SQL Server 2025 Enterprise Developer (`17.0.1155.3`)
- **ETL y OLAP:** SQL Server Integration Services (SSIS) y Analysis Services (SSAS) en Visual Studio + Power BI Desktop
- **Python e ingesta:** Python 3.14.4 con `mssql-python 1.19.0`, `pandas 3.0.2`, `pymongo 4.20.0`
- **NoSQL y Big Data:** MongoDB Community Server `9.0.4` y Apache Spark `4.3.0` (`PySpark` en WSL Ubuntu local / compatible con Colab)

## Estructura del repositorio

- `solucion_01/00_datos/`: Datasets fuente (`data_pedidos_2025.csv`, `catalogo_servicios.csv`) y cuarentena de registros sin DNI/RUC (`rechazos_calidad_p1.csv`).
- `solucion_01/scripts/`: DDL OLTP (`base.sql`), funciones (`funciones.sql`), procedimientos almacenados (`procedimientos_almacenados.sql`), triggers (`triggers.sql`), cursor (`cursores.sql`), seguridad por roles (`roles.sql`), respaldos (`respaldos.sql`, `automatizar_respaldos_jobs.sql`), optimización de índices (`optimizacion_indices.sql`), perfilado (`explorar_dataset.py`), ingesta CSV (`cargar_csv_sqlserver.py`) y ampliación 2026 (`generar_datos_masivos.py`).
- `solucion_01/test/`: Suite de pruebas (`test_01`..`test_10`), prueba de concurrencia (`test_04_concurrencia.py`) y benchmark comparativo (`benchmark_alternativas_sp_vs_app.py`).
- `solucion_02/scripts/`: DDL del Data Warehouse Kimball (`base_dw.sql`) y consultas SQL de extracción/validación OLAP para SSIS y SSAS (`consultas_etl_ssis.sql`).
- `solucion_03/00_datos/` y `solucion_03/scripts/`: Colección NoSQL (`mongodb.js`, `especificaciones_detalle.json`), dataset consolidado (`ventas_consolidadas_blackcat.csv`), benchmark SQL Server (`benchmark_sqlserver_agregacion.py`) y notebook PySpark (`BlackCat_BigData_PySpark.ipynb`).
- `BDABD_BlackCat_Informe_EF.docx`: Informe integral alineado a `plantilla.pdf` y normas APA 7.

## Orden de ejecución reproducible

1. **Crear base y objetos (Solución 1):**
   Ejecutar en SQL Server: `base.sql` → `test_01_categorias_servicios.sql` → `test_02_roles_usuarios.sql` → `funciones.sql` → `procedimientos_almacenados.sql` → `triggers.sql`.
2. **Configurar roles sin secretos en Git:**
   ```powershell
   sqlcmd -S localhost -C -v SQL_LOGIN_PASSWORD="<TuContrasenaFuerte>" -i solucion_01\scripts\roles.sql
   ```
3. **Perfilar e ingerir dataset real 2025:**
   ```powershell
   python solucion_01\scripts\explorar_dataset.py
   python solucion_01\scripts\cargar_csv_sqlserver.py
   ```
4. **Validar viabilidad, seguridad, respaldos e índices:**
   Ejecutar `test_04_cotizaciones_tvp.sql`, `python solucion_01\test\test_04_concurrencia.py`, `test_09_respaldos_recuperacion.sql`, `test_10_roles_permisos.sql` y `optimizacion_indices.sql`.
5. **Ampliar histórico (2026) y crear DW (Solución 2):**
   ```powershell
   python solucion_01\scripts\generar_datos_masivos.py
   sqlcmd -S localhost -C -i solucion_01\scripts\poblar_datos_masivos.sql
   sqlcmd -S localhost -C -i solucion_02\scripts\base_dw.sql
   ```
   Luego ejecutar el paquete **SSIS** usando las consultas de `solucion_02/scripts/consultas_etl_ssis.sql`, procesar el cubo **SSAS** y abrir Power BI Desktop.
6. **Validar NoSQL y Big Data (Solución 3):**
   Ejecutar `solucion_03\scripts\mongodb.js` en MongoDB 9.0.4, correr `python solucion_03\scripts\benchmark_sqlserver_agregacion.py` y ejecutar `solucion_03\scripts\BlackCat_BigData_PySpark.ipynb` en WSL (`PySpark 4.3.0`) o Google Colab.

[Presentación Canva 🎯](https://canva.link/13bgqzh17ir68hp)
[BK demo](https://comunidadupnedu-my.sharepoint.com/:u:/r/personal/n00412386_upn_pe/_layouts/15/onedrive.aspx?id=%2Fpersonal%2Fn00412386%5Fupn%5Fpe%2FDocuments%2Fbdabd%2FBDABD%5FBlackCatDB%5FFULL%2Ebak&parent=%2Fpersonal%2Fn00412386%5Fupn%5Fpe%2FDocuments%2Fbdabd&share=cQrSHkhG%2DHrPTJvwykkGH8HfEgUC%2DRRjmpBhsDNcPI%2DzCGRQwg)
