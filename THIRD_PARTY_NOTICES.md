# Avisos de Terceros — ENTIC-PDF

ENTIC-PDF utiliza las siguientes dependencias. Cada componente conserva sus
propios derechos de autor y licencia. Los textos disponibles en la instalación
se incluyen en `third_party_licenses/`.

| Componente | Versión | Licencia | Uso |
|---|---|---|---|
| PySide6-Essentials | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only (también comercial Qt) | Interfaz gráfica |
| PyMuPDF | 1.28.2 | Dual: GNU AGPL 3.0 o licencia comercial de Artifex | Lectura, renderizado, unión, división, firma visual y compresión |
| pypdf | 7.4.0 | BSD-3-Clause | Cifrado, descifrado y campos de firma |
| Pillow | 13.0.0 | MIT-CMU (HPND) | Procesamiento de imágenes de firma |
| pyHanko | 0.38.2 | MIT | Firmas digitales PAdES con certificado |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | Criptografía usada por pyHanko |
| reportlab | 5.1.3 | BSD | Solo pruebas y fixtures de desarrollo |
| PyInstaller | 6.22.3 | GPL-2.0-or-later con excepción para empaquetar programas no libres | Solo compilación del ejecutable |

## Obligaciones importantes antes de distribuir

### PyMuPDF — AGPL-3.0 o licencia comercial

PyMuPDF es un componente **dual**. Si ENTIC-PDF se distribuye como ejecutable o
código bajo una licencia distinta de la AGPL-3.0, ENTIC debe obtener una
**licencia comercial de Artifex** antes de distribuir el Software, o sustituir
PyMuPDF por una biblioteca con licencia compatible con la licencia de
ENTIC-PDF. La publicación del código en GitHub no elimina esta obligación.

Si se optara por cumplir la AGPL-3.0, habría que liberar el código completo de
ENTIC-PDF bajo AGPL-3.0, lo que impediría exigir Suscripción Comercial a las
empresas de más de 25 empleados.

Texto de licencia comercial e información de contacto:
<https://artifex.com/licensing/>.

### PySide6 / Qt — LGPL-3.0 u otras alternativas

La distribución del ejecutable debe conservar los avisos de copyright, incluir
la licencia LGPL aplicable, informar cómo obtener el código fuente de Qt/PySide6
y permitir la sustitución de las bibliotecas dinámicas. Consulta
`third_party_licenses/PySide6-Essentials/` y
<https://www.qt.io/licensing/>.

### Componentes permisivos

pypdf (BSD-3-Clause), Pillow (MIT-CMU), pyHanko (MIT), cryptography
(Apache-2.0/BSD-3-Clause), ReportLab (BSD) y la excepción de PyInstaller
permiten el uso y la distribución en programas propietarios siempre que se
conserven sus avisos de copyright y textos de licencia. Esos textos están en
`third_party_licenses/`.

## Marcas y recursos gráficos

El nombre **ENTIC**, **ENTIC-PDF**, el logotipo corporativo y los iconos
generados a partir de él son bienes de ENTIC Consultant S.A.S. o se usan con
autorización. La licencia de software no concede derechos sobre marcas ni sobre
recursos de imagen ajenos a ENTIC. No se deben incorporar fuentes, iconos o
recursos de terceros sin licencia compatible.

## Otros recursos

- Los iconos de la interfaz se dibujan por código en `pdfusion/ui/icons.py`.
- El logotipo de ENTIC se basa en el recurso corporativo
  `pdfusion/resources/logo_entic.png`.
- Las pruebas generan PDFs y certificados sintéticos localmente.

## Contacto

Para consultas sobre licenciamiento o cumplimiento de derechos de autor,
contacta a ENTIC Consultant S.A.S. mediante los canales publicados en el
repositorio oficial.
