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

## Autoscale

```bash
sentinel cluster autoscale web --cpu 80:40 --mem 800:300
sentinel cluster autoscale web --metric /run/app/depth:80:40 --cooldown 15 --step 2
sentinel cluster autoscale web --clear
```

- CPU thresholds are percentages.
- Memory thresholds are megabytes.
- A metric names a file that a process writes its current value to.
- `--cooldown` sets the seconds between changes.
- `--step` sets the instance change per scan.
- `--clear` removes the policy.

The daemon applies the policy after each restart scan. Run `sentinel daemon start` for continuous adjustment.
