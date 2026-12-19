# Automatización de la web y de la APP

Este documento explica cómo se publican automáticamente la landing y el
ejecutable de ENTIC-PDF cada vez que se hace un cambio en el repositorio.

## Resumen

| Qué cambia | Workflow | Resultado |
|---|---|---|
| `site/**` | `Deploy landing to Hostinger` | Sube la landing a Hostinger por FTP/FTPS |
| `pdfusion/**`, `tests/**`, `ENTIC-PDF.spec`, dependencias o archivos legales | `Build and release ENTIC-PDF` | Ejecuta pruebas, compila `ENTIC-PDF.exe` y publica un release |
| Etiqueta `v*` | `Build and release ENTIC-PDF` | Compila y publica un release con esa etiqueta |
| Manual | Ambos workflows | Se pueden lanzar desde **Actions → Run workflow** |

Los workflows están en:

- `.github/workflows/deploy-hostinger.yml`
- `.github/workflows/build-windows.yml`

## 1. Publicación automática de la página

### Cuándo se ejecuta

Cada `push` a `main` que modifique algo dentro de `site/` o el propio workflow
de despliegue.

### Qué hace

1. Verifica que existan `index.html`, `.htaccess`, `404.html`, las páginas
   legales, `robots.txt`, `sitemap.xml`, `llms.txt` y los archivos principales
   de `assets/`.
2. Comprueba que estén configurados los secretos de FTP.
3. Sincroniza el contenido de `site/` con la carpeta remota indicada en
   `FTP_SERVER_DIR`.

### Secretos necesarios

En GitHub: **Settings → Secrets and variables → Actions → New repository secret**.

| Secreto | Ejemplo | Descripción |
|---|---|---|
| `FTP_SERVER` | `ftp.enticsas.com` | Host FTP que muestra Hostinger |
| `FTP_USERNAME` | `u123456789` | Usuario FTP |
| `FTP_PASSWORD` | `********` | Contraseña FTP (no la de hPanel) |
| `FTP_SERVER_DIR` | `/entic-pdf/` | Ruta a la carpeta del subdominio relativa a la raíz del usuario FTP, empezando y terminando en `/` |

#### Cómo obtener los valores en Hostinger

1. En **hPanel**, abre **Sitios web → enticsas.com → Administrar**.
2. En la barra lateral, entra a **Archivos → Cuentas FTP**.
3. Allí aparecen el **host FTP** (puede ser `ftp.enticsas.com` o una IP),
   el **usuario FTP** y el **puerto 21**. Si no sabes la contraseña, pulsa
   **Cambiar contraseña FTP** y guarda la nueva.
4. Para la ruta, abre **Archivos → Administrador de archivos** y localiza la
   carpeta raíz de `entic-pdf.enticsas.com`. Lo habitual es
   `public_html/entic-pdf`.
5. `FTP_SERVER_DIR` se escribe **relativo a la carpeta donde entra el usuario
   FTP**:
   - Si la cuenta FTP entra en `public_html` (lo habitual), la ruta es
     `/entic-pdf/`.
   - Si al conectarte con FileZilla ves `public_html` al inicio, la ruta es
     `/public_html/entic-pdf/`.
   - Opción recomendada: crea una cuenta FTP dedicada con directorio
     `public_html/entic-pdf`. Esa cuenta entra directamente al subdominio y
     `FTP_SERVER_DIR` se escribe como `/`.

También se puede crear el entorno **`production`** en
**Settings → Environments** si se quieren usar secretos de entorno.

### Cómo comprobarlo

1. Abre **Actions → Deploy landing to Hostinger**.
2. Entra a la ejecución más reciente.
3. Debe terminar en verde y mostrar el paso **Desplegar por FTP/FTPS**.
4. Abre `https://entic-pdf.enticsas.com` y recarga con `Ctrl + F5`.

Si falla:

- **Falta el secreto `FTP_...`**: créalo en Settings → Secrets.
- **Error 530 / autenticación**: revisa usuario y contraseña FTP en hPanel.
- **La web sigue igual**: confirma que `FTP_SERVER_DIR` apunta a la carpeta
  correcta y que no quedó una subcarpeta `site/` dentro de `public_html`.

## 2. Compilación y release automático de la APP

### Cuándo se ejecuta

Cada `push` a `main` que modifique:

- `pdfusion/**`
- `tests/**`
- `ENTIC-PDF.spec`
- `pdfusion_launcher.py`
- `requirements.txt` o `requirements-dev.txt`
- `third_party_licenses/**`
- `LICENSE`, `PRIVACY.md`, `SECURITY.md` o `THIRD_PARTY_NOTICES.md`
- el propio workflow `build-windows.yml`

