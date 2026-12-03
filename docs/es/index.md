---
hide:
  - navigation
---

<div class="hero" markdown>
<div class="hero-copy" markdown>

<p class="kicker">Orquestador de procesos</p>

# Supervisa cualquier proceso.

<p class="lede">Inicia un comando. Sentinel lo mantiene activo, rota sus registros y muestra su estado. Sin gestor de servicios y sin demonio.</p>

<div class="actions">
<a href="quickstart.md" class="md-button md-button--primary">Empezar</a>
<a href="install.md" class="text-link">Instalar</a>
</div>

<p class="meta">Linux · macOS · Python 3.14+ · GPL-3.0-or-later</p>

</div>

<div class="terminal">
<div class="terminal-head">sentinel</div>
<div class="terminal-body"><span class="p">$</span> sentinel run worker.py
<span class="ok">started</span> worker (pid 4821)

<span class="p">$</span> sentinel list
<span class="dim">ID  NAME    PID   STATE</span>
1   worker  4821  running

<span class="p">$</span> sentinel logs worker
<span class="dim">[12:04:11]</span> worker ready</div>
</div>

</div>

## Qué hace Sentinel

<div class="grid cards" markdown>

-   :material-console-line:{ .lg .middle } **Control de procesos**

    ---

    Inicia, detén, reinicia e inspecciona un proceso por nombre o ID. Mantén sus registros, grupo y clúster juntos.

    [:octicons-arrow-right-24: Guía de procesos](guide/processes.md)

-   :material-shield-lock-outline:{ .lg .middle } **Aislamiento**

    ---

    Ejecuta un proceso en un contenedor o limita un proceso nativo con cgroups v2 de CPU, memoria y PID.

    [:octicons-arrow-right-24: Aislamiento](guide/isolation.md)

-   :material-chart-timeline-variant:{ .lg .middle } **Observabilidad**

    ---

    Lee métricas de CPU y memoria, expón texto Prometheus, ejecuta comprobaciones de salud y reinicia si falla.

    [:octicons-arrow-right-24: Métricas](guide/metrics.md)

-   :material-server-network:{ .lg .middle } **Control remoto**

    ---

    Gestiona otro host por SSH con los mismos comandos y el mismo modelo de estado.

    [:octicons-arrow-right-24: Hosts remotos](guide/remote.md)

</div>

## Instalar

=== "Fedora"

    ```bash
    sudo dnf copr enable 4ster-light/sentinel-pm
    sudo dnf install sentinel-pm
    ```

=== "Nix"

    ```bash
    nix profile add github:4ster-light/sentinel
    ```

=== "PyPI"

    ```bash
    uv tool install sentinel-pm
    ```

Consulta [Instalación](install.md) para ver todos los canales.

## Tu primer proceso

```bash
sentinel run "python worker.py" --name worker --restart
sentinel list
sentinel logs worker --follow
```

Sentinel guarda el estado en `~/.sentinel/`. Los comandos `list` y `status` ejecutan una comprobación de reinicio cuando el demonio no está activo.
