"""CLI implementation for caelestia-catcolors."""

#                  __               .__                       
#     ____ _____ _/  |_  ____  ____ |  |   ___________  ______
#   _/ ___\\__  \\   __\/ ___\/  _ \|  |  /  _ \_  __ \/  ___/
#   \  \___ / __ \|  | \  \__(  <_> )  |_(  <_> )  | \/\___ \ 
#    \___  >____  /__|  \___  >____/|____/\____/|__|  /____  >
#        \/     \/          \/                             \/ 



from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


APP_NAME = "caelestia-catcolors"
SCHEME_FIELDS = ("name", "flavour", "mode", "variant")
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


class CatcolorsError(Exception):
    """Raised when the application cannot continue safely."""


@dataclass(frozen=True, slots=True)
class Scheme:
    """A minimal Caelestia scheme descriptor."""

    name: str
    flavour: str
    mode: str
    variant: str

    def to_cli_args(self) -> list[str]:
        """Return the scheme as arguments for `caelestia scheme set`."""
        return [
            "--name",
            self.name,
            "--flavour",
            self.flavour,
            "--mode",
            self.mode,
            "--variant",
            self.variant,
        ]

    def short_label(self) -> str:
        """Return a compact human-readable representation."""
        return f"{self.name}/{self.flavour}/{self.mode}/{self.variant}"

    @classmethod
    def from_mapping(cls, mapping: dict[str, Any], *, source: str) -> "Scheme":
        """Build a scheme from JSON-like data and validate required keys."""
        missing = [field for field in SCHEME_FIELDS if not mapping.get(field)]
        if missing:
            formatted = ", ".join(missing)
            raise CatcolorsError(f"Missing {formatted} in {source}")

        return cls(
            name=str(mapping["name"]),
            flavour=str(mapping["flavour"]),
            mode=str(mapping["mode"]),
            variant=str(mapping["variant"]),
        )


@dataclass(frozen=True, slots=True)
class AppPaths:
    """Filesystem locations used by the application."""

    config: Path
    state: Path


@dataclass(frozen=True, slots=True)
class Config:
    """Validated runtime configuration."""

    active_profile: str
    dynamic_profiles: dict[str, Scheme]

    @classmethod
    def from_mapping(cls, mapping: dict[str, Any], *, source: Path) -> "Config":
        active_profile = mapping.get("active_profile")
        if not active_profile:
            raise CatcolorsError(f"Missing 'active_profile' in {source}")

        raw_profiles = mapping.get("dynamic_profiles")
        if not isinstance(raw_profiles, dict) or not raw_profiles:
            raise CatcolorsError(f"'dynamic_profiles' must be a non-empty object in {source}")

        dynamic_profiles = {
            profile_name: Scheme.from_mapping(profile_data, source=f"profile '{profile_name}'")
            for profile_name, profile_data in raw_profiles.items()
        }

        if active_profile not in dynamic_profiles:
            available = ", ".join(sorted(dynamic_profiles))
            raise CatcolorsError(
                f"active_profile '{active_profile}' was not found in dynamic_profiles. "
                f"Available profiles: {available}"
            )

        return cls(active_profile=str(active_profile), dynamic_profiles=dynamic_profiles)

    def resolve_profile(self, requested_profile: str | None) -> tuple[str, Scheme]:
        """Return the selected profile name and its scheme definition."""
        profile_name = requested_profile or self.active_profile
        try:
            return profile_name, self.dynamic_profiles[profile_name]
        except KeyError as exc:
            available = ", ".join(sorted(self.dynamic_profiles))
            raise CatcolorsError(
                f"Unknown profile '{profile_name}'. Available profiles: {available}"
            ) from exc


DEFAULT_CONFIG = {
    "active_profile": "dynamic_default_dark",
    "dynamic_profiles": {
        "dynamic_default_dark": {
            "name": "dynamic",
            "flavour": "default",
            "mode": "dark",
            "variant": "tonalspot",
        },
        "dynamic_default_light": {
            "name": "dynamic",
            "flavour": "default",
            "mode": "light",
            "variant": "tonalspot",
        },
        "dynamic_hard_dark": {
            "name": "dynamic",
            "flavour": "hard",
            "mode": "dark",
            "variant": "tonalspot",
        },
        "dynamic_hard_light": {
            "name": "dynamic",
            "flavour": "hard",
            "mode": "light",
            "variant": "tonalspot",
        },
    },
}


def xdg_path(env_var: str, fallback: Path) -> Path:
    """Resolve an XDG path with a sensible fallback."""
    return Path(os.environ.get(env_var, str(fallback))).expanduser()


def default_paths() -> AppPaths:
    """Return default config and state paths."""
    config_dir = xdg_path("XDG_CONFIG_HOME", Path.home() / ".config") / APP_NAME
    state_dir = xdg_path("XDG_STATE_HOME", Path.home() / ".local" / "state") / APP_NAME
    return AppPaths(
        config=config_dir / "config.json",
        state=state_dir / "last_scheme.json",
    )


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    paths = default_paths()
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=(
            "Toggle between a configured dynamic Caelestia scheme and your last "
            "saved non-dynamic scheme."
        ),
    )
    parser.add_argument("--config", type=Path, default=paths.config, help="Path to the config file.")
    parser.add_argument("--state", type=Path, default=paths.state, help="Path to the saved scheme state file.")
    parser.add_argument(
        "--profile",
        help="Dynamic profile name from the config. Defaults to active_profile.",
    )
    parser.add_argument(
        "--init-config",
        action="store_true",
        help="Create the default config if it does not exist, then exit.",
    )
    parser.add_argument(
        "--print-paths",
        action="store_true",
        help="Print the resolved config and state paths, then exit.",
    )
    return parser.parse_args()


