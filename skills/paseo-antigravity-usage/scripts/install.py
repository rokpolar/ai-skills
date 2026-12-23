#!/usr/bin/env python3
"""Install the local Paseo usage source and an isolated ACP profile."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

PROVIDER = "agy2-isolated"
PLUGIN = "agy2-usage"
ASSETS = Path(__file__).resolve().parents[1] / "assets"


# Only replace the unmodified helper from the original release.
LEGACY_SHA256 = "f67a4176969b6234161ecf680b5957503c459ca028d53e28ebdca9cb8e02e8d8"


def check_version(binary):
    result = subprocess.run(
        [binary, "--version"], capture_output=True, text=True, timeout=15, check=True,
        env={**os.environ, "AGY_CLI_DISABLE_AUTO_UPDATE": "true"},
    )
    if not re.search(r"(?<![\d.])1\.5\.30(?![\d.])", result.stdout + result.stderr):
        raise SystemExit("Use --primary-kernel with the Antigravity 1.5.30 executable.")


def main():
    if os.name == "nt":
        raise SystemExit("Windows uses the manual workflow in windows.md; do not run the macOS installer.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path, required=True)
    parser.add_argument("--primary-kernel", type=Path, help="Antigravity 1.5.30 executable")
    args = parser.parse_args()
    kernel = args.kernel.expanduser().resolve(strict=True)
    paseo = shutil.which("paseo")
    adapter = shutil.which("paseo-agy-acp")
    if not (paseo and adapter and kernel.is_file() and os.access(kernel, os.X_OK)):
        raise SystemExit("An executable kernel, paseo and paseo-agy-acp are required.")

    root = Path.home() / ".paseo"
    config_path = root / "config.json"
    profile = root / "agy2-skill"
    gemini = profile / "home" / ".gemini"
    plugin_path = profile / "plugin"
    primary_home = profile / "primary-home"
    primary_gemini = primary_home / ".gemini"
    pinned = profile / "bin" / "antigravity-1.5.30"
    for path in (profile, profile / "home", gemini, plugin_path, primary_home,
                 primary_gemini, pinned.parent, pinned, gemini / "antigravity-cli",
                 primary_gemini / "antigravity-cli", config_path):
        if path.is_symlink():
            raise SystemExit(f"Unexpected symlink at {path}")

    original = config_path.read_bytes()
    config = json.loads(original)
    providers = config.setdefault("agents", {}).setdefault("providers", {})
    plugins = config.setdefault("plugins", {})
    primary = providers.get("antigravity", {})
    primary_env = {
        "HOME": str(primary_home),
        "GEMINI_HOME": str(primary_gemini),
        "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "true",
        "AGY_CLI_DISABLE_AUTO_UPDATE": "true",
    }
    primary_command = [str(pinned), "acp"]
    if primary.get("command", primary_command) != primary_command or primary.get("enabled") is False:
        raise SystemExit("Inspect the custom or disabled antigravity provider before installing.")
    existing_env = primary.get("env", {})
    for key, value in primary_env.items():
        if existing_env.get(key, value) != value:
            raise SystemExit(f"Conflicting antigravity setting: {key}")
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
    helper = (ASSETS / "agy2").read_bytes()
    assets = {
        profile / "agy1": helper,
        profile / "agy2": helper,
        profile / "kernel-path": (str(kernel) + "\n").encode(),
        **{plugin_path / p.name: p.read_bytes() for p in (ASSETS / "plugin").iterdir()
           if p.is_file()},
    }
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    upgrade = False
    for path, content in assets.items():
        if path.is_symlink():
            raise SystemExit(f"Unexpected symlink at {path}")
        if path.exists() and path.read_bytes() != content:
            if path == profile / "agy2" and hashlib.sha256(path.read_bytes()).hexdigest() == LEGACY_SHA256:
                upgrade = True
            else:
                raise SystemExit(f"Existing file conflicts with installation: {path}")

    source = pinned if pinned.exists() else (args.primary_kernel or kernel).expanduser().resolve(strict=True)
    check_version(source)
    for directory in (gemini, primary_gemini, plugin_path, pinned.parent):
        directory.mkdir(parents=True, exist_ok=True)
    if not pinned.exists():
        with tempfile.NamedTemporaryFile(dir=pinned.parent, delete=False) as tmp:
            with source.open("rb") as binary:
                shutil.copyfileobj(binary, tmp)
        os.chmod(tmp.name, 0o700)
        check_version(tmp.name)
        os.replace(tmp.name, pinned)

    for path, content in assets.items():
        if path == profile / "agy2" and upgrade:
            shutil.copy2(path, profile / f"agy2.bak-{stamp}")
        elif path.exists():
            continue
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(content)
        if path.name in ("agy1", "agy2"):
            os.chmod(tmp.name, 0o700)
        os.replace(tmp.name, path)

    providers["antigravity"] = {
        **primary, "enabled": True, "command": primary_command,
        "env": {**existing_env, **primary_env},
    }
    providers[PROVIDER] = provider_config
    plugins[PLUGIN] = plugin_config
    config["pluginsEnabled"] = True
    if config != json.loads(original):
        backup = root / f"config.json.bak-agy2-{stamp}"
        with backup.open("xb") as handle:
            handle.write(original)
        with tempfile.NamedTemporaryFile(dir=root, prefix=".agy2-config-", delete=False) as handle:
            handle.write((json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode())
        os.replace(handle.name, config_path)
        print(f"Configuration backup: {backup}")
    subprocess.run([paseo, "reload"], check=True)
    subprocess.run([paseo, "plugin", "ls", PLUGIN], check=True)
    print(f"Check both profiles with {profile}/agy1 status and {profile}/agy2 status.")
    print("Run login for unsigned profiles, then verify.")


if __name__ == "__main__":
    main()
