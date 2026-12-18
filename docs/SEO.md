# Estrategia SEO de ENTIC-PDF

Documento de trabajo para posicionar la landing de **ENTIC-PDF** en buscadores
y convertir visitas en descargas y consultas comerciales.

> **Supuestos pendientes de confirmar:** la URL pública es
> `https://entic-pdf.enticsas.com/` y el repositorio es
> `https://github.com/enticsas/ENTIC-PDF`. Si cambiara el subdominio, la
> organización de GitHub o el nombre del asset de descarga, actualiza
> `site/assets/js/config.js`, los `canonical`, `hreflang`, `og:url`, JSON-LD,
> `sitemap.xml`, `robots.txt` y `llms.txt` (ver `docs/DEPLOYMENT.md`).

## 1. Objetivo y principios

- **Objetivo:** aparecer en búsquedas en español de personas y empresas que
  necesitan unir, dividir, firmar, desbloquear o comprimir PDF en Windows, y
  captar usuarios para la app y leads para la Suscripción Comercial.
- **Mercado:** hispanohablantes, con foco inicial en Colombia. El sitio está en
  `es-CO`, muestra «Hecho en Colombia» y el contacto comercial es el WhatsApp
  colombiano +57 301 406 8431.
- **Principios:** contenido útil y verificable, sin keyword stuffing, sin
  reseñas, valoraciones, certificaciones ni clientes inventados. No presentar la
  app como código abierto (es **source-available**) ni la marca invisible como
  DRM. Respetar el umbral de 25 empleados y los avisos de licencias de terceros.

## 2. Mapa de palabras clave

Las palabras clave se agrupan por intención de búsqueda. No se usan todas en
cada párrafo: cada una tiene una página o sección destino y se integra de forma
natural. Los volúmenes deben validarse con Google Keyword Planner, Search
Console y Bing Webmaster Tools antes de priorizar contenido nuevo.

| Prioridad | Intención | Consulta principal | Variantes y long-tail | Dónde se cubre |
|---|---|---|---|---|
| 1 | Navegacional (marca) | ENTIC-PDF | ENTIC PDF, ENTIC PDF suite, ENTIC Consultant PDF | Inicio, `WebSite`, `Organization`, `SoftwareApplication` |
| 1 | Transaccional | unir PDF | unir varios PDF en un solo archivo, unir PDF gratis, unir archivos PDF en Windows | Inicio (`#funciones`, `#demo`, FAQ) |
| 1 | Transaccional | dividir PDF | dividir PDF por páginas, dividir PDF por rangos, separar páginas de un PDF | Inicio (`#funciones`, `#demo`, FAQ) |
| 1 | Transaccional | firmar PDF con certificado | firmar PDF con certificado digital, firma PAdES PDF, firmar PDF con .pfx o .p12, firma electrónica de PDF | Inicio (`#funciones`, `#demo`, FAQ) |
| 1 | Transaccional | comprimir PDF | comprimir PDF sin perder calidad, reducir peso de un PDF, optimizar PDF para correo | Inicio (`#funciones`, `#demo`, FAQ) |
| 1 | Transaccional | quitar contraseña de PDF | desbloquear PDF, quitar contraseña de PDF protegido, desbloquear PDF con contraseña de propietario | Inicio (`#funciones`, `#demo`, FAQ) |
| 2 | Long-tail informativa | cómo unir varios PDF en un solo archivo | cómo dividir un PDF por páginas o rangos, cómo firmar un PDF con certificado digital, cómo comprimir un PDF sin perder calidad, cómo quitar la contraseña de un PDF | FAQ visible + `FAQPage` + `HowTo` |
| 2 | Comercial | suite PDF para Windows | programa PDF para Windows, software PDF de escritorio, herramientas PDF para Windows 10 y 11, suite PDF local | Título, hero, `#alternativa-local`, footer |
| 2 | Comercial / informativa | procesar PDF sin Internet | PDF sin subir archivos, alternativa local a herramientas PDF online, software PDF sin telemetría, privacidad documental, seguridad PDF | Hero, `#privacidad`, `#alternativa-local`, `privacidad.html` |
| 3 | Comercial (empresas) | software PDF para empresas | PDF gratis hasta 25 empleados, licencia PDF para empresas, suscripción comercial PDF, software PDF para pymes | Inicio (`#licencia`, `#casos-de-uso`), `licencia.html`, FAQ |
| 3 | Local | software PDF Colombia | herramientas PDF para empresas Colombia, programa PDF Windows Colombia | «Hecho en Colombia», WhatsApp +57, `areaServed: CO`; contenido futuro |
| 3 | Legal / confianza | licencia source-available | política de privacidad ENTIC-PDF, licencias de terceros PyMuPDF, aviso LGPL PySide6 | `licencia.html`, `privacidad.html`, footer, aviso de descarga |

