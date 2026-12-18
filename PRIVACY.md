# Política de Privacidad de ENTIC-PDF

**Titular:** ENTIC Consultant S.A.S.

## Resumen

ENTIC-PDF procesa los documentos **localmente** en el equipo del usuario. La
aplicación no se conecta a Internet, no envía telemetría, no crea cuentas y no
comparte documentos, contraseñas, firmas ni certificados con ENTIC ni con
terceros.

## Datos que se procesan localmente

| Dato | Dónde se guarda | Cuándo |
|---|---|---|
| Documentos PDF de entrada y salida | En la ruta elegida por el usuario | Durante cada operación |
| Firma manuscrita recordada | `%LOCALAPPDATA%\ENTIC_PDF_Suite\firma.png` | Solo si el usuario marca «Recordar mi firma» |
| Registros técnicos | `%LOCALAPPDATA%\ENTIC_PDF_Suite\pdfusion.log` (rotación de 1 MB, 3 copias) | Durante la ejecución |

No se almacenan contraseñas de PDF, contraseñas de certificados `.pfx/.p12` ni
el contenido de los documentos en los registros.

## Marca invisible de procedencia en PDF

Los PDF creados o editados por ENTIC-PDF incluyen una marca invisible en sus
metadatos:

- clave `/ENTICPDF` dentro del diccionario de información del PDF;
- `Producer` con la versión de ENTIC-PDF;
- palabra clave `ENTIC-PDF:editado`.

La marca contiene únicamente versión, operación, fecha UTC y un identificador
aleatorio del archivo de salida. **No contiene nombre de usuario, ruta local,
IP, número de serie ni identificadores del equipo.** No es un mecanismo DRM y
puede ser eliminada por otras herramientas que reescriban los metadatos. Para
consultarla en un PDF se puede usar `get_pdf_provenance` del módulo
`pdfusion.core` o inspeccionar los metadatos del archivo.

## Datos que NO se recopilan

- No hay telemetría, analítica, publicidad ni rastreo.
- No hay conexiones de red desde la aplicación.
- No se recopilan nombres, correos, direcciones IP ni ubicación.
- No se transmiten los PDF, firmas ni certificados a servidores externos.
- No se vende ni comparte información con terceros.

## Conservación y eliminación

El usuario controla los archivos locales. Para eliminar los datos guardados por
la aplicación:

1. Desmarca «Recordar mi firma» o elimina
   `%LOCALAPPDATA%\ENTIC_PDF_Suite\firma.png`.
2. Elimina `%LOCALAPPDATA%\ENTIC_PDF_Suite\pdfusion.log` y sus copias rotadas.
3. Elimina los PDF de salida que ya no necesites.

## Seguridad

Consulta `SECURITY.md` para reportar vulnerabilidades y conocer los controles
de seguridad. La protección de los archivos locales depende también de las
copias de seguridad, permisos de Windows y el cifrado del disco del usuario.

## Cambios

Los cambios sustanciales de esta política se publicarán en el repositorio
oficial y en las notas de la versión. El uso continuado tras la fecha de
actualización implica la aceptación de la nueva versión, sin perjuicio de los
derechos legalmente irrenunciables.
