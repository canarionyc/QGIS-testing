# Policía Urbana Aérea: Detección Asistida de Edificaciones en Suelo Rústico Protegido

**Caso piloto:** Entorno de El Fraile (T.M. de Arona, Tenerife) · **Prueba de Concepto (Fase 0 + Propuesta IA)**

![Mapa diagnóstico en El Fraile: Catastro sobre Suelo Rústico y Ortofoto](PoC_Arona_ElFraile_Catastro_SR.png)

**Lectura cartográfica del visor (óvalos `A`, `B` y `C`):**
- **A — Oeste de El Fraile (`SRPA-1`):** viviendas consolidadas a ambos lados de la franja cultivada sobre suelo rústico agrícola (`SNU 16a`), fuera del núcleo urbano (`SUC`) y del sector urbanizable (`SUSO`).
- **B — Sureste de El Fraile (banda recta `SRPI`):** edificaciones situadas sobre y a caballo de la banda de protección de infraestructuras (`SNU 19`) en un tramo viario rectilíneo e indiscutible.
- **C — Esquina suroeste (`SRPA-1` con registro incompleto):** asentamientos con numerosas cubiertas visibles en la ortofoto que carecen total o parcialmente de huella edificatoria en el Catastro.

---

## 1. Diagnóstico Inicial (Planeamiento + Catastro)

Aunque las edificaciones sin licencia en suelo rústico no pueden inscribirse en el Registro de la Propiedad, la cartografía fiscal del **Catastro** sí recoge gran parte de estas construcciones y declara su uso real. Al cruzar el **PGO vigente de Arona (1994, SIPU-GRAFCAN)** con las huellas de **Catastro INSPIRE** sobre ortofoto de alta resolución (`10–12,5 cm/píxel`), afloran **3.065 edificaciones dentro del Suelo Rústico del municipio**, de las cuales **2.452 (80,0 %)** figuran con uso residencial. Solo en el entorno de **El Fraile**, dentro de `SRPA-1`, aparecen **296 edificaciones** (`247` residenciales frente a `34` agrarias).

| Categoría de Suelo Rústico (PGO Arona 1994) | Total edificios | Uso residencial | Uso agrario | Otros usos |
| --- | ---: | ---: | ---: | ---: |
| `SRPA` — Protección Agraria (grados 1, 2 y 3) | 2.684 | 2.167 | 202 | 315 |
| `SRPT` — Protección Territorial (`SNU 10`) | 189 | 141 | 6 | 42 |
| `SRPP` — Protección Paisajística | 114 | 92 | 8 | 14 |
| `SRPI` — Protección de Infraestructuras (`SNU 19`)* | 45 | 27 | 1 | 17 |
| `SRPN` — Protección Natural | 31 | 24 | 2 | 5 |
| `SRPL` — Protección Litoral / Franja Costera | 2 | 1 | 0 | 1 |
| **Total Suelo Rústico (Arona)** | **3.065** | **2.452** | **219** | **394** |

*\*Nota sobre `SRPI`: 45 edificios tienen su centroide dentro de la banda viaria; el total asciende a 187 si se incluyen las invasiones parciales en borde (como en el óvalo **B**). Cruzar el año catastral permite distinguir preexistencias anteriores a 1994.*

La gran limitación de este cruce clásico es que deja fuera construcciones, ampliaciones y núcleos informales sin huella o parcelación completa en Catastro (óvalo **C**).

---

## 2. Propuesta: Refinamiento mediante Reconocimiento Visual (IA)

Para localizar las ocupaciones que escapan al Catastro y extender el seguimiento al conjunto de los municipios del **Sur de Tenerife**, se propone incorporar un flujo en tres pasos apoyado en visión artificial sobre imagen aérea y satelital:

- **PASO 1 · Barrido comarcal y análisis temporal (imagen satelital):** Priorizar automáticamente parcelas rústicas con cambios recientes hacia superficies pavimentadas o edificadas en toda la comarca sur, aportando una referencia temporal orientativa útil frente a los plazos de prescripción urbanística.
- **PASO 2 · Reconocimiento visual sobre ortofoto de alta resolución (`10 cm`):** Detectar y delimitar geométricamente viviendas, casetas y soleras **no catastradas** (como en el óvalo **C**), diferenciando edificaciones habitacionales de invernaderos plásticos y estanques agrícolas legítimos.
- **PASO 3 · Revisión asistida y entrega operativa en QGIS:** Generar una capa priorizada de alertas con ficha visual y justificación técnica lista para inspección municipal, con parámetros ajustables al planeamiento de cada municipio.

**Solicitud de aprobación:** validar este enfoque piloto sobre El Fraile (Arona) para proceder al desarrollo del módulo de reconocimiento visual y su posterior despliegue comarcal en el Sur de Tenerife.
