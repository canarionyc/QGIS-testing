# Plan: Flujo Inverso — De Espacio Natural Protegido (ENP) a Viviendas Vacacionales

Fecha: `22/12/2026` | Estado: **Propuesta lista para revisión** (no ejecutada todavía).

## 1. Motivación y prueba de concepto: Caso *Tenplata*

Hasta ahora el proyecto ha seguido un flujo **directo**: detectar edificios sin mapear o piscinas junto a construcciones agrarias (`2_agriculture`) y luego comprobar si se anuncian como alquiler turístico. Ese enfoque **no detecta** viviendas que constan en Catastro, carecen de piscina y aun así se explotan como alquiler vacacional en suelo protegido.

El caso **Tenplata** ([ver en Google Maps](https://maps.app.goo.gl/FeEWKKp51QLzC9CB8), `28.1621226, -16.7791809`) demuestra por qué conviene invertir el flujo:

| Fuente | Hallazgo verificado en local |
| :--- | :--- |
| **Espacio Natural Protegido** (`eennpp_tenerife`) | Interior de **Barranco de Erques** (*Paisaje Protegido*, `dist = 0,0 m`) |
| **Catastro más próximo (1,5 m)** | `38001A01100096` — uso general `2_agriculture` (`Agrario`), año `1989`, `158 m²` (parcela `7.459 m²`), pero el desglose fiscal interno (`lcons`) incluye **`VIVIENDA`** |
| **Segunda construcción (20,8 m)** | `38001A01100599` — `2_agriculture`, año **`2006`** (**posterior a la Ley 12/1994** de Espacios Naturales de Canarias) |
| **Registro oficial VV (Gobierno de Canarias)** | Inscrita como **`Templata`** (variación ortográfica `m`/`n`), `C/ Pasos Largos Nº10, Puerta A`, `4 plazas`, a `39,7 m` |
| **Anuncio en Google Maps** | **`Tenplata - Holiday Home`** (exterior en bloques/ladrillo visto con aspecto de castillo sin acabar, posible falta de Certificado de Eficiencia Energética) |
| **Pipeline directo anterior** | `0` detecciones en `stage2_candidates_p90` y sin piscina |

---

## 2. Arquitectura del flujo inverso local (5 pasos)

Script reutilizable previsto: `src/enp_reverse_vacation_audit.py` con selección por espacio natural (`--enp "Barranco de Erques"` o `--all-coastal-enps`).

### Paso 1 — Polígono ENP y rejilla eficiente de búsqueda
- Cargar el polígono del ENP desde PostGIS `tenerife_coast.eennpp_tenerife` con un margen de `50 m`.
- Para no consumir cuota de Google Maps en barrancos vacíos o acantilados, generar círculos de búsqueda deduplicados (`200 m` de radio) **únicamente** sobre agrupaciones de huellas catastrales o accesos rodados dentro del ENP.

### Paso 2 — Descubrimiento dual de alojamientos
1. **Registro oficial (coste 0):** cruce espacial contra `tenerife_coast.viviendas_vacacionales` (`208` viviendas ya localizadas dentro de ENP de Tenerife).
2. **Mercado online / alojamientos no registrados:** llamadas `POST https://places.googleapis.com/v1/places:searchNearby` con `includedTypes: ["lodging"]`, máscara mínima de campos (`places.id,places.displayName,places.location,places.websiteUri,places.googleMapsUri,places.primaryType,places.photos`), cabecera `X-Goog-Maps-Solution-ID: gmp_git_agentskills_v1` y clave `GOOGLE_MAPS_API_KEY`.
3. **Resolución de entidades:** deduplicación espacial (`< 75 m`) y por similitud de nombre (`Templata` vs. `Tenplata`) para clasificar cada alojamiento como:
   - `registered_and_listed` (inscrito y anunciado),
   - `registered_only` (solo en registro oficial),
   - `shadow_unregistered` (anunciado sin inscripción VV cercana).

### Paso 3 — Enlace inverso con Catastro (INSPIRE + Sede Electrónica)
- Cruce espacial (`ST_DWithin 50 m`) con `catastro_sr_buildings` y parcelas.
- Consulta a Catastro (`Consulta_DNPRC`) para extraer `luso`, `ant` (año de construcción), `sfc` (superficie construida) y el desglose de unidades `lcons` (`VIVIENDA`, `DEPORTIVO`, `ALMACÉN`, `AGRARIO`).

### Paso 4 — Matriz de alertas deterministas y visuales
| Alerta | Criterio de activación |
| :--- | :--- |
| `FLAG_SHADOW_VV` | Anuncio activo en Google Maps (`lodging`) sin vivienda vacacional inscrita en `100 m` |
| `FLAG_AGRI_DISGUISE` | Finca clasificada como `2_agriculture` / `Agrario` que alberga uso turístico o `VIVIENDA` |
| `FLAG_POST_1994` / `FLAG_POST_2017` | Año de construcción posterior a la Ley 12/1994 (ej. `38001A01100599`, `2006`) o Ley 4/2017, o ampliación no registrada |
| `FLAG_UNFINISHED_NO_CEE` | Revisión de fotografías (`Places photos` + Street View cuando esté activo) para detectar fachadas de bloque sin enfoscar, obra inconclusa o ausencia de acabados compatibles con el Certificado de Eficiencia Energética obligatorio (*RD 390/2021*) y la normativa canaria de vivienda vacacional (*Decreto 113/2015*) |

### Paso 5 — Salidas y prueba piloto recomendada
- **PostGIS:** tabla `tenerife_coast.enp_vacation_audit` (puntuación de riesgo y columnas de alerta).
- **QGIS:** capa temática en `coastal_corridor/SouthTenerife_Coast.qgs`.
- **Informes PDF en español:** carpeta `coastal_corridor/enp_vv_reportajes/pdf/` reutilizando el generador `src/render_reportajes_pdf.py`.
- **Piloto recomendado:** ejecutar primero en **Barranco de Erques** (~5–15 alojamientos, coste estimado Places inferior a `$0.20`) con **Tenplata** como Caso #1.

---

## 3. Estado técnico: `GOOGLE_MAPS_API_KEY` y Street View

- La variable de entorno `GOOGLE_MAPS_API_KEY` (terminación `...UjSc`) está **verificada y operativa** en Windows, **sin necesidad de configurar OAuth**.
- Restricciones confirmadas en `gmp-demo-project-186684251`: `Places API (New)`, `Street View Static API` (`200 OK`, imágenes exteriores de mayo/junio de 2026) y `Maps Static API`.
- No se recomienda restringir por IP en redes domésticas con IP dinámica (el reinicio diario del router invalidaría la clave); la protección queda cubierta con la restricción por API, límites de cuota y alerta de presupuesto mensual.
