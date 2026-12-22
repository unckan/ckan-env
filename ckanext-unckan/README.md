[![Tests](https://github.com/unckan/ckan-env/workflows/Test%20Build/badge.svg?branch=main)](https://github.com/unckan/ckan-env/actions)

# CKAN unckan extension

CKAN extension to track users activities on the site through the CKAN API.

## Requirements

Compatibility with core CKAN versions:

| CKAN version    | Compatible?   |
| --------------- | ------------- |
| 2.10            | Yes           |
| 2.11            | Yes           |


## Config settings

None at present

## License

[AGPL](https://www.gnu.org/licenses/agpl-3.0.en.html)

## Sincronización de CSV externos

Yacron ejecuta `ckan sync-external-csv` a las 05:00 UTC. En
`ckan.ini`, definir `unckan.csv.origins` con los orígenes de confianza separados
por espacios (esquema, host y puerto opcional, sin ruta ni barra final).
Usar la URL directa del CSV, sin redirecciones.

En la pestaña **Sincronización CSV** del dataset, los editores pueden elegir
la revisión diaria, semanal (lunes) o desactivarla. La opción se guarda en
`unckan_csv_frequency` y se aplica a todos los CSV externos permitidos.
La sincronización está desactivada por defecto.

Sin datasets configurados el comando no hace solicitudes. Incluye datasets
privados y omite archivos subidos a CKAN. Las cabeceras se conservan en Redis
por 30 días y se reutilizan cuando XLoader confirma la carga. Un 304 evita
la descarga. Con un 200, XLoader descarga el CSV y compara su hash.
En este entorno, XLoader rechaza archivos mayores a 10.000.000 bytes
(`ckanext.xloader.max_content_length`) y conserva la carga anterior. El valor
predeterminado de `ckanext.xloader.max_excerpt_lines` es 0. Si se habilitan
extractos, el hash solo cubre el extracto y puede omitir cambios posteriores.
El resultado `submitted` confirma el envío a la cola. Verificar el estado
de XLoader para confirmar la carga en el DataStore.