**Criterio editorial:** no posicionar «editor PDF» como consulta principal. La
app no edita texto ni imágenes de un PDF; usar «suite PDF», «herramientas PDF» o
«programa PDF» evita atraer tráfico que no encuentra lo que busca.

## 3. Implementación on-page realizada

- **Metadatos del inicio:**
  - `title` (59 caracteres): *ENTIC-PDF: unir, dividir, firmar y comprimir PDF
    en Windows*.
  - `description` (149 caracteres) centrada en las cinco herramientas, el
    procesamiento local, Windows y el plan gratuito hasta 25 empleados.
  - `meta keywords` como apoyo secundario (Google no la usa para ranking; Bing
    puede tenerla en cuenta), `robots` con `max-image-preview:large`,
    `canonical`, `hreflang` `es-CO`/`x-default`, `author` y `theme-color`.
  - Open Graph y Twitter Card completos, con imagen 1200 × 630 y texto
    alternativo descriptivo.
- **Estructura de encabezados:** un solo `H1` («Tus documentos PDF, bajo
  control.»), `H2` por sección y `H3` en tarjetas, pasos y preguntas. Los
  encabezados usan lenguaje de búsqueda sin perder la identidad de marca.
- **Contenido nuevo:**
  - **Casos de uso** (`#casos-de-uso`): personas y profesionales
    independientes, pymes y equipos administrativos, y sectores con documentos
    confidenciales.
  - **Alternativa local** (`#alternativa-local`): comparación en tabla frente a
    herramientas PDF online (procesamiento, archivos, cuentas, costo y
    trazabilidad).
  - **Seis preguntas frecuentes nuevas** sobre unir, dividir, firmar con
    certificado, comprimir, quitar contraseña y alternativa segura a servicios
    online, con enlaces internos a `#funciones`, `#demo` y `#privacidad`.
    Total: 15 preguntas visibles.
  - Textos de hero, funciones, privacidad, pasos, licencia, descarga y footer
    reescritos con variantes naturales de las palabras clave.
- **Enlaces internos:** pie de página ampliado con `#casos-de-uso`,
  `#alternativa-local` y el resto de secciones; enlaces contextuales desde la
  comparativa hacia `#privacidad`, `privacidad.html` y `licencia.html`; enlaces
  desde el FAQ a secciones y páginas legales.
- **Imágenes:** capturas en WebP con `srcset`, `width`/`height` para evitar
  saltos de maquetación, `loading="lazy"` y `decoding="async"` en la muestra, y
  `alt` descriptivos con las consultas principales. La captura del hero usa
  `fetchpriority="high"`.
- **Páginas legales:**
  - `privacidad.html`: título «Privacidad | ENTIC-PDF: procesamiento PDF 100 %
    local», descripción orientada a «software PDF local sin telemetría», OG y
    Twitter completos, `H1` con la marca, JSON-LD `WebPage` + `BreadcrumbList`
    y migas de pan visibles.
  - `licencia.html`: título «Licencia y precios | ENTIC-PDF: gratis hasta 25
    empleados», descripción con el umbral de 25 empleados y la Suscripción
    Comercial, OG y Twitter completos, JSON-LD `WebPage` + `BreadcrumbList` y
    migas de pan visibles.
  - `404.html`: `noindex, follow` y `lang="es-CO"`.
