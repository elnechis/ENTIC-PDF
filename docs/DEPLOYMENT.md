# Despliegue de la landing en Hostinger

Esta guía explica cómo publicar `site/` en el subdominio
`https://entic-pdf.enticsas.com` desde GitHub, enlazarlo con `enticsas.com` y
mantener actualizada la página de descarga.

## 1. Arquitectura

| Pieza | Dónde vive | Notas |
|---|---|---|
| Aplicación y código fuente | Repositorio de GitHub (raíz) | `pdfusion/`, `tests/`, `docs/`, `dist/` ignorado |
| Landing estática | `site/` dentro del mismo repositorio | Solo estos archivos se publican en Hostinger |
| Despliegue | `.github/workflows/deploy-hostinger.yml` | Se ejecuta en cada push a `main` que cambie `site/` |
| Hosting | Subdominio `entic-pdf.enticsas.com` en Hostinger | Un directorio del hPanel = raíz del subdominio |
| Enlace desde la web principal | `https://enticsas.com` | Menú o pie → «ENTIC-PDF» |

La landing no tiene servidor ni frameworks: son archivos HTML, CSS, JavaScript
e imágenes estáticas. Hostinger solo tiene que servirlos.

## 2. Publicar el repositorio y una release

1. Crea el repositorio en GitHub (por ejemplo `enticsas/ENTIC-PDF`) y sube la
   rama `main`. Ajusta el propietario/nombre en:
   - `site/assets/js/config.js` (`repoUrl`, `releasesUrl`, `downloadUrl`).
   - `site/index.html`, `site/privacidad.html` y `site/licencia.html`
     (`canonical`, `hreflang`, `og:url`, `og:image`, JSON-LD y los `href` de
     respaldo de los enlaces de GitHub).
   - `site/sitemap.xml`, `site/robots.txt`, `site/llms.txt` y `.htaccess` solo
     si cambia el subdominio o la URL pública.
2. Crea una **Release** (por ejemplo `v1.0.1`) y adjunta como asset
   `ENTIC-PDF.exe`. El botón de descarga usa la URL:
   `https://github.com/<org>/<repo>/releases/latest/download/ENTIC-PDF.exe`.
   Si el nombre del asset cambia, actualiza `downloadUrl` en `config.js`.
3. Adjunta también a la release `LICENSE`, `PRIVACY.md`,
   `THIRD_PARTY_NOTICES.md` y, si es posible, un `SHA256SUMS.txt` del ejecutable.
4. **Antes de distribuir el binario** deben cumplirse las condiciones legales:
   resolver la licencia de PyMuPDF (AGPL-3.0 o licencia comercial de Artifex) y
   las obligaciones LGPL de PySide6 (`THIRD_PARTY_NOTICES.md`), además de la
   revisión legal de `LICENSE`.

## 3. Crear el subdominio en Hostinger

1. Entra a **hPanel → Dominios → Subdominios** y crea `entic-pdf` sobre
   `enticsas.com`.
2. Hostinger crea automáticamente la carpeta raíz del subdominio (por ejemplo
   `/home/uXXXXXX/domains/entic-pdf.enticsas.com/public_html` o
   `/home/uXXXXXX/domains/enticsas.com/public_html/entic-pdf`). Anota la ruta
   exacta que muestre el **Administrador de archivos**; la necesitarás como
   `FTP_SERVER_DIR`.
3. Si el DNS de `enticsas.com` está gestionado en Hostinger, el registro del
   subdominio se crea solo. Si el DNS está en otro proveedor, crea el registro
   que indique hPanel (normalmente un `CNAME` para `entic-pdf` apuntando al
   host del subdominio o un registro `A` a la IP del servidor). Espera la
   propagación.
