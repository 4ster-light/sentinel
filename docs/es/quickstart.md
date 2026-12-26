# Inicio rápido

Esta página inicia un proceso y muestra los comandos de cada día.

## 1. Instalar

```bash
uv tool install sentinel-pm
```

Otros canales: [Instalación](install.md).

## 2. Iniciar un proceso

```bash
sentinel run "python worker.py" --name worker
```

- `--name` da un nombre estable al proceso. Los comandos siguientes aceptan el nombre o el ID numérico.
- Sin `--name`, Sentinel deriva el nombre del comando.
- Añade `--restart` y ejecuta `sentinel daemon start` cuando el monitor local deba reiniciar el proceso al terminar.

El comando se inicia en segundo plano. Sentinel guarda el PID, el comando, el directorio de trabajo y las rutas de registro.

## 3. Inspeccionar

```bash
sentinel list
sentinel status worker
sentinel dashboard
```

`sentinel list` muestra todos los procesos gestionados y su estado. `sentinel status worker` muestra el PID, el estado, la CPU, la memoria, el tiempo activo, la opción de reinicio, el grupo, las dependencias, el directorio de trabajo, el comando y las rutas de registro. `sentinel dashboard` y `sentinel dash` muestran una tabla en vivo de solo lectura.

## 4. Leer los registros

```bash
sentinel logs worker
sentinel logs worker --follow
```

El valor predeterminado son las últimas 50 líneas. `--follow` muestra las líneas nuevas hasta que pulses `Ctrl+C`.

## 5. Detener e iniciar

```bash
sentinel stop worker
sentinel restart worker
```

`sentinel stop` envía `SIGTERM` al grupo de procesos. Usa `--force` para enviar `SIGKILL`.

## 6. Usar un archivo de configuración

`sentinel up` inicia todos los procesos de un archivo. Sentinel busca `sentinel.toml`, `sentinel.yaml` y `sentinel.yml` en el directorio actual.

```toml
[processes.db]
cmd = "postgres -D /srv/db"
restart = true

[processes.web]
cmd = "python app.py"
depends_on = ["db"]
group = "api"
```

```bash
sentinel up
```

Consulta [Configuración](reference/config.md) para ver todas las claves.

## 7. Delegar en systemd

Cuando un proceso deba sobrevivir al cierre de sesión o al reinicio, imprime una unidad de usuario de systemd:

```bash
sentinel unit systemd web
```

Detén antes la instancia gestionada por Sentinel y sigue los pasos de `systemctl --user` impresos. Consulta [Delegación a systemd](guide/systemd.md).

## Límites

- Usa Nix, devenv o direnv para definir entornos.
- Usa contenedores o `systemd-run` para aislamiento, límites y usuarios alternativos.
- Usa systemd para arranque, supervisión de larga duración, política de reinicio y disponibilidad.
- Usa Prometheus para historial y paneles.

Consulta [Alcance](operations/scope.md) para ver el límite completo.

## Siguientes pasos

- [Procesos](guide/processes.md)
- [Clústeres](guide/clusters.md)
- [Panel](guide/dashboard.md)
- [Delegación a systemd](guide/systemd.md)
- [Límites de aislamiento](guide/isolation.md)
