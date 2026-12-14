#!/usr/bin/env python3
"""Install the local Paseo usage source and an isolated ACP profile."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

PROVIDER = "agy2-isolated"
PLUGIN = "agy2-usage"
ASSETS = Path(__file__).resolve().parents[1] / "assets"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path, required=True)
    kernel = parser.parse_args().kernel.expanduser().resolve(strict=True)
    paseo = shutil.which("paseo")
    adapter = shutil.which("paseo-agy-acp")
    if not (paseo and adapter and kernel.is_file() and os.access(kernel, os.X_OK)):
        raise SystemExit("An executable kernel, paseo and paseo-agy-acp are required.")

    root = Path.home() / ".paseo"
    config_path = root / "config.json"
    profile = root / "agy2-skill"
    gemini = profile / "home" / ".gemini"
    plugin_path = profile / "plugin"
    for path in (profile, profile / "home", gemini, plugin_path):
        if path.is_symlink():
            raise SystemExit(f"Unexpected symlink at {path}")

    original = config_path.read_bytes()
    config = json.loads(original)
    providers = config.setdefault("agents", {}).setdefault("providers", {})
    plugins = config.setdefault("plugins", {})
    provider_config = {
        "extends": "acp",
        "label": "agy 2",
        "command": [adapter],
        "env": {
            "GEMINI_HOME": str(gemini),
            "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "true",
            "PASEO_AGY_ACP_OFFICIAL_BIN": str(kernel),
        },
        "enabled": True,
    }
    plugin_config = {"source": "directory", "path": str(plugin_path), "enabled": True}
    if any(key != PROVIDER and isinstance(value, dict) and value.get("label") == "agy 2"
           for key, value in providers.items()):
        raise SystemExit("An existing agy 2 provider was found. Inspect it before installing.")
    for entries, key, expected in ((providers, PROVIDER, provider_config),
                                   (plugins, PLUGIN, plugin_config)):
        if key in entries and entries[key] != expected:
            raise SystemExit(f"Existing settings conflict with {key}. Inspect config.json.")
    if config.get("pluginsEnabled") is not True and any(key != PLUGIN for key in plugins):
        raise SystemExit("Enabling plugins would also affect previously registered plugins.")
    if profile.exists() and PLUGIN not in plugins:
        raise SystemExit(f"Inspect existing installation directory {profile} before continuing.")

    os.umask(0o077)
    gemini.mkdir(parents=True, exist_ok=True)
    plugin_path.mkdir(exist_ok=True)
    assets = {
        profile / "agy2": (ASSETS / "agy2").read_bytes(),
        profile / "kernel-path": (str(kernel) + "\n").encode(),
        **{plugin_path / p.name: p.read_bytes() for p in (ASSETS / "plugin").iterdir()
           if p.is_file()},
    }
    for path, content in assets.items():
        if path.is_symlink() or (path.exists() and path.read_bytes() != content):
            raise SystemExit(f"Existing file conflicts with installation: {path}")
    for path, content in assets.items():
        if not path.exists():
            with path.open("xb") as handle:
                handle.write(content)
    (profile / "agy2").chmod(0o700)

    providers[PROVIDER] = provider_config
    plugins[PLUGIN] = plugin_config
    config["pluginsEnabled"] = True
    if config != json.loads(original):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = root / f"config.json.bak-agy2-{stamp}"
        with backup.open("xb") as handle:
            handle.write(original)
        with tempfile.NamedTemporaryFile(dir=root, prefix=".agy2-config-", delete=False) as handle:
            handle.write((json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode())
        os.replace(handle.name, config_path)
        print(f"Configuration backup: {backup}")
    subprocess.run([paseo, "reload"], check=True)
    subprocess.run([paseo, "plugin", "ls", PLUGIN], check=True)
    print(f"Sign in with the second Google account: {profile / 'agy2'} login")


if __name__ == "__main__":
    main()
