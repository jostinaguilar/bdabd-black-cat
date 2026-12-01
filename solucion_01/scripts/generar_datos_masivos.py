# -*- coding: utf-8 -*-
"""
Generador Complementario de Datos Masivos Sintéticos para Black Cat (Etapa 2: Solucion 2 / BI / Spark)
Genera scripts/poblar_datos_masivos.sql con 6,000 pedidos complementarios (~40,000 registros)
SIN eliminar los 1,252 pedidos reales del 2025 cargados desde data_pedidos_2025.csv.
Fechas distribuidas entre Noviembre 2025 y Noviembre 2026 (anio comercial complementario).
"""

from datetime import datetime, timedelta
from pathlib import Path
import random
import mssql_python


CONN_STR = (
    "Server=localhost;"
    "Database=BDABD_BlackCatDB;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def obtener_offsets_desde_bd() -> dict:
    """Consulta los maximos IDs y DNI/RUC existentes en BDABD_BlackCatDB para anexar sin colisiones."""
    with mssql_python.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT DniRuc FROM Clientes;")
            docs_existentes = {str(r[0]).strip() for r in cur.fetchall()}

            offsets = {"docs_existentes": docs_existentes}
            consultas = {
                "cliente": "SELECT ISNULL(MAX(IdCliente), 0) FROM Clientes;",
                "cotizacion": "SELECT ISNULL(MAX(IdCotizacion), 0) FROM Cotizaciones;",
                "detalle": "SELECT ISNULL(MAX(IdDetalle), 0) FROM DetalleCotizaciones;",
                "pedido": "SELECT ISNULL(MAX(IdPedido), 0) FROM Pedidos;",
                "revision": "SELECT ISNULL(MAX(IdRevision), 0) FROM Revisiones;",
                "tarea": "SELECT ISNULL(MAX(IdTarea), 0) FROM Tareas;",
                "pago": "SELECT ISNULL(MAX(IdPago), 0) FROM Pagos;",
                "recibo": "SELECT ISNULL(MAX(IdRecibo), 0) FROM Recibos;",
                "comprobante": "SELECT ISNULL(MAX(IdComprobante), 0) FROM Comprobantes;",
            }
            for k, q in consultas.items():
                cur.execute(q)
                offsets[k] = int(cur.fetchone()[0])
            return offsets


def main():
    random.seed(42)
    offsets = obtener_offsets_desde_bd()

    # Fecha base actual (Noviembre 2026)
    base_date = datetime(2026, 11, 16, 12, 0, 0)

    print("Iniciando generacion de 6,000 pedidos complementarios (modo append sobre datos CSV 2025)...")
    
    # -------------------------------------------------------------------------
    # 1. CLIENTES (600 clientes: 40% Empresas, 60% Personas)
    # -------------------------------------------------------------------------
    empresas_base = [
        "Constructora e Inmobiliaria Los Andes", "Distribuidora Farmacéutica del Norte",
        "Minera Yanacocha Contratistas", "Agroindustrias San Antonio", "Transportes Cajamarca Express",
        "Clínica de Especialidades del Norte", "Hotel Costa del Sol Cajamarca", "Restaurante Campestre El Zarco",
        "Inversiones Comerciales Cumbe Mayo", "Colegio Privado San Ramón", "Automotriz del Valle",
        "Ferretería Industrial El Tornillo", "Consultora Tributaria & Legal Cajamarca", "Textiles del Norte",
        "Supermercados El Ahorro Cajamarca", "Servicios Petroleros y Mineros del Perú", "Agencia de Viajes Kuelap Tours",
        "Lácteos y Derivados Huacariz", "Seguridad Integral Los Halcones", "Grupo Empresarial San José",
        "Soluciones Informáticas Andinas", "Laboratorios BioSalud", "Vidriería y Aluminios El Reflejo",
        "Mueblería y Diseños Cajamarquinos", "Eventos y Banquetes Doña Julia", "Centro Odontológico San Lucas",
        "Importadora & Exportadora del Cumbe", "Cooperativa Agraria San Francisco", "Estudio Contable Mendoza & Asoc",
        "Notaría Pública Torres", "Gimnasio & Fitness Center Olimpo", "Pizzería y Pastas Nonna",
        "Empresa de Saneamiento y Obras Civiles", "Distribuidora de Bebidas Cajamarca", "Boutique & Moda Urbana"
    ]
    
    sufijos_empresa = ["S.A.C.", "S.R.L.", "E.I.R.L.", "S.A."]
    
    nombres_personas = [
        "Juan Carlos", "María Elena", "Jorge Luis", "Rosa Angélica", "Carlos Alberto",
        "Ana Patricia", "José Antonio", "Carmen Del Pilar", "Luis Fernando", "Diana Carolina",
        "Víctor Manuel", "Silvia Beatriz", "Pedro Francisco", "Claudia Milagros", "César Augusto",
        "Lucía Isabel", "Manuel Enrique", "Fiorella Janeth", "Miguel Ángel", "Patricia Raquel",
        "Edwin Geovanny", "Lorena Elizabeth", "Javier Orlando", "Vanessa Magaly", "Hugo Alexander",
        "Sonia Mirella", "Ricardo David", "Teresa Mercedes", "Julio César", "Mónica Esther"
    ]
    
    apellidos = [
        "Quiliche", "Quispe", "Rodríguez", "Mendoza", "Huamán", "Flores", "Sánchez",
        "García", "Paredes", "Cueva", "Rojas", "Díaz", "Castillo", "Torres", "Vásquez",
        "Ramos", "Espinoza", "López", "Gutiérrez", "Chávez", "Carranza", "Silva",
        "Tello", "Morales", "Ortiz", "Bravo", "Vargas", "Villanueva", "Pérez", "Cruz"
    ]
    
    calles_cajamarca = [
        "Av. Hoyos Rubio", "Jr. Dos de Mayo", "Av. Mario Urteaga", "Jr. Del Comercio",
        "Av. Vía de Evitamiento Sur", "Av. Vía de Evitamiento Norte", "Jr. Cruz de Piedra",
        "Jr. Tarapacá", "Av. El Maestro", "Jr. Amazonas", "Av. Chanchamayo", "Jr. Bellavista",
        "Av. San Martín", "Jr. Junín", "Av. Independencia", "Jr. Puno", "Av. Los Héroes"
    ]
    
    clientes = []
    # Evitar colision con DNI/RUC ya existentes del CSV 2025 y test previos
    ruc_set = {d for d in offsets["docs_existentes"] if len(d) == 11} | {'20601234567', '20509876543'}
    dni_set = {d for d in offsets["docs_existentes"] if len(d) == 8} | {'45678912', '46789123'}
    id_cliente_inicio = offsets["cliente"] + 1

    for i in range(id_cliente_inicio, id_cliente_inicio + 600):
        es_empresa = (random.random() < 0.40)
        telefono = f"9{random.randint(70000000, 89999999)}"
        direccion = f"{random.choice(calles_cajamarca)} {random.randint(100, 1850)}, Cajamarca"
        
        if es_empresa:
            tipo = 'EMPRESA'
            base_nombre = random.choice(empresas_base)
            sufijo = random.choice(sufijos_empresa)
            nombre = f"{base_nombre} {sufijo}"
            if len(nombre) > 140:
                nombre = nombre[:140]
            # Generar RUC 11 digitos que empiece por 20
            while True:
                ruc_cand = f"20{random.randint(400000000, 699999999)}"
                if ruc_cand not in ruc_set:
                    ruc_set.add(ruc_cand)
                    dni_ruc = ruc_cand
                    break
            slug = nombre.split()[0].lower().replace("&", "").replace(".", "")
            correo = f"contacto@{slug}{random.randint(1,99)}.pe"
        else:
            tipo = 'PERSONA'
            nom = f"{random.choice(nombres_personas)} {random.choice(apellidos)} {random.choice(apellidos)}"
            nombre = nom
            while True:
                dni_cand = f"{random.randint(40000000, 78999999)}"
                if dni_cand not in dni_set:
                    dni_set.add(dni_cand)
                    dni_ruc = dni_cand
                    break
            pnom = nom.split()[0].lower()
            pape = nom.split()[2].lower()
            correo = f"{pnom}.{pape}{random.randint(1,99)}@gmail.com"
            
        clientes.append({
            'IdCliente': i,
            'TipoCliente': tipo,
            'NombreRazonSocial': nombre.replace("'", "''"),
            'DniRuc': dni_ruc,
            'Telefono': telefono,
            'Correo': correo,
            'Direccion': direccion.replace("'", "''")
        })
        
    print(f"Total Clientes generados: {len(clientes)}")
    
    # -------------------------------------------------------------------------
    # 2. CATÁLOGO DE SERVICIOS (1 a 52, alineado a tabla Servicios real)
    # -------------------------------------------------------------------------
    servicios_precios = {
        # Impresión (1..16)
        1: 25.00, 2: 180.00, 3: 95.00, 4: 35.00, 5: 45.00, 6: 42.00, 7: 50.00, 8: 120.00,
        9: 65.00, 10: 110.00, 11: 12.00, 12: 450.00, 13: 28.00, 14: 320.00, 15: 85.00, 16: 850.00,
        # Audiovisual (17..26)
        17: 1200.00, 18: 850.00, 19: 450.00, 20: 350.00, 21: 400.00, 22: 650.00, 23: 950.00, 24: 300.00, 25: 500.00, 26: 280.00,
        # Diseño (27..36)
        27: 400.00, 28: 900.00, 29: 220.00, 30: 120.00, 31: 150.00, 32: 600.00, 33: 90.00, 34: 250.00, 35: 480.00, 36: 180.00,
        # Merchandising (37..52)
        37: 140.00, 38: 180.00, 39: 160.00, 40: 220.00, 41: 260.00, 42: 190.00, 43: 480.00, 44: 550.00,
        45: 85.00, 46: 1800.00, 47: 650.00, 48: 380.00, 49: 120.00, 50: 300.00, 51: 150.00, 52: 65.00
    }
    
    especificaciones_ejemplos = [
        "Material de alta resistencia, corte a medida y acabados reforzados.",
        "Resolución 4K, formato vertical para reels y horizontal para YouTube.",
        "Diseño vectorial en Adobe Illustrator con paleta cromática corporativa.",
        "Estampado serigráfico a dos colores sobre material textil seleccionado.",
        "Acabado plastificado mate con barniz sectorizado brillante.",
        "Estructura metálica resistente a intemperie con anclaje de seguridad.",
        "Edición digital con corrección de color y subtitulado dinámico.",
        "Impresión de alta fidelidad fotográfica en cama plana UV."
    ]
    
    # -------------------------------------------------------------------------
    # 3. PEDIDOS, COTIZACIONES, DETALLES, PAGOS, COMPROBANTES, TAREAS
    # -------------------------------------------------------------------------
    # Total de Pedidos objetivo: 6,000
    # Distribución de estados:
    # - CERRADO: 4,200 (70%)
    # - COMPLETADO: 600 (10%)
    # - EN_PROCESO: 600 (10%)
    # - PENDIENTE_ADELANTO: 300 (5%)
    # - CANCELADO: 300 (5%)
    
    estados_pedidos = (
        ['CERRADO'] * 4200 +
        ['COMPLETADO'] * 600 +
        ['EN_PROCESO'] * 600 +
        ['PENDIENTE_ADELANTO'] * 300 +
        ['CANCELADO'] * 300
    )
    random.shuffle(estados_pedidos)
    
    cotizaciones = []
    detalles = []
    pedidos = []
    revisiones = []
    tareas = []
    pagos = []
    recibos = []
    comprobantes = []
    
    id_cotizacion_seq = offsets["cotizacion"]
    id_detalle_seq = offsets["detalle"]
    id_pedido_seq = offsets["pedido"]
    id_revision_seq = offsets["revision"]
    id_tarea_seq = offsets["tarea"]
    id_pago_seq = offsets["pago"]
    id_recibo_seq = offsets["recibo"]
    id_comprobante_seq = offsets["comprobante"]
    
    metodos_pago = ['Transferencia BCP', 'Transferencia BBVA', 'Yape', 'Plin', 'Efectivo']
    
    # Generar los 6,000 pedidos
    total_pedidos = len(estados_pedidos)
    
    for idx, estado_pedido in enumerate(estados_pedidos):
        id_pedido_seq += 1
        id_cotizacion_seq += 1
        
        # Asignar cliente aleatorio (de los 600 clientes)
        cliente = random.choice(clientes)
        id_cliente = cliente['IdCliente']
        es_empresa = (cliente['TipoCliente'] == 'EMPRESA')
        
        # Asignar usuario vendedor (IdUsuario 1 es Admin/Ventas)
        id_usuario_cot = random.choice([1, 2, 3, 4])
        
        # Temporalidad según el estado:
        # CERRADO: distribuido entre -365 y -15 días
        # COMPLETADO: entre -25 y -2 días
        # EN_PROCESO: entre -20 y -1 días
        # PENDIENTE_ADELANTO: entre -8 y 0 días
        # CANCELADO: entre -360 y -5 días
        if estado_pedido == 'CERRADO':
            dias_atras = random.randint(15, 365)
        elif estado_pedido == 'COMPLETADO':
            dias_atras = random.randint(2, 25)
        elif estado_pedido == 'EN_PROCESO':
            dias_atras = random.randint(1, 20)
        elif estado_pedido == 'PENDIENTE_ADELANTO':
            dias_atras = random.randint(0, 8)
        else: # CANCELADO
            dias_atras = random.randint(5, 360)
            
        hora_random = timedelta(days=dias_atras, hours=random.randint(8, 18), minutes=random.randint(0, 59))
        fecha_pedido = base_date - hora_random
        fecha_cotizacion = fecha_pedido - timedelta(days=random.randint(1, 3))
        fecha_vigencia = fecha_cotizacion + timedelta(days=15)
        
        # Generar de 1 a 3 detalles para esta cotización
        num_items = random.choices([1, 2, 3], weights=[0.55, 0.35, 0.10])[0]
        servicios_elegidos = random.sample(list(servicios_precios.keys()), num_items)
        
        monto_total_pedido = 0.0
        detalles_de_este_pedido = []
        
        for id_serv in servicios_elegidos:
            id_detalle_seq += 1
            pu = servicios_precios[id_serv]
            # Cantidad según tipo de servicio
            if id_serv in range(17, 27): # Audiovisual
                cant = random.randint(1, 2)
            elif id_serv in range(27, 37): # Diseño
                cant = random.randint(1, 3)
            elif id_serv in range(1, 17): # Impresión
                cant = random.randint(1, 15)
            else: # Merch
                cant = random.randint(1, 10)
                
            subtotal = round(pu * cant, 2)
            monto_total_pedido += subtotal
            
            espec = random.choice(especificaciones_ejemplos)
            
            det_obj = {
                'IdDetalle': id_detalle_seq,
                'IdCotizacion': id_cotizacion_seq,
                'IdServicio': id_serv,
                'Cantidad': cant,
                'PrecioUnitario': pu,
                'Subtotal': subtotal,
                'Especificaciones': espec.replace("'", "''")
            }
            detalles.append(det_obj)
            detalles_de_este_pedido.append(det_obj)
            
        monto_total_pedido = round(monto_total_pedido, 2)
        
        # Registrar Cotización
        cotizaciones.append({
            'IdCotizacion': id_cotizacion_seq,
            'IdCliente': id_cliente,
            'IdUsuario': id_usuario_cot,
            'FechaEmision': fecha_cotizacion.strftime("%Y-%m-%d %H:%M:%S"),
            'FechaVigencia': fecha_vigencia.strftime("%Y-%m-%d %H:%M:%S"),
            'MontoTotal': monto_total_pedido,
            'Estado': 'APROBADA',
            'MotivoRechazo': 'NULL'
        })
        
        # Configurar campos de Pedido
        num_oc = f"OC-2026-{id_pedido_seq:05d}" if es_empresa else "NULL"
        
        if estado_pedido == 'CERRADO':
            duracion_dias = random.randint(4, 14)
            fecha_cierre = fecha_pedido + timedelta(days=duracion_dias)
            str_fecha_cierre = f"'{fecha_cierre.strftime('%Y-%m-%d %H:%M:%S')}'"
        else:
            fecha_cierre = None
            str_fecha_cierre = "NULL"
            
        pedidos.append({
            'IdPedido': id_pedido_seq,
            'IdCotizacion': id_cotizacion_seq,
            'FechaPedido': fecha_pedido.strftime("%Y-%m-%d %H:%M:%S"),
            'NumeroOrdenCompra': f"'{num_oc}'" if num_oc != "NULL" else "NULL",
            'MontoTotal': monto_total_pedido,
            'Estado': estado_pedido,
            'FechaCierre': str_fecha_cierre
        })
        
        # ---------------------------------------------------------------------
        # TAREAS Y REVISIONES (Regla: NUNCA en PENDIENTE_ADELANTO)
        # ---------------------------------------------------------------------
        if estado_pedido in ('EN_PROCESO', 'COMPLETADO', 'CERRADO'):
            # Crear revisiones en ~25% de los casos
            id_rev_asignada = "NULL"
            if random.random() < 0.25:
                id_revision_seq += 1
                fecha_env_rev = fecha_pedido + timedelta(days=2)
                fecha_resp_rev = fecha_env_rev + timedelta(days=1)
                revisiones.append({
                    'IdRevision': id_revision_seq,
                    'IdPedido': id_pedido_seq,
                    'NumeroIteracion': 1,
                    'FechaEnvio': fecha_env_rev.strftime("%Y-%m-%d %H:%M:%S"),
                    'FechaRespuesta': fecha_resp_rev.strftime("%Y-%m-%d %H:%M:%S"),
                    'ObservacionesCliente': 'Aprobado con ajustes menores de contraste',
                    'Aprobada': 1
                })
                id_rev_asignada = str(id_revision_seq)
            
            # Crear 1 tarea por cada detalle del pedido
            for d in detalles_de_este_pedido:
                id_tarea_seq += 1
                # Responsable según servicio:
                serv_id = d['IdServicio']
                if serv_id in range(17, 27):
                    id_resp = 3 # Carlos Huamán (Audiovisual)
                    tipo_tarea = 'SERVICIO'
                    desc = f"Producción y edición de servicio #{serv_id}"
                elif serv_id in range(27, 37):
                    id_resp = 2 # Valeria Mendoza (Diseño Gráfico)
                    tipo_tarea = 'SERVICIO'
                    desc = f"Diseño creativo de pieza publicitaria #{serv_id}"
                else:
                    id_resp = 4 # Jorge Quispe (Instalador / Impresión)
                    tipo_tarea = 'SERVICIO'
                    desc = f"Impresión, acabados y montaje de #{serv_id}"
                    
                fecha_asig = fecha_pedido + timedelta(hours=random.randint(2, 24))
                
                if estado_pedido in ('COMPLETADO', 'CERRADO'):
                    estado_tar = 'COMPLETADA'
                    dur = random.randint(2, 8)
                    fecha_ent = fecha_asig + timedelta(days=dur)
                else: # EN_PROCESO
                    estado_tar = random.choice(['EN_CURSO', 'PENDIENTE'])
                    # Para optimizacion_indices: que venza cerca de la fecha actual
                    dias_entrega = random.randint(-2, 7)
                    fecha_ent = base_date + timedelta(days=dias_entrega, hours=random.randint(9, 17))
                    
                tareas.append({
                    'IdTarea': id_tarea_seq,
                    'IdPedido': id_pedido_seq,
                    'IdDetalle': d['IdDetalle'],
                    'IdRevision': id_rev_asignada,
                    'IdUsuario': id_resp,
                    'Tipo': tipo_tarea,
                    'Descripcion': desc.replace("'", "''"),
                    'FechaAsignacion': fecha_asig.strftime("%Y-%m-%d %H:%M:%S"),
                    'FechaEntrega': fecha_ent.strftime("%Y-%m-%d %H:%M:%S"),
                    'Estado': estado_tar
                })
                
        # ---------------------------------------------------------------------
        # PAGOS Y RECIBOS
        # ---------------------------------------------------------------------
        # PENDIENTE_ADELANTO -> 0 pagos
        # EN_PROCESO -> 1 pago de ADELANTO (50%)
        # COMPLETADO / CERRADO -> 2 pagos (ADELANTO 50% + SALDO 50%)
        # CANCELADO -> 0 o 1 pago ANULADO
        if estado_pedido == 'EN_PROCESO':
            id_pago_seq += 1
            monto_adelanto = round(monto_total_pedido * 0.50, 2)
            metodo = random.choice(metodos_pago)
            fecha_pago1 = fecha_pedido + timedelta(hours=random.randint(1, 12))
            
            pagos.append({
                'IdPago': id_pago_seq,
                'IdPedido': id_pedido_seq,
                'Descripcion': 'Pago inicial de anticipo 50%',
                'TipoPago': 'ADELANTO',
                'Monto': monto_adelanto,
                'MetodoPago': metodo,
                'FechaPago': fecha_pago1.strftime("%Y-%m-%d %H:%M:%S"),
                'Estado': 'REGISTRADO',
                'MotivoAnulacion': 'NULL',
                'FechaAnulacion': 'NULL'
            })
            
            id_recibo_seq += 1
            recibos.append({
                'IdRecibo': id_recibo_seq,
                'IdPago': id_pago_seq,
                'NumeroRecibo': f"REC-2026-{id_recibo_seq:06d}",
                'FechaEmision': fecha_pago1.strftime("%Y-%m-%d %H:%M:%S")
            })
            
        elif estado_pedido in ('COMPLETADO', 'CERRADO'):
            # Adelanto 50%
            id_pago_seq += 1
            monto_adelanto = round(monto_total_pedido * 0.50, 2)
            monto_saldo = round(monto_total_pedido - monto_adelanto, 2)
            metodo1 = random.choice(metodos_pago)
            fecha_pago1 = fecha_pedido + timedelta(hours=random.randint(1, 12))
            
            pagos.append({
                'IdPago': id_pago_seq,
                'IdPedido': id_pedido_seq,
                'Descripcion': 'Pago inicial de anticipo 50%',
                'TipoPago': 'ADELANTO',
                'Monto': monto_adelanto,
                'MetodoPago': metodo1,
                'FechaPago': fecha_pago1.strftime("%Y-%m-%d %H:%M:%S"),
                'Estado': 'REGISTRADO',
                'MotivoAnulacion': 'NULL',
                'FechaAnulacion': 'NULL'
            })
            
            id_recibo_seq += 1
            recibos.append({
                'IdRecibo': id_recibo_seq,
                'IdPago': id_pago_seq,
                'NumeroRecibo': f"REC-{fecha_pago1.year}-{id_recibo_seq:06d}",
                'FechaEmision': fecha_pago1.strftime("%Y-%m-%d %H:%M:%S")
            })
            
            # Saldo 50%
            id_pago_seq += 1
            metodo2 = random.choice(metodos_pago)
            if estado_pedido == 'CERRADO':
                fecha_pago2 = fecha_cierre
            else:
                fecha_pago2 = fecha_pedido + timedelta(days=random.randint(3, 10))
                
            pagos.append({
                'IdPago': id_pago_seq,
                'IdPedido': id_pedido_seq,
                'Descripcion': 'Liquidación de saldo final 50%',
                'TipoPago': 'SALDO',
                'Monto': monto_saldo,
                'MetodoPago': metodo2,
                'FechaPago': fecha_pago2.strftime("%Y-%m-%d %H:%M:%S"),
                'Estado': 'REGISTRADO',
                'MotivoAnulacion': 'NULL',
                'FechaAnulacion': 'NULL'
            })
            
            id_recibo_seq += 1
            recibos.append({
                'IdRecibo': id_recibo_seq,
                'IdPago': id_pago_seq,
                'NumeroRecibo': f"REC-{fecha_pago2.year}-{id_recibo_seq:06d}",
                'FechaEmision': fecha_pago2.strftime("%Y-%m-%d %H:%M:%S")
            })
            
            # Comprobante electrónico (Factura o Boleta)
            id_comprobante_seq += 1
            tipo_comp = 'FACTURA' if es_empresa else 'BOLETA'
            serie = 'F001' if es_empresa else 'B001'
            num_comp = f"{serie}-{id_comprobante_seq:08d}"
            
            valor_venta = round(monto_total_pedido / 1.18, 2)
            igv = round(monto_total_pedido - valor_venta, 2)
            
            comprobantes.append({
                'IdComprobante': id_comprobante_seq,
                'IdPedido': id_pedido_seq,
                'TipoComprobante': tipo_comp,
                'NumeroComprobante': num_comp,
                'FechaEmision': fecha_pago2.strftime("%Y-%m-%d %H:%M:%S"),
                'ValorVenta': valor_venta,
                'IGV': igv,
                'MontoTotal': monto_total_pedido
            })
            
        elif estado_pedido == 'CANCELADO':
            if random.random() < 0.3:
                id_pago_seq += 1
                pagos.append({
                    'IdPago': id_pago_seq,
                    'IdPedido': id_pedido_seq,
                    'Descripcion': 'Anticipo reembolsado por anulación',
                    'TipoPago': 'ADELANTO',
                    'Monto': round(monto_total_pedido * 0.50, 2),
                    'MetodoPago': 'Transferencia BCP',
                    'FechaPago': fecha_pedido.strftime("%Y-%m-%d %H:%M:%S"),
                    'Estado': 'ANULADO',
                    'MotivoAnulacion': "'Cancelación de pedido por mutuo acuerdo'",
                    'FechaAnulacion': f"'{(fecha_pedido + timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')}'"
                })

    # -------------------------------------------------------------------------
    # 4. COTIZACIONES ADICIONALES (Rechazadas, Vencidas, Borrador)
    # -------------------------------------------------------------------------
    for st, cant in [('RECHAZADA', 150), ('VENCIDA', 100), ('BORRADOR', 50)]:
        for _ in range(cant):
            id_cotizacion_seq += 1
            cliente = random.choice(clientes)
            id_cliente = cliente['IdCliente']
            dias_atras = random.randint(10, 360)
            fecha_cot = base_date - timedelta(days=dias_atras)
            fecha_vig = fecha_cot + timedelta(days=15)
            
            # 1 detalle
            id_detalle_seq += 1
            serv_id = random.choice(list(servicios_precios.keys()))
            pu = servicios_precios[serv_id]
            c_cant = random.randint(1, 3)
            subt = round(pu * c_cant, 2)
            
            detalles.append({
                'IdDetalle': id_detalle_seq,
                'IdCotizacion': id_cotizacion_seq,
                'IdServicio': serv_id,
                'Cantidad': c_cant,
                'PrecioUnitario': pu,
                'Subtotal': subt,
                'Especificaciones': "Cotización preliminar no confirmada"
            })
            
            motivo = "'Presupuesto excedido por el cliente'" if st == 'RECHAZADA' else "NULL"
            cotizaciones.append({
                'IdCotizacion': id_cotizacion_seq,
                'IdCliente': id_cliente,
                'IdUsuario': 1,
                'FechaEmision': fecha_cot.strftime("%Y-%m-%d %H:%M:%S"),
                'FechaVigencia': fecha_vig.strftime("%Y-%m-%d %H:%M:%S"),
                'MontoTotal': subt,
                'Estado': st,
                'MotivoRechazo': motivo
            })
            
    print(f"Resumen de registros generados:")
    print(f"- Clientes: {len(clientes)}")
    print(f"- Cotizaciones: {len(cotizaciones)}")
    print(f"- DetalleCotizaciones: {len(detalles)}")
    print(f"- Pedidos: {len(pedidos)}")
    print(f"- Revisiones: {len(revisiones)}")
    print(f"- Tareas: {len(tareas)}")
    print(f"- Pagos: {len(pagos)}")
    print(f"- Recibos: {len(recibos)}")
    print(f"- Comprobantes: {len(comprobantes)}")
    
    # -------------------------------------------------------------------------
    # 5. ESCRITURA EN ARCHIVO SQL POR LOTES (MODO COMPLEMENTARIO SIN BORRAR 2025)
    # -------------------------------------------------------------------------
    sql_path = Path(__file__).resolve().parent / "poblar_datos_masivos.sql"
    print(f"Escribiendo script SQL en {sql_path}...")
    
    with open(sql_path, "w", encoding="utf-8") as f:
        f.write("-- =============================================================================\n")
        f.write("-- SCRIPT DE POBLACIÓN COMPLEMENTARIA MASIVA DE DATOS: BLACK CAT (2025-2026)\n")
        f.write("-- Base de Datos: BDABD_BlackCatDB\n")
        f.write(f"-- Fecha de generación: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"-- Volumen adicional: 6,000 Pedidos, ~{len(cotizaciones)} Cotizaciones, ~{len(pagos)} Pagos, ~{len(tareas)} Tareas\n")
        f.write("-- Conserva los 1,252 pedidos reales del CSV 2025 ya cargados en Solucion 1.\n")
        f.write("-- =============================================================================\n\n")
        f.write("USE BDABD_BlackCatDB;\nGO\n\n")
        f.write("SET NOCOUNT ON;\nGO\n\n")
        
        # Desactivar triggers
        f.write("-- 1. Desactivación temporal de triggers para optimizar inserción masiva\n")
        f.write("ALTER TABLE Clientes DISABLE TRIGGER ALL;\n")
        f.write("ALTER TABLE Pedidos DISABLE TRIGGER ALL;\n")
        f.write("ALTER TABLE Pagos DISABLE TRIGGER ALL;\n")
        f.write("ALTER TABLE Tareas DISABLE TRIGGER ALL;\nGO\n\n")
        
        # Helper para escribir inserts en lotes
        def write_batches(table_name, columns, rows_data, format_row_fn, batch_size=800):
            f.write(f"-- Inserción en {table_name} ({len(rows_data)} registros)\n")
            f.write(f"SET IDENTITY_INSERT {table_name} ON;\nGO\n")
            
            for i in range(0, len(rows_data), batch_size):
                chunk = rows_data[i:i+batch_size]
                f.write(f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES\n")
                lines = [format_row_fn(r) for r in chunk]
                f.write(",\n".join(lines))
                f.write(";\nGO\n\n")
                
            f.write(f"SET IDENTITY_INSERT {table_name} OFF;\nGO\n\n")
            
        # 1. Clientes
        write_batches(
            "Clientes",
            ["IdCliente", "TipoCliente", "NombreRazonSocial", "DniRuc", "Telefono", "Correo", "Direccion"],
            clientes,
            lambda r: f"({r['IdCliente']}, '{r['TipoCliente']}', N'{r['NombreRazonSocial']}', '{r['DniRuc']}', '{r['Telefono']}', '{r['Correo']}', N'{r['Direccion']}')"
        )
        
        # 2. Cotizaciones
        write_batches(
            "Cotizaciones",
            ["IdCotizacion", "IdCliente", "IdUsuario", "FechaEmision", "FechaVigencia", "MontoTotal", "Estado", "MotivoRechazo"],
            cotizaciones,
            lambda r: f"({r['IdCotizacion']}, {r['IdCliente']}, {r['IdUsuario']}, '{r['FechaEmision']}', '{r['FechaVigencia']}', {r['MontoTotal']:.2f}, '{r['Estado']}', {r['MotivoRechazo']})"
        )
        
        # 3. DetalleCotizaciones
        write_batches(
            "DetalleCotizaciones",
            ["IdDetalle", "IdCotizacion", "IdServicio", "Cantidad", "PrecioUnitario", "Subtotal", "Especificaciones"],
            detalles,
            lambda r: f"({r['IdDetalle']}, {r['IdCotizacion']}, {r['IdServicio']}, {r['Cantidad']}, {r['PrecioUnitario']:.2f}, {r['Subtotal']:.2f}, N'{r['Especificaciones']}')"
        )
        
        # 4. Pedidos
        write_batches(
            "Pedidos",
            ["IdPedido", "IdCotizacion", "FechaPedido", "NumeroOrdenCompra", "MontoTotal", "Estado", "FechaCierre"],
            pedidos,
            lambda r: f"({r['IdPedido']}, {r['IdCotizacion']}, '{r['FechaPedido']}', {r['NumeroOrdenCompra']}, {r['MontoTotal']:.2f}, '{r['Estado']}', {r['FechaCierre']})"
        )
        
        # 5. Revisiones
        if revisiones:
            write_batches(
                "Revisiones",
                ["IdRevision", "IdPedido", "NumeroIteracion", "FechaEnvio", "FechaRespuesta", "ObservacionesCliente", "Aprobada"],
                revisiones,
                lambda r: f"({r['IdRevision']}, {r['IdPedido']}, {r['NumeroIteracion']}, '{r['FechaEnvio']}', '{r['FechaRespuesta']}', N'{r['ObservacionesCliente']}', {r['Aprobada']})"
            )
            
        # 6. Tareas
        if tareas:
            write_batches(
                "Tareas",
                ["IdTarea", "IdPedido", "IdDetalle", "IdRevision", "IdUsuario", "Tipo", "Descripcion", "FechaAsignacion", "FechaEntrega", "Estado"],
                tareas,
                lambda r: f"({r['IdTarea']}, {r['IdPedido']}, {r['IdDetalle']}, {r['IdRevision']}, {r['IdUsuario']}, '{r['Tipo']}', N'{r['Descripcion']}', '{r['FechaAsignacion']}', '{r['FechaEntrega']}', '{r['Estado']}')"
            )
            
        # 7. Pagos
        if pagos:
            write_batches(
                "Pagos",
                ["IdPago", "IdPedido", "Descripcion", "TipoPago", "Monto", "MetodoPago", "FechaPago", "Estado", "MotivoAnulacion", "FechaAnulacion"],
                pagos,
                lambda r: f"({r['IdPago']}, {r['IdPedido']}, N'{r['Descripcion']}', '{r['TipoPago']}', {r['Monto']:.2f}, '{r['MetodoPago']}', '{r['FechaPago']}', '{r['Estado']}', {r['MotivoAnulacion']}, {r['FechaAnulacion']})"
            )
            
        # 8. Recibos
        if recibos:
            write_batches(
                "Recibos",
                ["IdRecibo", "IdPago", "NumeroRecibo", "FechaEmision"],
                recibos,
                lambda r: f"({r['IdRecibo']}, {r['IdPago']}, '{r['NumeroRecibo']}', '{r['FechaEmision']}')"
            )
            
        # 9. Comprobantes
        if comprobantes:
            write_batches(
                "Comprobantes",
                ["IdComprobante", "IdPedido", "TipoComprobante", "NumeroComprobante", "FechaEmision", "ValorVenta", "IGV", "MontoTotal"],
                comprobantes,
                lambda r: f"({r['IdComprobante']}, {r['IdPedido']}, '{r['TipoComprobante']}', '{r['NumeroComprobante']}', '{r['FechaEmision']}', {r['ValorVenta']:.2f}, {r['IGV']:.2f}, {r['MontoTotal']:.2f})"
            )
            
        # Reactivar triggers
        f.write("-- =============================================================================\n")
        f.write("-- 3. Reactivación de triggers de integridad y auditoría\n")
        f.write("-- =============================================================================\n")
        f.write("ALTER TABLE Clientes ENABLE TRIGGER ALL;\n")
        f.write("ALTER TABLE Pedidos ENABLE TRIGGER ALL;\n")
        f.write("ALTER TABLE Pagos ENABLE TRIGGER ALL;\n")
        f.write("ALTER TABLE Tareas ENABLE TRIGGER ALL;\nGO\n\n")
        
        # Resumen de verificación
        f.write("-- 4. Verificación de conteo final de registros en BDABD_BlackCatDB\n")
        f.write("SELECT 'Clientes' AS Tabla, COUNT(*) AS TotalRegistros FROM Clientes\nUNION ALL\n")
        f.write("SELECT 'Cotizaciones', COUNT(*) FROM Cotizaciones\nUNION ALL\n")
        f.write("SELECT 'DetalleCotizaciones', COUNT(*) FROM DetalleCotizaciones\nUNION ALL\n")
        f.write("SELECT 'Pedidos', COUNT(*) FROM Pedidos\nUNION ALL\n")
        f.write("SELECT 'Revisiones', COUNT(*) FROM Revisiones\nUNION ALL\n")
        f.write("SELECT 'Tareas', COUNT(*) FROM Tareas\nUNION ALL\n")
        f.write("SELECT 'Pagos', COUNT(*) FROM Pagos\nUNION ALL\n")
        f.write("SELECT 'Recibos', COUNT(*) FROM Recibos\nUNION ALL\n")
        f.write("SELECT 'Comprobantes', COUNT(*) FROM Comprobantes;\nGO\n")

    print(f"Generación finalizada exitosamente.")

if __name__ == "__main__":
    main()