- **Idioma:** `lang="es-CO"` en todas las páginas, coherente con `hreflang`,
  `inLanguage` y `og:locale`.

## 4. Datos estructurados (JSON-LD)

`site/index.html` incluye un `@graph` con:

- `Organization`: ENTIC Consultant S.A.S., logo, `contactPoint` con el WhatsApp
  comercial y `areaServed: CO`.
- `WebSite`: nombre, nombre alternativo, idioma y editorial.
- `WebPage`: título, descripción, imagen principal, fechas y vínculo con la app.
- `SoftwareApplication`: versión 1.0.1, sistema operativo, requisitos, tamaño,
  `downloadUrl`, `installUrl`, `license` (página de licencia), `featureList`,
  `screenshot`, `keywords` y una oferta gratuita (0 COP) que aclara en su
  descripción que las organizaciones de más de 25 empleados requieren
  Suscripción Comercial. **No** se incluyen `aggregateRating` ni `review`.
- `HowTo`: los tres pasos para descargar, abrir y procesar un PDF.
- `FAQPage`: las 15 preguntas visibles con sus respuestas exactas.

`privacidad.html` y `licencia.html` incluyen `WebPage` + `BreadcrumbList`
enlazados a `#website`, `#software` y `#organization` del inicio.

> Google puede mostrar u omitir rich results de FAQ y HowTo según su política
> vigente; el marcado sigue siendo válido y útil para comprender el contenido.
> Valida siempre con Rich Results Test y Schema Markup Validator tras desplegar.

## 5. SEO técnico

- `robots.txt`: permite el rastreo, excluye `/404.html` y declara el sitemap.
- `sitemap.xml`: tres URLs (`/`, `/privacidad.html`, `/licencia.html`) con
  `lastmod`, prioridad y extensión de imágenes para portada y capturas.
- `llms.txt`: resumen estructurado para asistentes y buscadores con IA.
- `.htaccess`: HTTPS forzado, CSP estricta con hashes de los tres JSON-LD
  inline, cabeceras de seguridad, compresión, caché y 404 personalizado.
- `site.webmanifest` e iconos para PWA/móvil.
- `site/404.html` con `noindex, follow` y botón flotante de WhatsApp.
- Rendimiento: sin CDN, fuentes remotas ni dependencias externas; CSS y JS
  propios con `defer`; imágenes WebP; CSS crítico servido en un único archivo.

## 6. Contenido futuro recomendado (opcional)

La landing ya cubre el embudo completo. Para crecer en búsquedas informativas
de cola larga cuando haya capacidad de mantener contenido:

1. Guías propias (una URL por guía, contenido original, capturas y vuelta a la
   landing):
   - `/guias/como-unir-pdf.html`
   - `/guias/como-dividir-pdf.html`
   - `/guias/firmar-pdf-con-certificado.html`
   - `/guias/comprimir-pdf-sin-perder-calidad.html`
   - `/guias/quitar-contrasena-pdf.html`
2. Un caso de uso sectorial real (por ejemplo despachos contables o jurídicos)
   con consentimiento del cliente; nunca casos ficticios.
3. Publicar la infografía existente (`docs/entic-pdf-infografia.webp`) como
   recurso descargable o sección visual, con su propio texto alternativo y
   enlace interno.

No crear páginas puerta, duplicados de la landing ni textos generados en masa:
con un dominio nuevo, la calidad y la autoridad pesan más que el número de URLs.

## 7. Acciones fuera del sitio (clave para atraer usuarios)

1. **Google Search Console**
   - Verificar la propiedad de dominio `enticsas.com` mediante registro DNS TXT
     en Hostinger (cubre el subdominio) o, si no hay acceso al DNS, verificar la
     propiedad de prefijo de URL.
   - Enviar `https://entic-pdf.enticsas.com/sitemap.xml`.
   - Inspeccionar y solicitar indexación de `/`, `/privacidad.html` y
     `/licencia.html`.
   - Revisar semanalmente Consultas, Cobertura, Experiencia y Mejoras.
