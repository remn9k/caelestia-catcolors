# caelestia-catcolors

`caelestia-catcolors` is a small CLI utility for Caelestia users who want a clean one-command toggle between a dynamic Material You style scheme and their last manually selected non-dynamic theme.

It is designed for setups where dynamic colors are useful sometimes, but not always. Instead of remembering your previous scheme and rebuilding the `caelestia scheme set` command every time, the script stores the last static scheme for you and restores it on demand.

## Why this exists

Caelestia already ships great scheme management commands, but the toggle workflow is still a little repetitive:

1. You switch from a regular theme to a dynamic one
2. Later you want your old theme back
3. You need to remember its `name`, `flavour`, `mode`, and `variant`
4. You rebuild the full command manually

`caelestia-catcolors` removes that friction.

It remembers the last non-dynamic scheme you used and restores it whenever the current scheme is any dynamic scheme.

## How it works

On every run the script does the following:

1. Calls `caelestia scheme get`
2. Parses the active `name`, `flavour`, `mode`, and `variant`
3. If the current scheme name is not `dynamic`, it saves that exact scheme to the state file and switches to the configured dynamic profile
4. If the current scheme name is `dynamic`, it restores the saved scheme from the state file directly

The restore step always uses explicit long flags:

```bash
caelestia scheme set --name ... --flavour ... --mode ... --variant ...
```

## Features

- Minimal single-file Python script
- Installable as a regular Python CLI package
- No third-party Python dependencies
- Automatic config creation on first run
- XDG-friendly config and state paths
- Multiple dynamic profiles in one config
- Explicit, readable CLI commands and error messages
- Restore always comes from the saved state file, not from comparing dynamic profiles

## Requirements

- Python 3.10 or newer recommended
- `caelestia` available in your `PATH`
- A working Caelestia setup where `caelestia scheme get` and `caelestia scheme set` already work

## File locations

By default the script uses these paths:

- Config: `~/.config/caelestia-catcolors/config.json`
- State: `~/.local/state/caelestia-catcolors/last_scheme.json`

If `XDG_CONFIG_HOME` or `XDG_STATE_HOME` are set, those are respected automatically.

## Installation

### Option 0: Install with `pipx`

On Arch and other modern Linux distributions, `pip install --user .` may be blocked by PEP 668 when Python is managed by the system package manager. `pipx` is usually the nicest install method for a small CLI tool like this.

```bash
pipx install .
```

To upgrade later from the repository directory:

```bash
pipx reinstall .
```

That gives you the `caelestia-catcolors` command through an isolated environment without touching system Python.

### Option 0.1: Install in a virtual environment

If you prefer plain `pip`, use a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install .
```

After that, the command will be available while the virtual environment is active.

### Option 1: Run from the project directory

```bash
chmod +x ./caelestia-catcolors
./caelestia-catcolors --init-config
```

Then run it with:

```bash
./caelestia-catcolors
```

### Option 2: Install to `~/.local/bin`

This is the most convenient option for daily use.

```bash
install -Dm755 ./caelestia-catcolors ~/.local/bin/caelestia-catcolors
```

Make sure `~/.local/bin` is in your `PATH`. You can verify that with:

```bash
echo "$PATH"
```

If it is missing, add this to your shell config, for example `~/.bashrc`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Then reload your shell:

```bash
source ~/.bashrc
```

Now you can use:

```bash
caelestia-catcolors --init-config
caelestia-catcolors
```

### Option 3: Keep config and state somewhere custom

You can override both paths explicitly:

```bash
caelestia-catcolors \
  --config /path/to/config.json \
  --state /path/to/last_scheme.json
```

## First run

On the first run, the script creates a default config automatically if it does not exist yet.

You can also create it without toggling anything:

```bash
caelestia-catcolors --init-config
```

To check where the script will store its files:

```bash
caelestia-catcolors --print-paths
```

## Configuration

The config is intentionally simple:

```json
{
  "active_profile": "dynamic_default_dark",
  "dynamic_profiles": {
    "dynamic_default_dark": {
      "name": "dynamic",
      "flavour": "default",
      "mode": "dark",
      "variant": "tonalspot"
    },
    "dynamic_default_light": {
      "name": "dynamic",
      "flavour": "default",
      "mode": "light",
      "variant": "tonalspot"
    },
    "dynamic_hard_dark": {
      "name": "dynamic",
      "flavour": "hard",
      "mode": "dark",
      "variant": "tonalspot"
    },
    "dynamic_hard_light": {
      "name": "dynamic",
      "flavour": "hard",
      "mode": "light",
      "variant": "tonalspot"
    }
  }
}
```

### Config fields

- `active_profile`: the profile used when you run the script without `--profile`
- `dynamic_profiles`: named toggle targets you can switch to
- `name`: usually `dynamic`
- `flavour`: the Caelestia flavour to use
- `mode`: `dark` or `light`
- `variant`: the Caelestia variant to use

### Example custom profile

```json
{
  "active_profile": "dynamic_custom_light",
  "dynamic_profiles": {
    "dynamic_custom_light": {
      "name": "dynamic",
      "flavour": "default",
      "mode": "light",
      "variant": "expressive"
    }
  }
}
```

## Usage

Toggle using the configured `active_profile`:

```bash
caelestia-catcolors
```

Use a specific dynamic profile from the config:

```bash
caelestia-catcolors --profile dynamic_hard_light
```

Print the resolved file paths:

```bash
caelestia-catcolors --print-paths
```

Create the config and exit:

```bash
caelestia-catcolors --init-config
```

Show CLI help:

```bash
caelestia-catcolors --help
```
## Integration with Caelestia shell

To make `caelestia-catcolors` easily accessible from the Caelestia launcher, you can add it as a custom action in your shell configuration.

Edit your shell config:

```bash
~/.config/caelestia/shell.json
```

Locate the `launcher.actions` section and add the following entry:

```json
{
  "command": [
    "caelestia-catcolors"
  ],
  "dangerous": false,
  "description": "Toggle the dynamic color scheme",
  "enabled": true,
  "icon": "invert_colors",
  "name": "Catcolors"
}
```

### Example

```json
"actions": [
  {
    "command": [
      "autocomplete",
      "calc"
    ],
    "name": "Calculator"
  },
  {
    "command": [
      "caelestia-catcolors"
    ],
    "dangerous": false,
    "description": "Toggle the dynamic color scheme",
    "enabled": true,
    "icon": "invert_colors",
    "name": "Catcolors"
  }
]
```

After saving the file, reload Caelestia or restart the shell if necessary.

## Example workflow

1. Your current scheme is `rosepine/main/dark/tonalspot`
2. You run `caelestia-catcolors`
3. The script saves `rosepine/main/dark/tonalspot`
4. It applies your configured dynamic profile
5. Later, your current scheme is still any `dynamic/...` scheme
6. You run `caelestia-catcolors` again
7. The script restores `rosepine/main/dark/tonalspot` from the saved state file

## State file

The state file stores the last non-dynamic scheme in JSON format:

```json
{
  "name": "rosepine",
  "flavour": "main",
  "mode": "dark",
  "variant": "tonalspot"
}
```

You usually do not need to edit this manually.

## Error handling

The script exits with a clear error message when:

- `caelestia` is not installed or not in `PATH`
- the config file contains invalid JSON
- required config fields are missing
- the requested profile does not exist
- the current scheme is dynamic but no saved non-dynamic scheme exists yet
