---
hide:
  - navigation
---

<div class="hero" markdown>
<div class="hero-copy" markdown>

<p class="kicker">Ejecutor de procesos local</p>

# Ejecuta los comandos de este proyecto.

<p class="lede">Inicia un comando. Sentinel guarda su estado, rota sus registros y muestra lo que se ejecuta. Sin archivos de servicio y sin permisos especiales.</p>

<div class="actions">
<a href="quickstart.md" class="md-button md-button--primary">Empezar</a>
<a href="install.md" class="text-link">Instalar</a>
</div>

<p class="meta">Linux · macOS · Python 3.14+ · GPL-3.0-or-later</p>

</div>

<div class="terminal">
<div class="terminal-head">sentinel</div>
<div class="terminal-body"><span class="p">$</span> sentinel run worker.py --name worker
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

    Inicia, detén, reinicia e inspecciona un comando por nombre o ID. Guarda registros, grupos y clústeres en un solo estado local.

    [:octicons-arrow-right-24: Guía de procesos](guide/processes.md)

-   :material-monitor-dashboard:{ .lg .middle } **Vista en vivo**

    ---

    Observa procesos y grupos en una tabla Rich de solo lectura con `sentinel dashboard` o `sentinel dash`.

    [:octicons-arrow-right-24: Panel](guide/dashboard.md)

-   :material-lan-connect:{ .lg .middle } **Delegación a systemd**

    ---

    Genera una unidad de usuario de systemd desde un proceso registrado e imprime los pasos de `systemctl`.

    [:octicons-arrow-right-24: Delegación a systemd](guide/systemd.md)

-   :material-border-outside:{ .lg .middle } **Límites claros**

    ---

    Usa Nix o devenv para entornos, contenedores o `systemd-run` para aislamiento y Prometheus para historial.

    [:octicons-arrow-right-24: Alcance](operations/scope.md)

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
sentinel run "python worker.py" --name worker
sentinel list
sentinel logs worker --follow
```

Sentinel guarda el estado en `~/.sentinel/`. `list` y `status` son de solo lectura. Para reiniciar un proceso al terminar, ejecuta `sentinel daemon start`. Para servicios de arranque y larga duración, usa `sentinel unit systemd`.
