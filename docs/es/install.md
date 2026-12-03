# Instalación

| Tu situación | Recomendado | Qué obtienes |
| --- | --- | --- |
| Fedora 44, 45 o rawhide | Fedora (COPR) | Paquete nativo, actualizado con `dnf`, dependencias de la distribución |
| NixOS o Nix | Nix | Paquete flake y entorno de desarrollo, sin Python del sistema |
| Linux o macOS con Python 3.14+ | PyPI | Instalación aislada de la herramienta |
| Seguir `main` | Desde el código | Últimos cambios sin publicar |

## Fedora (COPR)

```bash
sudo dnf copr enable 4ster-light/sentinel-pm
sudo dnf install sentinel-pm
```

## Nix

```bash
nix profile add github:4ster-light/sentinel
```

En NixOS añade el flake a la configuración del sistema.

## PyPI

```bash
uv tool install sentinel-pm
```

Con pip:

```bash
pip install sentinel-pm
```

Actualiza con `uv tool upgrade sentinel-pm`.

## Desde el código

```bash
uv tool install git+https://github.com/4ster-light/sentinel
```

Con pip:

```bash
pip install git+https://github.com/4ster-light/sentinel
```

## Después de instalar

```bash
sentinel --help
sentinel run --help
```

Continúa con el [Inicio rápido](quickstart.md).