4. En **hPanel → Seguridad → SSL**, activa un certificado gratuito
   (Let's Encrypt) para `entic-pdf.enticsas.com` y fuerza HTTPS. El
   `.htaccess` ya redirige de HTTP a HTTPS.
5. Abre `https://entic-pdf.enticsas.com` y confirma que responde el dominio.

## 4. Configurar los secretos de GitHub

En el repositorio: **Settings → Secrets and variables → Actions → New
repository secret**:

| Secreto | Ejemplo | Descripción |
|---|---|---|
| `FTP_SERVER` | `ftp.enticsas.com` o el host FTP de hPanel | Servidor FTP de Hostinger |
| `FTP_USERNAME` | `u123456789` | Usuario FTP |
| `FTP_PASSWORD` | `••••••••` | Contraseña FTP (no usar la de hPanel) |
| `FTP_SERVER_DIR` | `/entic-pdf/` | Ruta a la carpeta del subdominio **relativa a la raíz del usuario FTP**, empezando y terminando en `/` |

Notas:

- La ruta depende de la carpeta raíz que tenga asignada el usuario FTP. Si al
  conectarte por FileZilla ves directamente la carpeta `entic-pdf` (la cuenta
  entra en `public_html`), usa `/entic-pdf/`. Si al conectarte ves
  `public_html`, usa `/public_html/entic-pdf/`.
- La opción más segura es crear una cuenta FTP dedicada con directorio
  `public_html/entic-pdf`: al iniciar sesión entrará directamente en la carpeta
  del subdominio y `FTP_SERVER_DIR` será `/`.
- El workflow usa **FTPS** en el puerto 21. Si tu cuenta solo permite FTP
  plano, cambia `protocol: ftps` por `protocol: ftp` en
  `.github/workflows/deploy-hostinger.yml`.
- El workflow referencia el entorno `production`. Puedes crearlo en
  **Settings → Environments** (opcionalmente con revisores manuales) o quitar
  el bloque `environment` si prefieres publicar sin aprobación.

## 5. Ejecutar el despliegue

- Se dispara automáticamente en cada push a `main` que modifique `site/` o el
  propio workflow.
- También puedes lanzarlo a mano: **Actions → Deploy landing to Hostinger →
  Run workflow**.
- El workflow valida que existan los archivos clave y sube `site/` por
  FTP/FTPS. No borra archivos remotos ajenos (`dangerous-clean-slate: false`).

### Verificación posterior

```powershell
# Respuesta y cabeceras (CSP, caché, seguridad)
curl.exe -sI https://entic-pdf.enticsas.com/

# Página 404 personalizada
curl.exe -sI https://entic-pdf.enticsas.com/no-existe

# Recursos principales
curl.exe -sI https://entic-pdf.enticsas.com/assets/css/styles.css
```

Comprueba en el navegador:

- La landing carga con HTTPS y sin errores en la consola (F12).
- El menú móvil, las pestañas de la muestra y las preguntas frecuentes
  funcionan.
- El botón **Descargar** descarga `ENTIC-PDF.exe` desde la release de GitHub.
- `https://entic-pdf.enticsas.com/privacidad.html` y
  `https://entic-pdf.enticsas.com/licencia.html` cargan correctamente.

## 6. Enlazar desde enticsas.com

En la web principal (`https://enticsas.com`):

1. Añade un enlace en el menú principal, en «Productos/Software» o en el pie:
   **ENTIC-PDF → `https://entic-pdf.enticsas.com/`**.
2. Si quieres reforzar el lanzamiento, usa como destino el ancla de descarga:
   `https://entic-pdf.enticsas.com/#descarga`.
3. La landing ya enlaza de vuelta a `https://enticsas.com` en el pie y en la
   tarjeta de Suscripción Comercial (`companyUrl` en `config.js`).

## 7. Actualizar versión o contenido

- **Versión y enlaces**: edita `site/assets/js/config.js`; cambia también la
  versión en el JSON-LD de `site/index.html` (`softwareVersion`) y, si aplica,
  en las fechas de `sitemap.xml`.
- **WhatsApp de contacto**: el número y el mensaje precargado se configuran en
  `site/assets/js/config.js` (`whatsappNumber` en formato internacional sin
  `+`, p. ej. `573014068431`, y `whatsappMessage`). `main.js` actualiza todos
  los enlaces `[data-link="whatsapp"]`, incluido el botón flotante. Si cambia
  el número, actualiza también el texto visible y el `contactPoint` del
  JSON-LD en `index.html`, y los textos de `privacidad.html` y `licencia.html`.
- **Textos**: `site/index.html`, `privacidad.html`, `licencia.html`.
- **Estilos**: `site/assets/css/styles.css`.
- **Portada social**: edita `docs/og-cover.html` y vuelve a renderizarlo a
  `site/assets/img/og-cover.jpg` (1200 × 630).
- **Capturas**: reemplaza los `.webp` en `site/assets/img/screenshots/`.
- **CSP**: hay tres bloques `<script type="application/ld+json">` inline
  (`index.html`, `privacidad.html` y `licencia.html`). Si editas cualquiera de
  ellos, recalcula los hashes y sustitúyelos en la directiva `script-src` de
  `.htaccess`:

  ```powershell
  @'
  import base64, hashlib, re
  from pathlib import Path
  for name in ("index.html", "privacidad.html", "licencia.html"):
      text = Path("site", name).read_text(encoding="utf-8")
      for m in re.finditer(r'<script([^>]*)>(.*?)</script>', text, re.S | re.I):
          if "src=" in m.group(1):
              continue
          h = base64.b64encode(hashlib.sha256(m.group(2).encode("utf-8")).digest()).decode()
          print(f"{name}: sha256-{h}")
  '@ | .\.venv\Scripts\python.exe -
  ```

  El hash se calcula sobre el contenido exacto entre `<script …>` y
  `</script>`, incluidos espacios y saltos de línea. Si añades otros scripts o
  estilos internos, evítalo: la CSP solo permite recursos propios y estos tres
  hashes.
- **SEO**: revisa `docs/SEO.md` antes de cambiar títulos, contenidos o URLs.
  Mantén sincronizados `sitemap.xml`, `robots.txt`, `llms.txt` y las fechas de
  modificación.

## 8. Indexación y SEO tras publicar

La estrategia completa (mapa de palabras clave, contenido y acciones fuera del
sitio) está en `docs/SEO.md`. Tras el primer despliegue:

1. **Google Search Console**: añade la propiedad de dominio `enticsas.com`
   (cubre el subdominio) y verifícala con el registro TXT que indique Google en
   Hostinger. Si no tienes acceso al DNS, verifica la propiedad de prefijo de
   URL. Envía `https://entic-pdf.enticsas.com/sitemap.xml` y solicita la
   indexación de `/`, `/privacidad.html` y `/licencia.html`.
2. **Bing Webmaster Tools**: verifica el sitio (puedes importar desde Search
   Console) y envía el mismo `sitemap.xml`.
3. **Datos estructurados**: valida `index.html`, `privacidad.html` y
   `licencia.html` con el Rich Results Test de Google y el validador de
   Schema.org. No añadas valoraciones ni reseñas que no existan.
4. **Rendimiento**: revisa PageSpeed Insights en móvil y escritorio. Las
   capturas ya están en WebP y las de la muestra usan `loading="lazy"`. No
   añadas fuentes ni scripts de terceros sin revisar la CSP y la política de
   privacidad.
5. **Enlace desde `enticsas.com`**: publica un enlace visible y rastreable a
   `https://entic-pdf.enticsas.com/` con un texto de anclaje descriptivo (por
   ejemplo «ENTIC-PDF: suite PDF local para Windows»). Es la señal de autoridad
   más importante al lanzar.
6. **Analítica**: la web no incluye cookies ni scripts de analítica para
   mantener coherencia con el discurso de privacidad. Si en el futuro añades una
   herramienta (Plausible, Matomo, GA4 u otra), actualiza `privacidad.html`, el
   consentimiento si aplica y la CSP. Mientras tanto, usa Search Console, Bing
   Webmaster Tools y las estadísticas del hosting.

No cambies las URL canónicas ni `hreflang` sin actualizar también
`site/assets/js/config.js`, `sitemap.xml`, `robots.txt`, `llms.txt` y el JSON-LD
de las tres páginas.

## 9. Rollback

- Revierte el commit problemático en `main` (`git revert`) y vuelve a hacer
  push: el workflow publicará la versión anterior.
- O ejecuta el workflow desde una rama/commit anterior creando una rama de
  despliegue manual si necesitas publicar sin tocar `main`.

## 10. Checklist antes de anunciar el subdominio

- [ ] Release pública con `ENTIC-PDF.exe` y notas de la versión.
- [ ] Licencia de PyMuPDF/Artifex resuelta o dependencia sustituida antes de
      distribuir el binario; obligaciones LGPL de PySide6 revisadas.
- [ ] `LICENSE` revisada por un abogado colombiano.
- [ ] Certificado SSL activo y HTTPS forzado en el subdominio.
- [ ] Enlace visible desde `enticsas.com` hacia `entic-pdf.enticsas.com` con
      anclaje descriptivo.
- [ ] Enlace de descarga y páginas legales comprobados en producción.
- [ ] CSP sin errores en consola en `index.html`, `privacidad.html` y
      `licencia.html`.
- [ ] `robots.txt`, `sitemap.xml` y `llms.txt` accesibles y con la URL final
      correcta.
- [ ] Propiedad verificada en Google Search Console y Bing Webmaster Tools;
      sitemap enviado e indexación solicitada.
- [ ] Rich Results Test y validador de Schema.org sin errores en las tres
      páginas.
- [ ] PageSpeed Insights revisado en móvil y escritorio.
- [ ] Perfil del repositorio en GitHub completado (descripción, web, topics y
      enlace a la landing).