También se ejecuta al subir una etiqueta `v*` (por ejemplo `v1.0.2`) o de forma
manual desde **Actions → Build and release ENTIC-PDF → Run workflow**.

### Qué hace

1. Instala Python 3.12 y las dependencias fijadas.
2. Ejecuta `pytest tests -q` con Qt en modo `offscreen`.
3. Compila con `pyinstaller --noconfirm --clean ENTIC-PDF.spec`.
4. Verifica que `dist/ENTIC-PDF.exe` exista y pese más de 50 MB.
5. Genera `dist/ENTIC-PDF.exe.sha256`.
6. Publica un release con:
   - `ENTIC-PDF.exe`
   - `ENTIC-PDF.exe.sha256`
   - notas generadas automáticamente

El enlace de descarga de la landing:

```text
https://github.com/elnechis/ENTIC-PDF/releases/latest/download/ENTIC-PDF.exe
```

siempre apunta al último release publicado. No hay que cambiar la web en cada
versión.

### Versionado

La versión de la app se define en un único lugar:

```python
# pdfusion/__init__.py
__version__ = "1.0.1"
```

- Si haces un `push` normal a `main`, el workflow crea una etiqueta automática
  `v1.0.1-build.N.M` y publica el release como **latest**.
- Si quieres una versión formal, cambia `__version__` y sube una etiqueta:

```powershell
# Ejemplo: nueva versión 1.0.2
# 1. Edita pdfusion/__init__.py y pon __version__ = "1.0.2"
git add pdfusion/__init__.py
git commit -m "chore: version 1.0.2"
git tag v1.0.2
git push origin main --tags
```

### Permisos necesarios

El workflow usa el `GITHUB_TOKEN` del repositorio con `contents: write` para
crear el release. Si falla con **403**:

1. Ve a **Settings → Actions → General**.
2. En **Workflow permissions** selecciona **Read and write permissions**.
3. Guarda y vuelve a ejecutar el workflow.

### Cómo comprobarlo

1. Abre **Actions → Build and release ENTIC-PDF**.
2. Confirma que pasaron las pruebas y la compilación.
3. Abre **Releases** y verifica que el release tenga los dos archivos.
4. Descarga `ENTIC-PDF.exe` y comprueba el checksum:

```powershell
Get-FileHash .\ENTIC-PDF.exe -Algorithm SHA256
Get-Content .\ENTIC-PDF.exe.sha256
```

Los dos valores deben coincidir.

## 3. Flujo de trabajo recomendado

```text
Editas archivos
      │
      ├── cambios en site/ ─────────► push a main ─► deploy a Hostinger
      │
      └── cambios en la APP ────────► push a main ─► pruebas ─► build ─► release
```

Pasos:

```powershell
git status
git add .
git commit -m "descripcion del cambio"
git push origin main
```

Luego revisa **Actions** en GitHub. No hace falta subir archivos a Hostinger a
mano ni compilar el `.exe` en el equipo local.

## 4. Nota sobre la actualización dentro de la APP

La APP está diseñada para funcionar **sin conexión y sin telemetría**. Por eso
no consulta Internet ni se actualiza sola en segundo plano: eso rompería la
promesa de privacidad publicada en `PRIVACY.md` y en la landing.

Lo que sí es automático es la **publicación de la nueva versión**: cuando hay un
cambio, GitHub compila y publica el release, y el botón de descarga de la web
entrega siempre la última versión. El usuario descarga e instala el nuevo
`ENTIC-PDF.exe`.

Si en el futuro se quiere un aviso de actualización dentro de la APP, debe
hacerse como una función **opcional y consentida**, actualizando antes la
política de privacidad y la landing para informar que la app consulta GitHub.

## 5. Limitaciones y pendientes

- **Firma de código:** el workflow no firma el `.exe` con Authenticode. Para
  evitar avisos de SmartScreen se necesita un certificado de firma de código y
  añadir el paso de firma al workflow.
- **Licencias de terceros:** antes de distribuir el binario deben resolverse las
  obligaciones de PyMuPDF (AGPL-3.0 o licencia comercial de Artifex) y de
  PySide6/Qt (LGPL-3.0). Publicar el código no elimina esas obligaciones.
- **Secretos:** nunca subas el token de GitHub ni contraseñas FTP al
  repositorio. Usa siempre **GitHub Secrets**.