def ensure_parent_dir(path: Path) -> None:
    """Create the parent directory for a file if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write formatted JSON to disk."""
    ensure_parent_dir(path)
    path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict[str, Any]:
    """Load JSON from disk with friendly error messages."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CatcolorsError(f"Missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CatcolorsError(f"Invalid JSON in {path}: {exc}") from exc


def ensure_config(path: Path) -> bool:
    """Create the default config file if it does not exist."""
    if path.exists():
        return False
    write_json(path, DEFAULT_CONFIG)
    return True


def load_config(path: Path) -> Config:
    """Load and validate application config."""
    return Config.from_mapping(load_json(path), source=path)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape codes from command output."""
    return ANSI_ESCAPE_RE.sub("", text)


def run_command(command: list[str]) -> str:
    """Run a subprocess and return stdout or raise a friendly error."""
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode == 0:
        return result.stdout

    stderr = result.stderr.strip()
    stdout = result.stdout.strip()
    details = stderr or stdout or "Unknown error"
    rendered_command = " ".join(command)
    raise CatcolorsError(f"Command failed: {rendered_command}\n{details}")


def parse_scheme_get_output(raw_output: str) -> Scheme:
    """Extract `name`, `flavour`, `mode`, and `variant` from `caelestia scheme get` output."""
    values: dict[str, str] = {}
    labels = {
        "Name:": "name",
        "Flavour:": "flavour",
        "Mode:": "mode",
        "Variant:": "variant",
    }

    for raw_line in strip_ansi(raw_output).splitlines():
        line = raw_line.strip()
        for prefix, field_name in labels.items():
            if line.startswith(prefix):
                values[field_name] = line.split(":", 1)[1].strip()
                break

    if set(values) != set(SCHEME_FIELDS):
        raise CatcolorsError("Could not parse the current scheme from 'caelestia scheme get'")

    return Scheme(**values)


def get_current_scheme() -> Scheme:
    """Read the currently active scheme from Caelestia."""
    return parse_scheme_get_output(run_command(["caelestia", "scheme", "get"]))


def save_scheme(path: Path, scheme: Scheme) -> None:
    """Persist a scheme to the state file."""
    write_json(path, asdict(scheme))


def load_saved_scheme(path: Path) -> Scheme:
    """Load the previously saved non-dynamic scheme."""
    return Scheme.from_mapping(load_json(path), source=str(path))


def apply_scheme(scheme: Scheme) -> None:
    """Apply a scheme using the explicit long CLI flags."""
    run_command(["caelestia", "scheme", "set", *scheme.to_cli_args()])


def print_paths(paths: AppPaths) -> None:
    """Print resolved runtime paths."""
    print(f"Config: {paths.config}")
    print(f"State: {paths.state}")


def is_dynamic_scheme(scheme: Scheme) -> bool:
    """Return True when the current scheme is dynamic."""
    return scheme.name == "dynamic"


def toggle_scheme(config: Config, state_path: Path, requested_profile: str | None) -> str:
    """Run the toggle operation and return a user-facing status message."""
    profile_name, dynamic_target = config.resolve_profile(requested_profile)
    current = get_current_scheme()

    if current == dynamic_target:
        if not state_path.exists():
            raise CatcolorsError(
                f"Current scheme already matches '{profile_name}', but no saved scheme "
                f"was found at {state_path}"
            )

        saved_scheme = load_saved_scheme(state_path)
        apply_scheme(saved_scheme)
        return f"Restored saved scheme: {saved_scheme.short_label()}"

    if not is_dynamic_scheme(current):
        save_scheme(state_path, current)
        saved_message = f"Saved current scheme: {current.short_label()}"
    else:
        saved_message = (
            "Current scheme is another dynamic profile, so the saved non-dynamic scheme "
            "was left unchanged."
        )

    apply_scheme(dynamic_target)
    applied_message = (
        f"Applied dynamic profile '{profile_name}': {dynamic_target.short_label()}"
    )
    return f"{saved_message}\n{applied_message}"


def main() -> int:
    """CLI entry point."""
    args = parse_args()
    paths = AppPaths(config=args.config.expanduser(), state=args.state.expanduser())
    created_config = ensure_config(paths.config)

    if args.print_paths:
        print_paths(paths)
        return 0

    if args.init_config:
        if created_config:
            print(f"Created default config at {paths.config}")
        else:
            print(f"Config already exists at {paths.config}")
        return 0

    config = load_config(paths.config)
    print(toggle_scheme(config, paths.state, args.profile))
    return 0


def run() -> None:
    """Console script entry point."""
    try:
        raise SystemExit(main())
    except CatcolorsError as error:
        print(f"{APP_NAME}: error: {error}", file=sys.stderr)
        raise SystemExit(1)
