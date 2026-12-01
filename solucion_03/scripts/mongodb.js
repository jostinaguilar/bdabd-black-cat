// =============================================================================
// COLECCIÓN: EspecificacionesDetalleCotizaciones (MongoDB)
// Base de Datos: BDABD_BlackCatDB
// Caso de Negocio: Gestión de especificaciones técnicas semiestructuradas
//                 para la agencia de publicidad Black Cat.
// =============================================================================

use BDABD_BlackCatDB;

// Limpiar la colección si ya existía para permitir pruebas limpias y repetibles
db.EspecificacionesDetalleCotizaciones.drop();

// =============================================================================
// 0. VALIDACIÓN DE ESQUEMA POLIMÓRFICO ($jsonSchema) - Cumplimiento RF-05
// Garantiza estructura base obligatoria mientras 'especificaciones' permanece
// abierta (polimórfica) para cada categoría creativa.
// =============================================================================
db.createCollection("EspecificacionesDetalleCotizaciones", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: [
        "id_detalle",
        "id_cotizacion",
        "id_pedido",
        "id_servicio",
        "categoria",
        "servicio",
        "cliente",
        "especificaciones",
        "estado_produccion",
        "fecha_creacion"
      ],
      properties: {
        id_detalle: { bsonType: ["int", "long", "double"] },
        id_cotizacion: { bsonType: ["int", "long", "double"] },
        id_pedido: { bsonType: ["int", "long", "double"] },
        id_servicio: { bsonType: ["int", "long", "double"] },
        categoria: {
          enum: [
            "Impresión Publicitaria",
            "Producción Audiovisual",
            "Diseño Gráfico",
            "Merchandising"
          ]
        },
        servicio: { bsonType: "string", minLength: 3 },
        cliente: { bsonType: "string", minLength: 2 },
        especificaciones: {
          bsonType: "object",
          minProperties: 1
        },
        estado_produccion: {
          enum: [
            "EN_COLA",
            "EN_EDICION",
            "EN_PRODUCCION",
            "EN_MONTAJE",
            "APROBADO",
            "FINALIZADO"
          ]
        },
        fecha_creacion: { bsonType: "date" }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

// =============================================================================
// 1. CREATE (Inserción de documentos semiestructurados heterogéneos)
// =============================================================================

db.EspecificacionesDetalleCotizaciones.insertMany([
  // ---------------------------------------------------------------------------
  // Documento 1: Impresión Publicitaria (Lona Frontlight Gigante)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 1,
    "id_cotizacion": 1,
    "id_pedido": 1,
    "id_servicio": 1,
    "categoria": "Impresión Publicitaria",
    "servicio": "Banner y Gigantografías en Lona Frontlit",
    "cliente": "Inversiones Retail del Norte S.A.C.",
    "especificaciones": {
      "tipo_material": "Lona Frontlight 13oz brillante",
      "dimensiones": {
        "ancho_metros": 8.0,
        "alto_metros": 3.5,
        "area_total_m2": 28.0
      },
      "resolucion_dpi": 1440,
      "tipo_tinta": "Solvente de alta resistencia UV",
      "acabados": [
        "Termosellado perimetral con refuerzo",
        "Ojalillos metálicos cada 50 cm",
        "Bolsillos tubulares superior e inferior"
      ],
      "requiere_instalacion": true,
      "detalles_instalacion": {
        "altura_montaje_metros": 6.0,
        "tipo_superficie": "Estructura metálica existente",
        "requiere_andamio": true
      }
    },
    "estado_produccion": "EN_COLA",
    "fecha_creacion": new Date("2026-11-01T09:30:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 2: Producción Audiovisual (Video para Redes Sociales)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 2,
    "id_cotizacion": 1,
    "id_pedido": 1,
    "id_servicio": 19,
    "categoria": "Producción Audiovisual",
    "servicio": "Pack de 5 Reels / TikToks para Redes Sociales",
    "cliente": "Inversiones Retail del Norte S.A.C.",
    "especificaciones": {
      "cantidad_videos": 5,
      "duracion_segundos_promedio": 30,
      "relacion_aspecto": "9:16 (Vertical)",
      "resolucion": "4K (2160x3840)",
      "fps": 60,
      "locucion": {
        "requerida": true,
        "tipo_voz": "Femenina juvenil enérgica",
        "idioma": "Español neutro"
      },
      "musicalizacion": "Pistas con licencia comercial exclusiva de Artlist",
      "entregables": [
        "Master ProRes 422",
        "Copia web optimizada en H.264 (.mp4)",
        "Miniatura de portada diseñada (.png)"
      ],
      "incluye_subtitulos_dinamicos": true,
      "animacion_grafica": "Lower thirds y llamadas a la acción con motion graphics"
    },
    "estado_produccion": "EN_EDICION",
    "fecha_creacion": new Date("2026-11-02T10:15:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 3: Merchandising (Polos Corporativos Estampados)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 3,
    "id_cotizacion": 2,
    "id_pedido": 2,
    "id_servicio": 41,
    "categoria": "Merchandising",
    "servicio": "Polos Publicitarios en Algodón con Estampado Serigráfico",
    "cliente": "Constructora e Inmobiliaria Horizonte S.R.L.",
    "especificaciones": {
      "material": "Algodón Jersey 30/1 peinado 100% reactivo",
      "color_tela": "Azul marino corporativo (Pantone 289 C)",
      "tipo_estampado": "Serigrafía textil plastisol al tacto cero",
      "posiciones_estampado": [
        "Pecho izquierdo (Logo institucional 8x8 cm a 2 colores)",
        "Espalda superior (Eslogan corporativo 28x10 cm a 1 color)"
      ],
      "distribucion_tallas": {
        "S": 24,
        "M": 60,
        "L": 48,
        "XL": 12
      },
      "total_unidades": 144,
      "empaque": "Bolsa individual de polipropileno transparente sellada con adhesivo"
    },
    "estado_produccion": "FINALIZADO",
    "fecha_creacion": new Date("2026-11-03T11:45:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 4: Letrero Corpóreo con Iluminación LED (Montaje Exterior)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 4,
    "id_cotizacion": 3,
    "id_pedido": 3,
    "id_servicio": 16,
    "categoria": "Impresión Publicitaria",
    "servicio": "Letreros Corpóreos con Iluminación LED",
    "cliente": "Clínica de Especialidades del Norte",
    "especificaciones": {
      "material_letras": "Acrílico frontal de 3mm con cantos en acero inoxidable",
      "tipo_iluminacion": "Módulos LED Samsung IP67 resistentes al agua y polvo",
      "temperatura_color_kelvin": 6500,
      "transformador": "Fuente de poder conmutada 12V / 30A industrial",
      "dimensiones_fachada": {
        "ancho_metros": 6.5,
        "alto_letras_cm": 45.0,
        "profundidad_relieve_cm": 8.0
      },
      "garantia_meses": 24,
      "requiere_instalacion": true,
      "detalles_instalacion": {
        "altura_montaje_metros": 8.5,
        "tipo_superficie": "Fachada de porcelanato sobre muro de concreto",
        "requiere_permiso_municipal": true,
        "requiere_andamio": true
      }
    },
    "estado_produccion": "EN_MONTAJE",
    "fecha_creacion": new Date("2026-11-04T14:20:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 5: Diseño Gráfico (Identidad Visual y Manual de Marca)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 5,
    "id_cotizacion": 4,
    "id_pedido": 4,
    "id_servicio": 28,
    "categoria": "Diseño Gráfico",
    "servicio": "Manual de Marca e Identidad Visual Completa",
    "cliente": "Restaurante Campestre El Zarco S.A.",
    "especificaciones": {
      "entregables_vectoriales": [
        "Logotipo principal y versiones secundarias (.ai, .svg, .eps)",
        "Paleta cromática con equivalencias Pantone, CMYK, RGB y HEX",
        "Guía de tipografías corporativas licenciadas",
        "Patrones gráficos (patterns) e iconografía personalizada"
      ],
      "manual_paginas": 42,
      "formato_manual": "PDF interactivo de alta resolución para imprenta y digital",
      "aplicaciones_disenadas": [
        "Carta menú plastificada formato A4",
        "Individuales de mesa desechables",
        "Uniformes para mozos y cocineros",
        "Rotulación de furgoneta de delivery"
      ],
      "iteraciones_incluidas": 3,
      "derechos_de_autor": "Cesión patrimonial total al cliente con registro en Indecopi"
    },
    "estado_produccion": "APROBADO",
    "fecha_creacion": new Date("2026-11-05T16:00:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 6: Producción Audiovisual (Transmisión en Vivo Multicámara)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 6,
    "id_cotizacion": 5,
    "id_pedido": 5,
    "id_servicio": 23,
    "categoria": "Producción Audiovisual",
    "servicio": "Transmisión en Vivo Multicámara (Live Streaming)",
    "cliente": "Colegio Privado San Ramón",
    "especificaciones": {
      "evento": "Ceremonia de Graduación y Clausura 2026",
      "duracion_horas": 4.5,
      "equipamiento_tecnico": {
        "camaras": 3,
        "tipo_camaras": "Sony FX3 con lentes zoom serie G Master",
        "switch_video": "Blackmagic ATEM Mini Extreme ISO",
        "microfonia": "4 micrófonos inalámbricos de mano Shure BLX24/PG58",
        "consola_audio": "Behringer X Air XR18 digital"
      },
      "plataformas_emision": ["Facebook Live", "YouTube Live"],
      "redundancia_internet": "Enlace bonding 4G dual (Claro + Movistar) de 50 Mbps subida",
      "grabacion_master": "Grabación ISO de cada cámara por separado en SSD NVMe"
    },
    "estado_produccion": "EN_COLA",
    "fecha_creacion": new Date("2026-11-06T08:00:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 7: Merchandising (Agendas Ejecutivas en Biocuero)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 7,
    "id_cotizacion": 6,
    "id_pedido": 6,
    "id_servicio": 46,
    "categoria": "Merchandising",
    "servicio": "Agendas Corporativas Personalizadas en Biocuero",
    "cliente": "Minera Yanacocha Contratistas",
    "especificaciones": {
      "tapa": "Biocuero italiano acolchado con costura perimetral al tono",
      "grabado": "Bajo relieve con termoimpresión y placa metálica resinada",
      "formato": "B5 (17.5 x 24.5 cm)",
      "interiores": {
        "hojas": 200,
        "papel": "Bond crema ecológico de 80 gramos suave",
        "impresion": "2 colores con planificador mensual y mapa de rutas",
        "insertos": "4 hojas satinadas a full color con reseña institucional"
      },
      "accesorios": [
        "Cinta separadora de seda con logotipo tejido",
        "Bolsillo portadocumentos interior trasero",
        "Elástico de cierre de alta tensión",
        "Porta lapicero elástico lateral"
      ],
      "cantidad_total": 200
    },
    "estado_produccion": "EN_PRODUCCION",
    "fecha_creacion": new Date("2026-11-07T12:30:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 8: Impresión Publicitaria (Señaléticas Corporativas en Celtex)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 8,
    "id_cotizacion": 7,
    "id_pedido": 7,
    "id_servicio": 13,
    "categoria": "Impresión Publicitaria",
    "servicio": "Señaléticas Corporativas y de Seguridad en Celtex",
    "cliente": "Automotriz del Valle S.A.C.",
    "especificaciones": {
      "sustrato": "Placa de PVC Celtex espumado de 5 mm de espesor",
      "acabado_grafico": "Vinil autoadhesivo laminado mate con filtro UV",
      "cumplimiento_normativo": "Norma Técnica Peruana NTP 399.010-1 (Colores y formas de seguridad)",
      "partidas": [
        { "tipo": "Salida de Emergencia (Fotoluminiscente)", "medida": "30x20 cm", "cantidad": 15 },
        { "tipo": "Extintor de Incendios PQS", "medida": "20x20 cm", "cantidad": 10 },
        { "tipo": "Riesgo Eléctrico / Alta Tensión", "medida": "30x20 cm", "cantidad": 8 },
        { "tipo": "Uso Obligatorio de EPP (Casco y Botas)", "medida": "40x30 cm", "cantidad": 6 }
      ],
      "fijacion": "Cinta doble contacto 3M VHB de alta adherencia industrial"
    },
    "estado_produccion": "FINALIZADO",
    "fecha_creacion": new Date("2026-11-08T15:10:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 9: Producción Audiovisual (Fotografía de Producto para E-Commerce)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 9,
    "id_cotizacion": 8,
    "id_pedido": 8,
    "id_servicio": 20,
    "categoria": "Producción Audiovisual",
    "servicio": "Fotografía Profesional de Producto para Catálogo / E-commerce",
    "cliente": "Lácteos y Derivados Huacariz",
    "especificaciones": {
      "productos_a_fotografiar": [
        "Queso tipo suizo en molde y cuñas",
        "Mantequilla tradicional y con sal",
        "Manjar blanco en pote de vidrio y manga pastelera",
        "Yogurt natural y saborizado en botella"
      ],
      "total_tomas_finales": 24,
      "iluminacion": "Flashes de estudio Profoto con softbox difusores octogonales",
      "estilismo_culinario": {
        "incluye_food_stylist": true,
        "props_escenografia": "Tablas de madera rústica, espigas de trigo y frutas frescas"
      },
      "retoque_digital": [
        "Trazado y recorte de silueta (fondo blanco puro RGB 255,255,255)",
        "Sombra natural generada digitalmente",
        "Limpieza de imperfecciones en envases"
      ],
      "formatos_entrega": ["TIFF 16-bit sin compresión", "WebP optimizado para web 2000x2000px"]
    },
    "estado_produccion": "EN_EDICION",
    "fecha_creacion": new Date("2026-11-09T17:40:00Z")
  },

  // ---------------------------------------------------------------------------
  // Documento 10: Diseño Gráfico (Packaging y Empaques Personalizados)
  // ---------------------------------------------------------------------------
  {
    "id_detalle": 10,
    "id_cotizacion": 9,
    "id_pedido": 9,
    "id_servicio": 35,
    "categoria": "Diseño Gráfico",
    "servicio": "Diseño de Packaging y Empaques Personalizados",
    "cliente": "Agroindustrias San Antonio E.I.R.L.",
    "especificaciones": {
      "tipo_empaque": "Caja automontable para exportación de café gourmet",
      "material_troquel": "Cartulina Folding de 350g con cara blanca interior",
      "dimensiones_caja": {
        "ancho_cm": 12.0,
        "alto_cm": 22.0,
        "fuelle_cm": 8.0
      },
      "acabados_especiales": [
        "Plastificado mate tacto sedoso (Soft Touch)",
        "Sectorizado UV brillante en logo",
        "Hot stamping dorado en sello de origen Cajamarca"
      ],
      "entregables": [
        "Línea de troquel vectorial (.dxf / .ai) a escala 1:1 con sangrado",
        "Artes finales en CMYK listos para CTP (Computer to Plate)",
        "Mockup fotorrealista 3D en 3 ángulos para previsualización"
      ]
    },
    "estado_produccion": "APROBADO",
    "fecha_creacion": new Date("2026-11-10T11:00:00Z")
  }
]);

// =============================================================================
// 2. READ (Consultas simples, filtros anidados y agregaciones)
// =============================================================================

// 2.1 Consulta simple: Ver todos los documentos de Producción Audiovisual
print("\n--- 2.1 Servicios de Producción Audiovisual ---");
db.EspecificacionesDetalleCotizaciones.find(
  { "categoria": "Producción Audiovisual" },
  { "id_detalle": 1, "servicio": 1, "cliente": 1, "estado_produccion": 1, "_id": 0 }
);

// 2.2 Consulta por campo anidado: Servicios que requieren instalación física
print("\n--- 2.2 Servicios que requieren instalación física en sitio ---");
db.EspecificacionesDetalleCotizaciones.find(
  { "especificaciones.requiere_instalacion": true },
  { 
    "servicio": 1, 
    "cliente": 1, 
    "altura": "$especificaciones.detalles_instalacion.altura_montaje_metros",
    "andamio": "$especificaciones.detalles_instalacion.requiere_andamio",
    "_id": 0 
  }
);

// 2.3 Consulta por elemento dentro de un arreglo: Servicios con ojalillos metálicos
print("\n--- 2.3 Servicios con acabado de ojalillos perimetrales ---");
db.EspecificacionesDetalleCotizaciones.find(
  { "especificaciones.acabados": "Ojalillos metálicos cada 50 cm" },
  { "servicio": 1, "cliente": 1, "especificaciones.dimensiones": 1, "_id": 0 }
);

// 2.4 Agregación (GROUP BY): Conteo de especificaciones técnicas por categoría
print("\n--- 2.4 Resumen de especificaciones registradas por categoría ---");
db.EspecificacionesDetalleCotizaciones.aggregate([
  {
    $group: {
      _id: "$categoria",
      total_servicios: { $sum: 1 },
      servicios: { $push: "$servicio" }
    }
  },
  { $sort: { total_servicios: -1 } }
]);

// =============================================================================
// 3. UPDATE (Actualizaciones simples y masivas)
// =============================================================================

// 3.1 Actualizar campo anidado específico del Documento 1 (modificar altura de montaje)
print("\n--- 3.1 Actualizando altura de montaje del detalle 1 ---");
db.EspecificacionesDetalleCotizaciones.updateOne(
  { "id_detalle": 1 },
  { 
    $set: { 
      "especificaciones.detalles_instalacion.altura_montaje_metros": 7.5,
      "especificaciones.detalles_instalacion.observaciones": "Se requiere grúa telescópica por cables aéreos",
      "fecha_modificacion": new Date()
    } 
  }
);

// 3.2 Actualizar estado masivo: Agregar campo de control de calidad a los que están en edición
db.EspecificacionesDetalleCotizaciones.updateMany(
  { "estado_produccion": "EN_EDICION" },
  { 
    $set: { 
      "control_calidad": {
        "revisado_por": "Valeria Mendoza Solís",
        "conforme": true
      }
    } 
  }
);

// =============================================================================
// 4. DELETE (Eliminación controlada)
// =============================================================================

// Eliminar el detalle 4 (letrero corpóreo) para comprobar la operación delete
print("\n--- 4. Eliminando el detalle 4 de prueba ---");
db.EspecificacionesDetalleCotizaciones.deleteOne({ "id_detalle": 4 });

// Verificar conteo final en la colección
print("\n--- Total de documentos finales en MongoDB ---");
print("Documentos activos: " + db.EspecificacionesDetalleCotizaciones.countDocuments());

// =============================================================================
// 5. VALIDACIÓN NEGATIVA ($jsonSchema): Rechazo de documento sin especificaciones
// =============================================================================
print("\n--- 5. Prueba negativa de validacion $jsonSchema ---");
try {
  db.EspecificacionesDetalleCotizaciones.insertOne({
    "id_detalle": 999,
    "categoria": "Categoria Inexistente",
    "especificaciones": {}
  });
} catch (err) {
  print("Documento rechazado correctamente por $jsonSchema: " + err.message);
}
