USE msdb;
GO

-- =============================================================================
-- AUTOMATIZACIÓN DE RESPALDOS MEDIANTE SQL SERVER AGENT
-- Base de Datos: BDABD_BlackCatDB
-- Política: 
--   1. Respaldo Completo (FULL) semanal los Domingos a las 23:00 hrs.
--   2. Respaldo Diferencial (DIFF) diario de Lunes a Sábado a las 23:00 hrs.
-- =============================================================================

-- 1. Limpieza de trabajos previos con el mismo nombre si existieran
IF EXISTS (SELECT job_id FROM msdb.dbo.sysjobs WHERE name = 'Job_BlackCat_Backup_FULL_Semanal')
    EXEC sp_delete_job @job_name = 'Job_BlackCat_Backup_FULL_Semanal';

IF EXISTS (SELECT job_id FROM msdb.dbo.sysjobs WHERE name = 'Job_BlackCat_Backup_DIFF_Diario')
    EXEC sp_delete_job @job_name = 'Job_BlackCat_Backup_DIFF_Diario';
GO

-- =============================================================================
-- 2. CREACIÓN DEL TRABAJO: Respaldo Completo Semanal (FULL)
-- =============================================================================
EXEC sp_add_job
    @job_name = 'Job_BlackCat_Backup_FULL_Semanal',
    @enabled = 1,
    @description = 'Ejecuta el respaldo completo (FULL) de BDABD_BlackCatDB todos los domingos a las 23:00 hrs.';

EXEC sp_add_jobstep
    @job_name = 'Job_BlackCat_Backup_FULL_Semanal',
    @step_name = 'Paso 1: Generar Respaldo FULL',
    @subsystem = 'TSQL',
    @command = 'BACKUP DATABASE BDABD_BlackCatDB TO DISK = ''D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_FULL.bak'' WITH INIT, NAME = ''Respaldo Completo Semanal BlackCatDB'';',
    @retry_attempts = 3,
    @retry_interval = 5;

EXEC sp_add_schedule
    @schedule_name = 'Sched_FULL_Semanal_Domingo',
    @freq_type = 8,              -- 8 = Frecuencia semanal
    @freq_interval = 1,          -- 1 = Domingo
    @freq_recurrence_factor = 1,
    @active_start_time = 230000; -- 23:00:00 hrs

EXEC sp_attach_schedule
    @job_name = 'Job_BlackCat_Backup_FULL_Semanal',
    @schedule_name = 'Sched_FULL_Semanal_Domingo';

EXEC sp_add_jobserver
    @job_name = 'Job_BlackCat_Backup_FULL_Semanal';
GO

-- =============================================================================
-- 3. CREACIÓN DEL TRABAJO: Respaldo Diferencial Diario (DIFF)
-- =============================================================================
EXEC sp_add_job
    @job_name = 'Job_BlackCat_Backup_DIFF_Diario',
    @enabled = 1,
    @description = 'Ejecuta el respaldo diferencial (DIFF) de BDABD_BlackCatDB de lunes a sábado a las 23:00 hrs.';

EXEC sp_add_jobstep
    @job_name = 'Job_BlackCat_Backup_DIFF_Diario',
    @step_name = 'Paso 1: Generar Respaldo DIFF',
    @subsystem = 'TSQL',
    @command = 'BACKUP DATABASE BDABD_BlackCatDB TO DISK = ''D:\sistemas\2026-2\db_avanzadas_big_data\bdabd-black-cat\backups\BDABD_BlackCatDB_DIFF.bak'' WITH DIFFERENTIAL, INIT, NAME = ''Respaldo Diferencial Diario BlackCatDB'';',
    @retry_attempts = 3,
    @retry_interval = 5;

EXEC sp_add_schedule
    @schedule_name = 'Sched_DIFF_Diario_Lunes_Sabado',
    @freq_type = 8,              -- 8 = Frecuencia semanal
    @freq_interval = 126,        -- 126 = Lunes a Sábado (2+4+8+16+32+64)
    @freq_recurrence_factor = 1,
    @active_start_time = 230000; -- 23:00:00 hrs

EXEC sp_attach_schedule
    @job_name = 'Job_BlackCat_Backup_DIFF_Diario',
    @schedule_name = 'Sched_DIFF_Diario_Lunes_Sabado';

EXEC sp_add_jobserver
    @job_name = 'Job_BlackCat_Backup_DIFF_Diario';
GO

-- =============================================================================
-- 4. VERIFICACIÓN DE TRABAJOS REGISTRADOS EN MSDB
-- =============================================================================
SELECT job_id, name, enabled, description, date_created
FROM msdb.dbo.sysjobs
WHERE name LIKE 'Job_BlackCat_Backup_%';
GO