2. **Bing Webmaster Tools**: verificar el sitio (se puede importar desde Search
   Console) y enviar el sitemap.
3. **Enlace desde `https://enticsas.com`**: es la acción más importante al
   lanzar. Añadir un enlace visible en el menú, en la sección de productos o en
   el pie, con anclaje descriptivo («ENTIC-PDF: suite PDF local para Windows») y,
   si encaja, un párrafo breve de contexto. Evitar enlaces ocultos o pagados.
4. **GitHub**: completar la descripción del repositorio, el campo *Website* con
   `https://entic-pdf.enticsas.com/`, *topics* (`pdf`, `pdf-tools`, `windows`,
   `privacy`, `pades`, `entic-pdf`) y enlazar la landing y la descarga desde el
   `README.md` y las notas de la release.
5. **Perfiles y redes de ENTIC**: añadir el enlace de la landing y el número de
   WhatsApp en los perfiles reales de la empresa (LinkedIn, Google Business
   Profile si existe, directorios). Mantener nombre, teléfono y web coherentes.
6. **Contenido y relaciones públicas**: notas de prensa o artículos invitados
   sobre privacidad documental, PDF local para pymes y firma PAdES, enlazando a
   `#funciones`, `#privacidad` o `#alternativa-local`. Evitar granjas de enlaces
   y compras masivas de backlinks.
7. **Demostración**: un vídeo corto real (unir, firmar y comprimir PDF sin
   conexión) publicado en YouTube/LinkedIn y enlazado desde la landing cuando
   exista. No simular funciones ni resultados.

## 8. Medición y KPIs

| Momento | Qué revisar |
|---|---|
| Primeros 7 días | Sitio en HTTPS sin errores de consola ni CSP; sitemap accesible; 3 URLs rastreadas en Search Console/Bing; enlace desde `enticsas.com` activo |
| 30 días | 3 URLs indexadas; primeras impresiones y consultas; errores de cobertura y Core Web Vitals; PageSpeed móvil/escritorio |
| 60-90 días | Posición media y CTR de consultas prioritarias; páginas de entrada; clics a descarga y a GitHub; consultas comerciales por WhatsApp; decides si crear guías o ajustar títulos/descripciones |

- No hay analítica instalada actualmente para no contradecir la política de
  privacidad. Si se añade una herramienta (Plausible, Matomo, GA4 u otra),
  actualizar `privacidad.html`, la CSP y, si usa cookies, el consentimiento.
- Para estimar conversiones sin analítica, usar las estadísticas del hosting,
  los parámetros de las releases de GitHub y preguntar a quien escribe por
  WhatsApp cómo conoció la aplicación.
- Los resultados SEO son progresivos y dependen de competencia, autoridad del
  dominio y constancia; no prometer posiciones ni plazos concretos.

## 9. Checklist de lanzamiento SEO

- [ ] Confirmar subdominio y URL del repositorio; actualizar
      `config.js`, `canonical`, `hreflang`, OG/Twitter, JSON-LD,
      `sitemap.xml`, `robots.txt` y `llms.txt`.
- [ ] Recalcular los hashes de la CSP si cambia algún JSON-LD inline.
- [ ] Publicar la release con `ENTIC-PDF.exe` y resolver antes las licencias
      pendientes (PyMuPDF/Artifex y LGPL de PySide6).
- [ ] Verificar HTTPS, cabeceras y 404 personalizado en producción.
- [ ] Verificar propiedad en Google Search Console y Bing; enviar sitemap.
- [ ] Validar JSON-LD en Rich Results Test y Schema Markup Validator.
- [ ] Revisar PageSpeed Insights en móvil y escritorio.
- [ ] Publicar el enlace desde `enticsas.com`.
- [ ] Completar el perfil del repositorio en GitHub y compartir el lanzamiento
      en los canales reales de ENTIC.
