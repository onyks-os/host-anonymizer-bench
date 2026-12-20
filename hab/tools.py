"""The tools under test: how each one is installed, configured, started and stopped.

Everything a tool page in ``docs/tools/`` pins is here, and nothing else: the
runner knows no tool by name. Each method runs commands in the guest over the
QEMU guest agent, as root.
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from nse import vm

#: A Tor-routed request that says whether it left through Tor (P1's "verified session").
TOR_CHECK = "curl -sS --max-time 30 https://check.torproject.org/api/ip"


class Guest(Protocol):
    def succeed(self, *commands: str, timeout: float | None = None) -> str: ...
    def execute(self, command: str, check_return: bool = ..., check_output: bool = ...,
                timeout: float | None = ...) -> tuple[int, str]: ...  # fmt: skip
    def copy_from_host(self, source: str, target: str) -> None: ...


@dataclass(frozen=True)
class Configuration:
    name: str
    #: Commands run before start (settings the tool documents as configuration).
    setup: tuple[str, ...] = ()
    #: Options added to the start command.
    start_options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Tool:
    name: str
    version_command: str
    expected_version: str
    start_command: str
    stop_command: str
    status_command: str
    #: Tor's data directory: its cached consensus names the relays it may use.
    tor_data_dir: str
    configurations: tuple[Configuration, ...]
    restart_command: str = ""
    #: The systemd unit of the Tor the tool runs (T4 kills its main process, M4 stops it).
    tor_unit: str = ""
    #: The tool's own long-running supervisor, if it documents one (T5).
    supervisor_unit: str | None = None
    #: The documented way to start the tool at boot, if any (T7).
    boot_enable_command: str | None = None
    #: The systemd units whose CPU and memory are the tool's cost (P3).
    cost_units: tuple[str, ...] = ()
    install_commands: tuple[str, ...] = ()
    files: tuple[tuple[Path, str], ...] = field(default=())

    def configuration(self, name: str) -> Configuration:
        for config in self.configurations:
            if config.name == name:
                return config
        raise ValueError(f"{self.name} has no configuration {name!r}")

    def install(self, guest: Guest) -> str:
        """Install the pinned version and return what the guest reports for it."""
        for host_path, guest_path in self.files:
            guest.copy_from_host(str(host_path), guest_path)
        for command in self.install_commands:
            guest.succeed(command, timeout=1200)
        version = guest.succeed(self.version_command).strip()
        if version != self.expected_version:
            raise vm.MachineError(f"{self.name}: version {version!r}, pinned {self.expected_version!r}")
        return version

    def start(self, guest: Guest, config: Configuration) -> str:
        for command in config.setup:
            guest.succeed(command)
        command = " ".join([self.start_command, *map(shlex.quote, config.start_options)])
        return guest.succeed(command, timeout=600)

    def stop(self, guest: Guest) -> tuple[int, str]:
        return guest.execute(self.stop_command, check_return=True, timeout=600)

    def consensus_files(self) -> tuple[str, ...]:
        return tuple(
            f"{self.tor_data_dir}/{name}" for name in ("cached-microdesc-consensus", "unverified-microdesc-consensus")
        )


def ttp(deb: Path, commit: str) -> Tool:
    guest_deb = "/root/" + deb.name
    return Tool(
        name="ttp",
        version_command="dpkg-query -W -f='${Version}' transparent-tor-proxy",
        expected_version="0.5.2",  # 1bc6de3 still carries 0.5.2 in pyproject.toml
        files=((deb, guest_deb),),
        install_commands=(
            "apt-get update -qq",
            f"DEBIAN_FRONTEND=noninteractive apt-get install -y -qq {guest_deb}",
        ),
        start_command="ttp start",
        stop_command="ttp stop",
        restart_command="ttp restart",
        tor_unit="ttp-tor.service",
        supervisor_unit="ttp-watchdog.service",
        # TTP documents no start at boot ("TTP has no start-at-boot mode",
        # docs/web/tutorials/automating-sessions.md at the pinned commit).
        boot_enable_command=None,
        cost_units=("ttp-tor.service", "ttp-watchdog.service"),
        status_command="ttp status --json",
        tor_data_dir="/var/lib/tor/ttp",
        # Every documented option relaxes containment or needs another topology
        # (docs/tools/ttp.md), so the strictest configuration is the default.
        configurations=(Configuration("default"),),
    )


_ANONSURF_CFG = "/etc/anonsurf/anonsurf.cfg"


def _anonsurf_set(key: str, value: str) -> str:
    return f"sed -i 's/^{key}=.*/{key}={value}/' {_ANONSURF_CFG} && grep -qx '{key}={value}' {_ANONSURF_CFG}"


ANONSURF = Tool(
    name="anonsurf",
    version_command="dpkg-query -W -f='${Version}' anonsurf-cli",
    expected_version="6.0.1+parrot2",
    start_command="anonsurf start",
    stop_command="anonsurf stop",
    restart_command="anonsurf restart",
    tor_unit="tor@default.service",
    supervisor_unit=None,  # anonsurfd.service is a oneshot: no process stays to supervise
    boot_enable_command="anonsurf boot enable",
    cost_units=("tor@default.service",),
    status_command="anonsurf status --json",
    tor_data_dir="/var/lib/tor",
    configurations=(
        Configuration("default"),
        Configuration(
            "strictest",
            setup=(
                _anonsurf_set("use_sandbox", "true"),
                _anonsurf_set("use_safe_sock", "true"),
                _anonsurf_set("reject_plain_port", "true"),
            ),
            # shortcut: no --safe-kill. It runs BleachBit, which needs a graphical session the
            # guest agent does not have, and its failure aborts the start. It touches neither
            # the firewall nor Tor (docs/tools/anonsurf.md). Fix by running it in a session.
        ),
    ),
)
