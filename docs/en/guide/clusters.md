# Clusters

A cluster is a set of process instances with one name prefix. Each instance has an index, for example `web-1`, `web-2` and `web-3`.

## Start a cluster

```bash
sentinel run "python worker.py" --name web --scale 2-5
```

`--scale` takes `N` or `MIN-MAX`. The maximum is 64. `--instances N` starts a fixed number of instances.

## List and scale

```bash
sentinel cluster list
sentinel cluster scale web 4
sentinel cluster scale web 2
```

`scale` grows or shrinks the cluster within the recorded range. It starts new instances from the first member and stops the highest indexes first.

Sentinel does not scale clusters automatically. Use `cluster scale` or an external orchestrator.
