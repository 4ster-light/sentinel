# Inicio rápido

Esta página inicia un proceso y muestra los comandos de cada día.

## 1. Instalar

```bash
uv tool install sentinel-pm
```

Otros canales: [Instalación](install.md).

## 2. Iniciar un proceso

```bash
sentinel run "python worker.py" --name worker --restart
```

- `--name` da un nombre estable al proceso. Los comandos siguientes aceptan el nombre o el ID numérico.
- `--restart` activa la política de reinicio. Sentinel reinicia el proceso cuando termina.
- Sin `--name`, Sentinel deriva el nombre del comando.

El comando se inicia en segundo plano. Sentinel guarda el PID, el comando, el directorio de trabajo y las rutas de registro.

## 3. Inspeccionar

```bash
sentinel list
sentinel status worker
```

`sentinel list` muestra todos los procesos gestionados y su estado. `sentinel status worker` muestra el PID, el tiempo activo, la CPU, la memoria, el grupo, el clúster y el resultado de la comprobación de salud.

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
health_http = "http://localhost:8000/health"
depends_on = ["db"]
group = "api"
```

```bash
sentinel up
```

Consulta [Configuración](reference/config.md) para ver todas las claves.

## Siguientes pasos

- [Procesos](guide/processes.md)
- [Clústeres](guide/clusters.md)
- [Aislamiento](guide/isolation.md)
- [Métricas](guide/metrics.md)
