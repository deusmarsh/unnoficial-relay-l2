#!/usr/bin/env python3
"""Install and open the official regional launchers in separate Wine prefixes."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

import install
import metal_runtime
from regional_profiles import PROFILES, distribution
from runtime_environment import configure_game_dpi, configure_launcher_display, wine_environment

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('list', 'setup', 'run'))
    parser.add_argument('profile', choices=PROFILES, nargs='?')
    parser.add_argument('--runtime', type=Path, help='Existing source runtime configuration')
    parser.add_argument('--prebuilt-dir', type=Path, help='Prepare the pinned Wine runtime for 4game RU')
    parser.add_argument('--installer', type=Path, help='Previously downloaded official installer')
    parser.add_argument('--data', type=Path, default=ROOT / '.regional', help='Regional profile parent')
    args = parser.parse_args()
    if args.action == 'list':
        for key, profile in PROFILES.items():
            print(f'{key}   {profile.launcher}   {profile.territory}   {", ".join(profile.games)}')
        return
    if not args.profile:
        parser.error('Choose a listed profile.')
    if args.profile == 'inn-games-eu':
        if args.runtime or args.installer:
            parser.error('Inn.games uses the standard source installer.')
        subprocess.run([ROOT / 'dev', args.action], cwd=ROOT, check=True)
        return
    data = args.data.expanduser().resolve() / args.profile
    os.umask(0o077)
    data.mkdir(parents=True, exist_ok=True)
    with (data / 'session.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('A regional setup or launch is already in progress.')
        execute(args, data)


def execute(args, data):
    config_path = data / 'config.local.json'
    prefix = data / 'prefix'
    if config_path.exists():
        config = json.loads(config_path.read_text())
        if config.get('distribution') != args.profile or Path(config['prefix']).resolve() != prefix:
            raise RuntimeError('The saved regional configuration belongs to another profile.')
    elif args.action == 'setup':
        if getattr(args, 'prebuilt_dir', None) and args.profile == '4game-ru':
            from regional_runtime import prepare
            config = prepare(args.prebuilt_dir.resolve())
        else:
            source = args.runtime or ROOT / 'config.local.json'
            config = json.loads(source.expanduser().read_text())
        config.update(prefix=str(prefix), distribution=args.profile)
    else:
        raise RuntimeError('Run setup for this profile first.')
    if prefix.is_symlink():
        raise RuntimeError('Choose a regional profile with a dedicated directory.')
    region = distribution(config)
    runner = prefix / 'drive_c/Program Files (x86)' / region.runner
    env = wine_environment(config)
    if args.action == 'setup':
        if runner.is_file():
            print(f'{region.launcher} is already installed. Use the run command.')
            return
        marker = prefix / install.MARKER
        if prefix.is_symlink() or (prefix.exists() and not (config_path.is_file() and marker.is_file())):
            raise RuntimeError('The target prefix already exists and is not owned by this installer.')
        pending = config_path.with_suffix('.tmp')
        pending.write_text(json.dumps(config, indent=2) + '\n')
        pending.replace(config_path)
        prefix.mkdir(exist_ok=True)
        marker.touch(exist_ok=True)
        cache = data / 'cache'
        cache.mkdir(exist_ok=True)
        key = 'purple_installer' if args.profile == 'purple-na' else '4game_installer'
        item = install.MANIFEST[key]
        if args.profile == '4game-ru':
            from publisher_installer import fetch_installer
            installer = fetch_installer(item, cache, args.installer)
        else:
            installer = args.installer.expanduser().resolve() if args.installer else install.fetch(item, cache)
            install.verify(installer, item)
        subprocess.run([config['wine'], 'wineboot', '-u'], env=env, check=True, timeout=180)
        if config.get('runtime_profile') == 'metal-no-audio-v1':
            metal_runtime.install_prefix(config, install)
        install.prepare_game_fonts(prefix)
        subprocess.run([config['wine'], 'reg', 'add', r'HKCU\Software\Microsoft\Avalon.Graphics',
                        '/v', 'DisableHWAcceleration', '/t', 'REG_DWORD', '/d', '1', '/f'],
                       env=env, check=True, timeout=60)
        if args.profile == 'purple-na':
            from purple_framework import framework
            archives = {k: install.fetch(install.MANIFEST[k], cache) for k in ('dotnet40', 'dotnet471')}
            framework(config, archives, data, install)
        subprocess.run([config['wine'], 'reg', 'query', r'HKCU\Control Panel\International',
                        '/v', 'LocaleName'], env=env, check=True, timeout=60)
        if not runner.is_file():
            configure_launcher_display(config, env)
            configure_game_dpi(config, env)
            print(f'Opening {region.launcher} setup. Review the publisher prompts in its window.', flush=True)
            subprocess.run([config['wine'], str(installer)], cwd=data, env=env, check=True)
        if not runner.is_file():
            raise RuntimeError('Finish the official installer, then run this profile again.')
        print(f'{region.launcher} installed. Use the run command to open it.')
        return
    if not runner.is_file():
        raise RuntimeError('Official launcher missing. Finish setup for this profile.')
    if args.profile == 'purple-na':
        configure_launcher_display(config, env)
        subprocess.run([config['wine'], str(runner)], cwd=runner.parent, env=env, check=True)
    else:
        env['LINEAGE_DATA_DIR'] = str(data)
        subprocess.run([sys.executable, ROOT / 'run_stock_launcher.py'], cwd=ROOT, env=env, check=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f'Regional launcher stopped: {exc}')
