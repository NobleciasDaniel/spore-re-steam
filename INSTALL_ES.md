# Instalación y estado de Spore para Android

**Todavía no hay un APK de este fork que haya demostrado funcionar con Steam.**
Las herramientas de compilación están verificadas parcialmente. El ejecutable
Steam adquirido ya fue identificado y presenta indicios de protección que esta
arquitectura no admite; falta una vía compatible y pruebas en el teléfono. No instales los APK
sintéticos usados para comprobar herramientas.

## Preparar el Mac

Desde `~/Developer/spore-re-steam`:

```sh
make bootstrap
make doctor
make test
```

`doctor` termina con error mientras falten el ejecutable y los metadatos. Eso es
un diagnóstico esperado, no una compilación fallida del juego.

## Descargar tu contenido autorizado

Ejecuta en tu propia Terminal:

```sh
scripts/download-steam.sh --session
```

En SteamCMD usa `login TU_CUENTA` y escribe la contraseña y Steam Guard únicamente
cuando lo pida Valve. Comprueba las licencias con `licenses_for_app 17390`,
`licenses_for_app 17440` y `licenses_for_app 24720`. Después usa `quit`.

Para Galactic Adventures autorizado:

```sh
scripts/download-steam.sh --download 24720
```

No compartas contraseñas ni archivos de sesión. La descarga usa Windows como
plataforma y se guarda fuera del repositorio. No hace falta ejecutar el juego
de Windows en el Mac. La herramienta exige 15 GiB libres como margen inicial.
No descargues todas las aplicaciones en la misma carpeta: pueden sustituirse
archivos de versiones diferentes.

Cuando termine, crea el inventario según `STEAM_COMPATIBILITY.md`. Si la
verificación dice que el ejecutable no está soportado, conserva los archivos y
el informe para el análisis. No cambies el hash de referencia para saltarlo.

## Cuando exista un APK compatible

1. Conecta el teléfono por USB, activa depuración USB y autoriza el Mac.
2. Comprueba el APK con `scripts/verify-apk.sh /ruta/privada/spore.apk`.
3. Instálalo con `scripts/install-device.sh /ruta/privada/spore.apk`.
4. Copia las carpetas verificadas `Data`, `DataEP1`, `SporebinEP1` y, si procede,
   `bp1content` a `/sdcard/Spore`, revisando antes cualquier contenido existente.
5. Abre el juego, concede acceso a los archivos cuando lo solicite y selecciona
   español. La interfaz del port usa el idioma del teléfono.
6. Crea una partida de prueba nueva. Comprueba controles, sonido, todas las
   etapas, Galactic Adventures y guardar/cargar. Repite con el Mac apagado.

Si Android rechaza una firma diferente de una instalación existente, no
desinstales ni borres datos: primero hay que conservar las partidas y resolver
la actualización. Las herramientas no borran datos ni fuerzan una degradación.

No hay resultados de pruebas físicas todavía. El procedimiento completo está
en `DEVICE_TESTING.md`; los bloqueos y pruebas ejecutadas están en `BLOCKERS.md`
y `TEST_RESULTS.md`.
