# Política de Seguridad de ENTIC-PDF

## Versiones soportadas

| Versión | Soporte de seguridad |
|---|---|
| 1.0.x (rama `main`) | Sí, versión vigente |
| Anteriores | No; actualizar a la última versión publicada |

## Cómo reportar una vulnerabilidad

**No publiques vulnerabilidades en issues públicos.**

Utiliza **GitHub Security Advisories** del repositorio oficial (*Security* →
*Report a vulnerability*). En el reporte incluye:

- versión de ENTIC-PDF y sistema operativo;
- descripción del impacto y pasos mínimos para reproducirlo;
- archivo PDF o prueba de concepto **sin datos personales reales**;
- si lo deseas, una propuesta de corrección.

También puedes contactar a ENTIC Consultant S.A.S. mediante los canales
publicados en el perfil del repositorio. No envíes contraseñas, certificados
privados reales ni documentos confidenciales.

### Compromisos de respuesta

- Acuse de recibo: hasta **3 días hábiles**.
- Evaluación inicial: hasta **7 días hábiles**.
- Coordinación de corrección y publicación: según gravedad, con un objetivo de
  **90 días** o el plazo acordado para divulgación coordinada.

No se garantiza recompensa económica. Se reconocerá la autoría si el
investigador lo solicita y no existe impedimento legal.

## Investigación de seguridad autorizada

Consideramos «investigación de buena fe» la que:

- se realiza sobre copias propias o con autorización expresa;
- evita acceder, modificar o divulgar datos de terceros;
- evita ataques de denegación de servicio, ingeniería social o acceso físico no
  autorizado;
- usa solo datos de prueba y notifica de inmediato cualquier exposición
  accidental de información.

Esta política no autoriza accesos ilícitos ni exime de responsabilidad por
daños. Las actividades conformes se tratarán como divulgación coordinada.

## Controles y prácticas de desarrollo seguro

- **Procesamiento local:** la aplicación no incluye código de red, telemetría
  ni cuentas de usuario; los PDF se procesan en el equipo del usuario.
- **Dependencias fijadas:** las versiones se fijan en `requirements.txt` y
  `requirements-dev.txt`. Antes de publicar una versión se revisan avisos de
  seguridad y licencias de las dependencias.
- **Pruebas:** cada cambio debe pasar `pytest tests -q` y
  `python -m compileall` antes de publicar.
- **Secretos:** no se permiten contraseñas, claves privadas, certificados `.pfx`
  reales ni tokens en el repositorio. Los certificados de `tests/` son
  sintéticos y solo para pruebas.
- **Contraseñas:** las contraseñas de PDF y certificados se mantienen en memoria
  durante la operación y no se escriben en logs ni en disco.
- **Registros:** los logs se escriben localmente con rotación y no incluyen
  contraseñas ni contenido de los documentos.
- **Marca de procedencia:** los PDF generados incluyen metadatos invisibles de
  procedencia (versión, operación, fecha UTC y UUID aleatorio, sin datos
  personales) para trazabilidad. No es un mecanismo DRM ni sustituye controles
  de acceso.
- **Escritura atómica:** las salidas se escriben primero en temporales y se
  reemplazan de forma atómica para evitar archivos corruptos.
- **Privacidad:** la firma manuscrita recordada es opcional y se guarda
  únicamente en `%LOCALAPPDATA%\ENTIC_PDF_Suite`. Ver `PRIVACY.md`.

## Licencias y derechos de autor

- El código propio de ENTIC se distribuye bajo `LICENSE` (source-available con
  Suscripción Comercial para organizaciones de más de 25 empleados).
- No se deben copiar al repositorio fragmentos de código, fuentes, imágenes ni
  recursos de terceros sin licencia compatible y sin conservar sus avisos.
- Las licencias de terceros están en `THIRD_PARTY_NOTICES.md` y en
  `third_party_licenses/`.
- **Bloqueo de publicación de binarios:** PyMuPDF se distribuye bajo
  AGPL-3.0 o licencia comercial de Artifex. Antes de entregar el ejecutable de
  ENTIC-PDF bajo una licencia no AGPL, ENTIC debe obtener la licencia comercial
  de Artifex o sustituir PyMuPDF por una biblioteca con licencia compatible.
  De igual forma, deben cumplirse los avisos y obligaciones LGPL de PySide6.
- No se deben eliminar avisos de copyright ni usar marcas de terceros sin
  autorización.

## Lista de verificación antes de publicar una versión

- [ ] Pruebas automatizadas y `compileall` en verde.
- [ ] Revisar dependencias, avisos de seguridad y obligaciones de licencia.
- [ ] Verificar que no haya secretos, certificados reales ni datos personales.
- [ ] Recompilar el ejecutable con `ENTIC-PDF.spec`.
- [ ] Verificar la marca de procedencia en las salidas de las seis operaciones.
- [ ] Adjuntar `LICENSE`, `PRIVACY.md`, `THIRD_PARTY_NOTICES.md` y
      `third_party_licenses/` a la distribución.
- [ ] Comunicar cambios sustanciales de licencia o privacidad en las notas de
      la versión.
