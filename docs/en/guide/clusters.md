# Clusters

A cluster is a set of process instances that share one name prefix and one launch configuration. Sentinel names each instance with a 1-based suffix, for example `web-1`, `web-2` and `web-3`.

## Start a cluster

```bash
sentinel run "python worker.py" --name web --scale 2-5
```

- `--scale` accepts a fixed number `N` or a range `MIN-MAX`. Sentinel starts `MIN` instances immediately and records `MIN` and `MAX` as the allowed bounds. The maximum count is 64.
- `--instances N` starts a fixed cluster where `MIN` and `MAX` are both `N`.

In a configuration file, set `instances` or `scale` on a process table:

```toml
[processes.worker]
cmd = "python worker.py"
scale = "2-5"
group = "workers"
```

## List and scale

```bash
sentinel cluster list
sentinel cluster scale web 4
sentinel cluster scale web 2
sentinel cluster scale web 1 --force
```

`sentinel cluster list` shows each cluster name, the number of running instances, the total recorded instances and the recorded `MIN-MAX` range.

`sentinel cluster scale` grows or shrinks the cluster inside its recorded range:

- When scaling up, Sentinel copies the command, working directory, environment file, restart flag and group from the first cluster member and starts new instances with the next available indexes.
- When scaling down, Sentinel stops the highest-indexed instances first. Pass `--force` to send `SIGKILL` to stopped instances.
- Requesting a count outside the recorded `MIN-MAX` range fails with an error.

## Dependencies and clusters

A process can depend on a non-clustered process, and every instance in a cluster can depend on a shared prerequisite such as `db`. A process cannot depend on a clustered process by prefix.

Sentinel does not scale clusters automatically. Use `sentinel cluster scale` for manual changes, or use an external orchestrator for automated scaling.
