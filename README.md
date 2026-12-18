# ENTIC-PDF — Suite PDF corporativa de escritorio

![ENTIC-PDF](site/assets/img/og-cover.jpg)

**ENTIC-PDF** es una aplicación nativa para Windows que permite trabajar con documentos PDF **100 % en local, sin conexión a Internet, sin cuentas y sin telemetría**. Reúne en una sola interfaz las operaciones más frecuentes sobre PDF: unir, dividir, firmar visualmente o con certificado digital, quitar contraseñas y comprimir.

La aplicación está desarrollada por **ENTIC Consultant S.A.S.** y su código se publica en GitHub para transparencia, auditoría y colaboración bajo una licencia **source-available** (no es open source). El uso es gratuito para personas y organizaciones de hasta 25 empleados; las organizaciones con más de 25 empleados requieren una **Suscripción Comercial**.

---

## Tabla de contenidos

- [¿Para qué sirve?](#para-qué-sirve)
- [Funcionalidades](#funcionalidades)
- [Capturas de la interfaz](#capturas-de-la-interfaz)
- [¿Cómo funciona?](#cómo-funciona)
- [Privacidad y datos locales](#privacidad-y-datos-locales)
- [Instalación y ejecución desde el código fuente](#instalación-y-ejecución-desde-el-código-fuente)
- [Compilación del ejecutable para Windows](#compilación-del-ejecutable-para-windows)
- [Pruebas y validación](#pruebas-y-validación)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Landing web, SEO y despliegue](#landing-web-seo-y-despliegue)
- [Automatización de web y APP (CI/CD)](#automatización-de-web-y-app-cicd)
- [Seguridad](#seguridad)
- [Licencia y condiciones de uso](#licencia-y-condiciones-de-uso)
- [Publicación del código, auditoría y firma de confianza](#publicación-del-código-auditoría-y-firma-de-confianza)
- [Estado del proyecto](#estado-del-proyecto)
- [Contacto](#contacto)
- [Documentos relacionados](#documentos-relacionados)

---

## ¿Para qué sirve?

ENTIC-PDF está pensado para personas y pequeñas organizaciones que necesitan resolver tareas cotidianas con PDF sin subir documentos confidenciales a servicios en la nube ni instalar múltiples programas:

- **Personas:** firmar un contrato, organizar documentos, quitar la contraseña de un PDF propio o reducir el peso de un archivo para enviarlo.
- **Empresas y profesionales:** unir anexos, dividir expedientes, firmar con imagen o certificado digital y comprimir archivos, todo dentro del equipo del usuario.
- **Uso interno:** procesa tus propios documentos o los de tus clientes sin ofrecer la aplicación como servicio a terceros fuera del alcance de la licencia.

**Principio de diseño:** el documento no sale del equipo. La aplicación no incluye código de red, no crea cuentas, no envía telemetría y no comparte documentos, contraseñas, firmas ni certificados con ENTIC ni con terceros.

---

## Funcionalidades

### 1. Unir PDF

Combina varios archivos PDF en un único documento manteniendo el orden elegido:

- Agrega archivos con el selector del sistema.
- Reordena con botones **subir**, **bajar** o **quitar**.
- Conserva el contenido y la calidad de los documentos de entrada.

### 2. Dividir PDF

Extrae páginas de un PDF de tres formas:

- **Selección en un único PDF:** conserva solo las páginas indicadas.
- **Una página por archivo:** genera un PDF independiente por cada página seleccionada.
- **Dividir por rangos:** acepta expresiones como `1-3, 4-6, 8`.

### 3. Firmar PDF

Dispone de dos modos de firma:

**Firma visual**

- Dibuja la firma a mano alzada con selector de color y grosor.
- Importa una imagen de firma con eliminación automática de fondo claro.
- Coloca la firma sobre la vista previa de la página arrastrándola con el ratón.
- Ajusta el tamaño de la firma, elige la página o un rango de páginas y aplica la firma.
- **Zoom en la vista previa:** botones `+`, `−` y **Ajustar** (100 %–400 %), `Ctrl` + rueda del ratón anclado al cursor y teclas `+`, `-`, `0`.
- **Paneo:** con la vista ampliada, arrastra el fondo del visor para desplazar el documento; arrastrar la firma sigue moviéndola.
- La vista previa se renderiza a mayor resolución y el zoom se reinicia al cambiar de página o de documento.

**Certificado digital (PAdES)**

- Firma criptográficamente con archivos de certificado `.pfx` o `.p12`.
- Permite añadir un sello visible opcional.
- Verifica la contraseña del certificado antes de firmar.

### 4. Quitar contraseña

Elimina el cifrado y las restricciones de un PDF protegido cuando se dispone de la contraseña de apertura o de propietario. El archivo resultante se guarda sin las restricciones del original.

### 5. Comprimir PDF

Reduce el peso del archivo optimizando imágenes, fuentes y estructura:

- Perfiles **Ligera**, **Equilibrada**, **Fuerte** o **Personalizada**.
- Garantiza que el resultado nunca sea más pesado que el archivo original.
- Conserva el documento original y trabaja sobre una copia de salida.

---

## Capturas de la interfaz

| Unir PDF | Dividir PDF | Firmar PDF |
|---|---|---|
| ![Unir PDF](site/assets/img/screenshots/unir-840.webp) | ![Dividir PDF](site/assets/img/screenshots/dividir-840.webp) | ![Firmar PDF](site/assets/img/screenshots/firmar-840.webp) |

| Quitar contraseña | Comprimir PDF |
|---|---|
| ![Quitar contraseña](site/assets/img/screenshots/desbloquear-840.webp) | ![Comprimir PDF](site/assets/img/screenshots/comprimir-840.webp) |

> Más material gráfico en `docs/entic-pdf-infografia.png` y `docs/entic-pdf-infografia.webp`.

---

## ¿Cómo funciona?

### Arquitectura general

ENTIC-PDF es una aplicación de escritorio escrita en **Python** con **PySide6 (Qt)** para la interfaz. Toda la lógica de documentos se ejecuta en el mismo equipo:

```text
┌──────────────────────────────────────────────────────────────┐
│          Interfaz (PySide6) — pdfusion/ui/                  │
│  MainWindow → páginas Unir / Dividir / Firmar / …           │
│  Workers en segundo plano para no bloquear la ventana       │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│           Núcleo de documentos — pdfusion/core/             │
│  pdf_ops.py · compression.py · signing.py · provenance.py   │
│  signature_store.py · utils.py · errors.py                  │
└─────────────────────────────┬────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  PyMuPDF (fitz)         pypdf / pyHanko      Archivos locales
  render, unir, dividir,  cifrado, firma     (entrada/salida del
  compresión, extracción PAdES con           usuario)
  de páginas e imágenes  certificado
```

### Componentes principales

| Módulo | Responsabilidad |
|---|---|
| `pdfusion/app.py` | Arranque de la aplicación, configuración de la ventana y del tema. |
| `pdfusion/ui/main_window.py` | Ventana principal, barra lateral de navegación y cambio de herramientas. |
| `pdfusion/ui/pages/*.py` | Implementación de cada herramienta: Unir, Dividir, Firmar, Quitar contraseña y Comprimir. |
| `pdfusion/ui/workers.py` | Ejecuta operaciones pesadas en hilos en segundo plano y reporta progreso. |
| `pdfusion/ui/placement_preview.py` | Visor de vista previa con zoom, paneo y firma arrastrable. |
| `pdfusion/ui/signature_canvas.py` | Lienzo de dibujo de firma manuscrita e importación de imagen. |
| `pdfusion/ui/theme.py` y `ui/icons.py` | Tema visual ENTIC, estilos QSS e iconos vectoriales. |
| `pdfusion/core/pdf_ops.py` | Renderizado de páginas y operaciones de unión, división, desbloqueo y extracción. |
| `pdfusion/core/compression.py` | Perfiles de compresión y optimización de imágenes/fuentes/estructura. |
| `pdfusion/core/signing.py` | Firma con certificado digital (PAdES) y sello visible. |
| `pdfusion/core/provenance.py` | Marca invisible de procedencia en metadatos del PDF. |
| `pdfusion/core/signature_store.py` | Guardado local opcional de la última firma manuscrita. |

### Flujo de la firma visual con zoom

1. `SignPage` carga el PDF y solicita al núcleo el render de la página actual (`render_page_png`, con mayor resolución para que el zoom sea nítido).
2. `SignaturePlacementWidget` mantiene el mapa de la página, la firma y las proporciones de colocación (`x`, `y`, `width`) respecto de la página.
3. Los botones `+`, `−` y **Ajustar**, `Ctrl` + rueda y las teclas `+`, `-`, `0` cambian el factor de zoom entre 100 % y 400 % anclándose al cursor, a la firma visible o al centro del visor.
4. El desplazamiento (paneo) se limita para no dejar huecos y se recalcula al redimensionar la ventana.
5. Al arrastrar la firma se actualizan las proporciones de colocación; al confirmar, la operación se aplica a la página o rango seleccionado y se guarda el PDF de salida.
6. Al cambiar de página o documento se restablecen el zoom y el paneo.

### Marca invisible de procedencia

Todos los PDF creados o editados por ENTIC-PDF incluyen una marca de procedencia en sus **metadatos**:

- clave `/ENTICPDF` en el diccionario de información del PDF;
- `Producer` con la versión de ENTIC-PDF;
- palabra clave `ENTIC-PDF:editado`;
- token con la versión, la operación (`merge`, `split`, `compress`, `unlock`, `sign_visual`, `sign_certificate`), la fecha UTC y un UUID aleatorio.

La marca **no modifica las páginas ni guarda datos personales** (ni nombre de usuario, ni rutas, ni IP, ni número de serie del equipo). **No es un DRM** ni un mecanismo de protección: otras herramientas pueden eliminar o reescribir los metadatos. Se puede consultar con:

```python
from pdfusion.core import get_pdf_provenance

print(get_pdf_provenance("documento.pdf"))
```

La licencia prohíbe eliminar o falsificar intencionalmente esta marca para ocultar el uso de ENTIC-PDF.

### Almacenamiento local

- La firma manuscrita solo se guarda si el usuario marca **«Recordar mi firma»**, en `%LOCALAPPDATA%\ENTIC_PDF_Suite\firma.png`.
- Los registros técnicos se guardan en `%LOCALAPPDATA%\ENTIC_PDF_Suite\pdfusion.log` con rotación automática (1 MB, 3 copias).
- No se almacenan contraseñas de PDF, contraseñas de certificados ni el contenido de los documentos en los registros.

---

## Privacidad y datos locales

- **Sin red:** la aplicación no se conecta a Internet, no envía telemetría y no incorpora analítica ni publicidad.
- **Sin cuentas:** no hay registro, inicio de sesión ni servidores de ENTIC.
- **Sin datos ocultos:** los únicos datos locales son la firma recordada opcional y los registros técnicos rotativos.
- **Control del usuario:** para borrar los datos locales basta con eliminar `%LOCALAPPDATA%\ENTIC_PDF_Suite\` o los archivos indicados en `PRIVACY.md`.

Consulta el detalle completo en [`PRIVACY.md`](PRIVACY.md).

---

## Instalación y ejecución desde el código fuente

### Requisitos

- Windows 10 u 11 de 64 bits.
- Python 3.12 o superior (el entorno de desarrollo actual usa Python 3.15).
- PowerShell o terminal equivalente.

### Pasos

```powershell
# 1. Clonar el repositorio
git clone https://github.com/elnechis/ENTIC-PDF.git
cd ENTIC-PDF

# 2. Crear entorno virtual e instalar dependencias de ejecución
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Dependencias de desarrollo (pruebas, compilación y scripts)
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 4. Iniciar la aplicación
.\.venv\Scripts\python.exe pdfusion_launcher.py
```

También se puede iniciar con `.\.venv\Scripts\python.exe -m pdfusion`.

La versión de la aplicación se define en un único lugar (`pdfusion/__init__.py`) y se reutiliza en la interfaz y en `app_info.py`. El identificador `ENTIC_PDF_Suite` y la carpeta de datos locales son estables entre actualizaciones para conservar la firma recordada y los registros.

### Dependencias de ejecución

Las versiones están fijadas para compilaciones reproducibles (`requirements.txt`):

| Dependencia | Versión | Uso principal |
|---|---|---|
| PySide6-Essentials | 6.12.1 | Interfaz gráfica Qt |
| PyMuPDF | 1.28.2 | Renderizado, unión, división, firma visual y compresión |
| pypdf | 7.4.0 | Cifrado, descifrado y campos de firma |
| Pillow | 13.0.0 | Procesamiento de imágenes de firma |
| pyHanko | 0.38.2 | Firmas digitales PAdES con certificado |

Dependencias de desarrollo (`requirements-dev.txt`): `pytest`, `reportlab`, `cryptography` y `pyinstaller` en versiones fijadas.

---

## Compilación del ejecutable para Windows

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean ENTIC-PDF.spec
```

El ejecutable se genera en `dist\ENTIC-PDF.exe`. El archivo `.spec` incluye los recursos de la aplicación, `LICENSE`, `PRIVACY.md`, `SECURITY.md`, `THIRD_PARTY_NOTICES.md` y la carpeta `third_party_licenses/`.

> **Importante antes de distribuir el ejecutable:** debe resolverse la licencia de **PyMuPDF** (AGPL-3.0 o licencia comercial de Artifex) y cumplirse las obligaciones **LGPL** de **PySide6/Qt**. Publicar el código en GitHub no elimina esas obligaciones. Ver [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

---

## Pruebas y validación

```powershell
# Suite de pruebas automatizadas (65 pruebas)
.\.venv\Scripts\python.exe -m pytest tests -q

# Verificación de compilación de todos los módulos
.\.venv\Scripts\python.exe -m compileall -q pdfusion pdfusion_launcher.py

# Recorrido de humo de los cinco flujos de la interfaz
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe scripts\ui_flow_check.py
```

Las pruebas cubren operaciones de unión, división, compresión, firma visual, firma con certificado, desbloqueo, marca de procedencia y el comportamiento del zoom/paneo en la vista previa de firma (`tests/test_placement_preview.py`).

---

## Estructura del repositorio

```text
.
├── pdfusion/                    # Código fuente de la aplicación
│   ├── app.py                   # Arranque y configuración de la app
│   ├── app_info.py              # Identificador, versión y rutas de datos
│   ├── core/                    # Lógica de documentos y seguridad
│   │   ├── compression.py       # Perfiles de compresión
│   │   ├── errors.py            # Errores del dominio
│   │   ├── pdf_ops.py           # Operaciones PDF y renderizado
│   │   ├── provenance.py        # Marca invisible de procedencia
│   │   ├── signature_store.py   # Firma recordada local
│   │   ├── signing.py           # Firma PAdES con certificado
│   │   └── utils.py
│   ├── ui/                      # Interfaz gráfica
│   │   ├── icons.py             # Iconos vectoriales y logotipo
│   │   ├── main_window.py       # Ventana principal y navegación
│   │   ├── placement_preview.py # Vista previa con zoom/paneo
│   │   ├── signature_canvas.py  # Lienzo de firma manuscrita
│   │   ├── theme.py             # Tema QSS corporativo
│   │   ├── widgets.py           # Componentes reutilizables
│   │   ├── workers.py           # Tareas en segundo plano
│   │   └── pages/               # Páginas de cada herramienta
│   └── resources/               # Iconos de la aplicación
├── site/                        # Landing web estática y recursos
│   ├── index.html
│   ├── privacidad.html
│   ├── licencia.html
│   ├── 404.html
│   ├── assets/                  # CSS, JS, imágenes y capturas WebP
│   ├── .htaccess                # CSP, cabeceras de seguridad y caché
│   ├── robots.txt
│   ├── sitemap.xml
│   ├── llms.txt
│   └── site.webmanifest
├── docs/                        # Documentación e infografía
│   ├── SEO.md                   # Estrategia SEO y medición
│   ├── DEPLOYMENT.md            # Despliegue Hostinger/GitHub
│   └── entic-pdf-infografia.*   # Material gráfico
├── scripts/                     # Utilidades de desarrollo
│   ├── make_icons.py
│   ├── ui_flow_check.py
│   └── ui_screenshots.py
├── tests/                       # Pruebas automatizadas
├── third_party_licenses/        # Textos de licencias de terceros
├── .github/workflows/           # Despliegue automático de la landing
├── ENTIC-PDF.spec               # Configuración de PyInstaller
├── pdfusion_launcher.py         # Lanzador del ejecutable
├── requirements.txt             # Dependencias de ejecución
├── requirements-dev.txt         # Dependencias de desarrollo
├── LICENSE                      # Licencia source-available
├── PRIVACY.md                   # Política de privacidad
├── SECURITY.md                  # Política de seguridad
└── THIRD_PARTY_NOTICES.md       # Avisos de terceros
```

---

## Landing web, SEO y despliegue

La landing oficial está en `site/` y está configurada para publicarse en `https://entic-pdf.enticsas.com` (subdominio y enlaces ajustables en `site/assets/js/config.js`):

- Sitio estático propio (HTML, CSS y JavaScript sin CDN ni fuentes externas).
- SEO on-page y datos estructurados JSON-LD (`Organization`, `WebSite`, `WebPage`, `SoftwareApplication`, `HowTo`, `FAQPage` y `BreadcrumbList`).
- `robots.txt`, `sitemap.xml`, `llms.txt` y `site.webmanifest`.
- `.htaccess` con Content Security Policy estricta, cabeceras de seguridad, compresión y caché.
- Botón flotante de WhatsApp y contacto comercial en todo el sitio (WhatsApp **301 406 8431**).
- Despliegue automático a Hostinger desde GitHub Actions: `.github/workflows/deploy-hostinger.yml`.

Documentación detallada:

- Estrategia SEO y palabras clave: [`docs/SEO.md`](docs/SEO.md).
- Subdominio, secretos de despliegue, release y CSP: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Automatización de web y APP (CI/CD)

El repositorio incluye dos workflows de GitHub Actions:

| Cambio en | Workflow | Resultado |
|---|---|---|
| `site/**` | `Deploy landing to Hostinger` | Publica la landing en Hostinger por FTP/FTPS |
| Código de la APP, pruebas, dependencias o archivos legales | `Build and release ENTIC-PDF` | Ejecuta `pytest`, compila `ENTIC-PDF.exe` y publica un release |
| Etiqueta `v*` | `Build and release ENTIC-PDF` | Publica un release con esa versión |

Flujo normal:

```powershell
git add .
git commit -m "descripcion del cambio"
git push origin main
```

GitHub Actions hace el resto. La descarga de la landing
(`releases/latest/download/ENTIC-PDF.exe`) apunta siempre al último release.

Requisitos y detalles:

- Secretos `FTP_SERVER`, `FTP_USERNAME`, `FTP_PASSWORD` y `FTP_SERVER_DIR` para
  la web.
- Permiso **Read and write** en **Settings → Actions → General → Workflow
  permissions** para publicar releases.
- La versión se cambia en `pdfusion/__init__.py` (`__version__`).

Guía completa: [`docs/AUTOMATION.md`](docs/AUTOMATION.md).

> La APP no se autoactualiza en segundo plano porque funciona sin conexión y sin
> telemetría. Lo automático es la compilación y publicación del release; el
> usuario descarga la nueva versión desde la web o GitHub.

---

## Seguridad

- **Procesamiento local:** sin código de red, telemetría ni cuentas de usuario.
- **Dependencias fijadas** en `requirements.txt` y `requirements-dev.txt`.
- **Pruebas obligatorias** antes de publicar: `pytest`, `compileall` y recorrido de humo de la interfaz.
- **Sin secretos en el repositorio:** no se permiten contraseñas, claves privadas, certificados `.pfx` reales ni tokens. Los certificados de `tests/` son de prueba.
- **Reporte de vulnerabilidades:** no publiques vulnerabilidades en issues públicos; usa los **GitHub Security Advisories** del repositorio o los canales oficiales de ENTIC.

Consulta [`SECURITY.md`](SECURITY.md) para el proceso completo, plazos de respuesta e investigación autorizada.

---

## Licencia y condiciones de uso

ENTIC-PDF se distribuye bajo la **Licencia de Código Disponible y Suscripción Comercial ENTIC-PDF v1.0** ([`LICENSE`](LICENSE)):

| Usuario | Condición |
|---|---|
| Persona natural (uso personal) | Uso gratuito para uso interno |
| Organización con **25 empleados o menos** (incluidas empresas vinculadas) | Uso gratuito para uso interno |
| Organización con **más de 25 empleados** | Requiere **Suscripción Comercial** vigente |

Puntos clave:

- **Source-available, no open source:** el código se publica para transparencia, auditoría, seguridad y colaboración; no es una licencia aprobada por la OSI.
- El uso gratuito es **no exclusivo, no transferible y revocable**, limitado a uso interno.
- No se permite redistribuir, revender, alquilar, sublicenciar ni ofrecer el software como SaaS o servicio gestionado sin autorización escrita de ENTIC.
- Las modificaciones deben conservar los avisos de autoría y las licencias de terceros.
- Las contribuciones (pull requests) se aceptan bajo las condiciones de la sección 5 de la licencia.
- La marca invisible de procedencia no puede eliminarse ni falsificarse intencionalmente para ocultar el uso de ENTIC-PDF.
- La licencia se rige por las leyes de la República de Colombia.

### Licencias de terceros

El software usa componentes con sus propias licencias. Antes de distribuir el ejecutable o cualquier binario compilado:

- **PyMuPDF** es dual: **AGPL-3.0** o **licencia comercial de Artifex**. Si ENTIC-PDF se distribuye bajo una licencia distinta de la AGPL-3.0, se debe obtener una licencia comercial de Artifex o sustituir el componente.
- **PySide6/Qt** se distribuye bajo **LGPL-3.0** u otras alternativas; deben conservarse avisos, incluir la licencia y permitir la sustitución de las bibliotecas.
- **pypdf** (BSD-3-Clause), **Pillow** (MIT-CMU), **pyHanko** (MIT), **cryptography** (Apache-2.0/BSD-3-Clause), **reportlab** (BSD, solo pruebas) y **PyInstaller** (GPL-2.0-or-later con excepción de empaquetado) tienen sus propios avisos.

Los textos completos están en [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) y en `third_party_licenses/`.

---

## Publicación del código, auditoría y firma de confianza

El código fuente se publica en este repositorio para que cualquier persona u organización pueda **revisar, auditar y verificar** cómo funciona ENTIC-PDF antes de usarlo, y para dar cumplimiento a las obligaciones de transparencia y a las licencias de terceros aplicables.

- El repositorio **no contiene** secretos, tokens ni certificados reales.
- Las instrucciones de instalación y compilación permiten reproducir el ejecutable a partir del código publicado.
- Las contribuciones y reportes de seguridad son bienvenidos según [`SECURITY.md`](SECURITY.md).
- **La publicación del código no equivale a un certificado de confianza ni sustituye la firma de código.** Para que Windows reconozca oficialmente un ejecutable como firmado se requiere un certificado de firma de código (Authenticode) emitido por una entidad certificadora y firmar los binarios de cada versión; ese proceso es independiente de publicar el código fuente. ENTIC-PDF no afirma tener dicha firma ni un certificado de confianza emitido.

---

## Estado del proyecto

- **Versión actual:** 1.0.1.
- **Plataforma:** Windows 10/11 de 64 bits.
- **Interfaz:** español (Colombia), tema corporativo ENTIC.
- **Pruebas:** 65 pruebas automatizadas aprobadas; flujos de interfaz verificados.
- **Publicación del ejecutable:** la distribución del binario está condicionada a resolver la licencia de PyMuPDF y las obligaciones LGPL de PySide6, y a revisar legalmente la licencia antes de publicar el repositorio o la web.

---

## Contacto

Para hablar con ENTIC sobre ENTIC-PDF, suscripciones comerciales, soporte o permisos:

- **WhatsApp:** [301 406 8431](https://wa.me/573014068431) — también disponible mediante el botón flotante de la landing.
- **Sitio web:** [www.enticsas.com](https://www.enticsas.com).
- **GitHub:** [github.com/elnechis/ENTIC-PDF](https://github.com/elnechis/ENTIC-PDF).

---

## Documentos relacionados

| Documento | Contenido |
|---|---|
| [`LICENSE`](LICENSE) | Licencia source-available y condiciones de la Suscripción Comercial |
| [`PRIVACY.md`](PRIVACY.md) | Datos locales, marca invisible de procedencia y eliminación |
| [`SECURITY.md`](SECURITY.md) | Reporte de vulnerabilidades y controles de seguridad |
| [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | Licencias y obligaciones de componentes de terceros |
| [`docs/SEO.md`](docs/SEO.md) | Estrategia SEO, palabras clave y medición |
| [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) | Despliegue a Hostinger, subdominio, CSP y release |
| [`docs/AUTOMATION.md`](docs/AUTOMATION.md) | Workflows de GitHub Actions para publicar web y APP automáticamente |

---

© 2026 ENTIC Consultant S.A.S. Todos los derechos reservados.
