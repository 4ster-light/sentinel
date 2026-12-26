---
hide:
  - navigation
---

<div class="hero" markdown>
<div class="hero-copy" markdown>

<p class="kicker">Sentinel</p>

# Un ejecutor de procesos local e independiente del lenguaje.

<p class="lede">Inicia comandos en segundo plano en tu equipo, consulta sus registros rotados de stdout y stderr, agrupa procesos en grupos y clústeres, e imprime una unidad de usuario de systemd cuando un proceso deba persistir.</p>

<div class="actions">
<a href="quickstart.md" class="md-button md-button--primary">Empezar</a>
<a href="tutorials/local-stack.md" class="text-link">Tutoriales</a>
<a href="install.md" class="text-link">Instalar</a>
</div>

<p class="meta">Linux · macOS · Python 3.14+ · GPL-3.0-or-later</p>

</div>

<div class="terminal">
<div class="terminal-head">sentinel</div>
<div class="terminal-body"><span class="p">$</span> sentinel run "python worker.py" -n worker
<span class="ok">✓ Started</span> worker (id: 1, pid: 4821)

<span class="p">$</span> sentinel list
<span class="dim">ID  NAME    PID   STATUS</span>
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

=== "Desde el código"

    ```bash
    uv tool install git+https://github.com/4ster-light/sentinel
    ```

    O con `pip`:

    ```bash
    pip install git+https://github.com/4ster-light/sentinel
    ```

Consulta [Instalación](install.md) para ver todos los canales y los paquetes de distribución previstos.

## Tu primer proceso

```bash
sentinel run "python worker.py" --name worker
sentinel list
sentinel logs worker --follow
```

Sentinel guarda el estado en `~/.sentinel/`. `list` y `status` son de solo lectura. Para reiniciar un proceso al terminar, ejecuta `sentinel daemon start`. Para servicios de arranque y larga duración, usa `sentinel unit systemd`.
