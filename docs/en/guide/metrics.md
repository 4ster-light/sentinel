# Metrics

```bash
sentinel metrics export
sentinel metrics snapshot
```

`export` prints a table. `snapshot` is the same command without options.

## Formats

```bash
sentinel metrics export --format json --output metrics.json
sentinel metrics export --format prometheus --output /var/lib/node_exporter/sentinel.prom
```

The Prometheus text format uses the `sentinel_` prefix. Labels carry the process name, group and cluster.

## Server

```bash
sentinel metrics serve
```

The server exposes the Prometheus text format on an HTTP endpoint. `Ctrl+C` stops it. With the daemon running, crashed processes are restarted before the metrics pass.

## Fields

Each row reports the process name, PID, state, CPU percent, memory in MB and uptime. Metrics report the wrapper process for a container, not the container's own usage.
