# Remote hosts

Sentinel manages processes on another host over SSH. The remote host needs Sentinel installed and accessible over SSH.

## Add a host

```bash
sentinel remote add server1.example.com
sentinel remote add server1.example.com --user deploy
sentinel remote add server1.example.com --user deploy --port 2222
```

## List hosts

```bash
sentinel remote list
```

## Run commands

```bash
sentinel remote list server1.example.com
sentinel remote run server1.example.com "python server.py"
sentinel remote stop server1.example.com 1
```

Use the ID from `remote list` for `stop`.

## Remove a host

```bash
sentinel remote remove server1.example.com
```

The remote exit code passes through to the local command.
