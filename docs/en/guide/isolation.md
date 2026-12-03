# Isolation

Sentinel runs a process as a native process or inside a container. cgroups v2 limits apply to native processes.

## Containers

```bash
sentinel run "nginx -g 'daemon off;'" --name web --restart \
  --docker-image nginx:alpine --docker-ports 8080:80
```

```bash
sentinel run "postgres" --name db \
  --docker-image postgres:17 \
  --docker-volumes pgdata:/var/lib/postgresql/data \
  --docker-engine podman
```

Sentinel wraps the command in `<engine> run --rm`. The engine is `docker` first, then `podman`. `--docker-engine` overrides the choice and the resolved engine is recorded with the process.

`stop` runs `<engine> stop -t 10 <container>` and waits for the container to exit. The signal path stays the fallback.

`--docker-image` cannot be combined with `--user`, `--nice`, `--ionice` or `--cwd`.

## cgroups v2 limits

```bash
sentinel run "python worker.py" --name worker \
  --cpus 1.5 --memory 512M --pids-limit 20
```

The limits land in `cpu.max`, `memory.max` and `pids.max` of a cgroups v2 leaf group. Sentinel creates a `sentinel` group under its own cgroup and one leaf group per process.

A limit needs a cgroups v2 unified hierarchy that your user can write to. Run Sentinel from a systemd unit with `Delegate=yes`, or ask an admin to delegate the group.

Limits apply to native processes only. A container and a cgroup limit cannot be combined.
