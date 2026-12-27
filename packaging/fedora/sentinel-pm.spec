# SPDX-License-Identifier: GPL-3.0-or-later
#
# COPR spec for the Sentinel process orchestrator CLI.
#
# Builds the wheel from the GitHub release tarball. Runtime and test
# dependencies come from the distribution, so no bundling and no network
# access is needed during the build itself.
#
# The SRPM is created with `make srpm` in this directory (see Makefile).

%global forgeurl https://github.com/4ster-light/sentinel
%global archive_name sentinel-%{version}

Name:           sentinel-pm
Version:        1.0.0
Release:        1%{?dist}
Summary:        A lightweight, language-agnostic, local process runner for developers and DevOps

License:        GPL-3.0-or-later
URL:            %{forgeurl}
Source0:        %{forgeurl}/archive/v%{version}/%{archive_name}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel

%description
Sentinel runs and inspects project-local commands on the current host with
no service files and no privileged setup. It keeps logs, groups, clusters,
ports and a small local state in ~/.sentinel.

%prep
%autosetup -n %{archive_name}

%generate_buildrequires
%pyproject_buildrequires -r
echo 'python3dist(pytest)'

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files sentinel_core sentinel_cli

%check
%pyproject_check_import
# The project's pytest addopts enable coverage reporting and an 85% floor;
# its warning filters name classes that older distribution packages lack.
# The distribution build only needs the tests themselves.
PYTHONPATH=%{buildroot}%{python3_sitelib} %pytest -o addopts= -o filterwarnings=ignore

%files -f %{pyproject_files}
%license LICENSE
%doc README.md
%{_bindir}/sentinel

%changelog
* Sun Dec 27 2026 4ster-light <me@4ster.dev> - 1.0.0-1
- Release 1.0.0: stable v1 CLI and API, trimmed scope, read-only Rich dashboard, systemd user unit handoff, version command and bilingual documentation site.
* Sun Dec 27 2026 4ster-light <me@4ster.dev> - 1.0.0rc2-1
- Update to 1.0.0rc2: mutation-testing hardening pass (92.18% kill rate), restored README hero/badges/TOC with live GitHub Pages docs links, and versioned mike documentation deployment.
* Sat Dec 26 2026 4ster-light <me@4ster.dev> - 1.0.0rc1-1
- Update to 1.0.0rc1: trim v1 surface, replace web dashboard with read-only Rich table, add systemd unit handoff and documentation site.
* Tue Dec 01 2026 4ster-light <me@4ster.dev> - 0.3.4-1
- Update to 0.3.4: cgroups resource limits for native processes, plus secrets management for configuration commands.
* Wed Nov 25 2026 4ster-light <me@4ster.dev> - 0.3.3-1
- Update to 0.3.3: dashboard live updates and control actions, plus custom scaling policies with per-policy cooldown and step.
* Mon Nov 23 2026 4ster-light <me@4ster.dev> - 0.3.2-1
- Update to 0.3.2: Docker process isolation and the configuration file with sentinel up; PyYAML joins the runtime dependencies.
* Sat Nov 21 2026 4ster-light <me@4ster.dev> - 0.3.1-1
- Update to 0.3.1: web dashboard (sentinel dashboard command, FastAPI) and cluster autoscaling on CPU and memory load.
* Wed Nov 18 2026 4ster-light <me@4ster.dev> - 0.2.6-1
- Update to 0.2.6; the distribution is sentinel-pm and the command stays sentinel.
* Tue Nov 17 2026 4ster-light <me@4ster.dev> - 0.2.5-1
- Initial COPR package.
