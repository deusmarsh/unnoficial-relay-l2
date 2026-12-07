"""Build the standalone RU installer using system frameworks only."""
import argparse
from pathlib import Path
import plistlib
import shutil
import subprocess

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-dir', type=Path, default=root / '.build')
output = parser.parse_args().build_dir.resolve()
contents = output / 'Relay Legacy.app' / 'Contents'
binary = contents / 'MacOS' / 'RelayLegacy'
resources = contents / 'Resources'
resources.mkdir(parents=True, exist_ok=True)
binary.parent.mkdir(exist_ok=True)
# Ship the same regional setup and runner used by the source entry point.
for name in (
    'unified/4game-modules-v1.zip', 'regional.py', 'publisher_installer.py', 'publisher-verifier-wheels.json', 'regional_runtime.py', 'regional-runtime.json', 'regional_profiles.py',
    'install.py', 'metal_runtime.py', 'material_fix.py', 'x87_audio.py', 'runtime_environment.py',
    'dependencies.json', 'run_stock_launcher.py', 'app_paths.py', 'prepare_game_fonts.py',
    'prepare_updater_ca.py', 'launcher_startup.py', 'launcher_connection.py',
    'cef-direct-window.txt', 'certificates/isrg-root-x1.pem', 'patches/sync.c.patch',
    'patches/ntoskrnl.exe.spec.patch', 'patches/mtld3d-zero-multiply.patch',
):
    target = resources / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / name, target)
shutil.copyfile(root / 'unified' / 'prepare.sh', resources / 'prepare.sh')
(contents / 'Info.plist').write_bytes(plistlib.dumps(dict(
    CFBundleIdentifier='org.lineagemacos.relay.unified.ru',
    CFBundleName='Relay Legacy', CFBundleExecutable='RelayLegacy',
    CFBundlePackageType='APPL', CFBundleDevelopmentRegion='en', CFBundleLocalizations=['en'],
    CFBundleVersion='2', CFBundleShortVersionString='0.2',
    LSMinimumSystemVersion='13.0', NSHighResolutionCapable=True)))
subprocess.run(['xcrun', 'swiftc', '-module-cache-path', str(root / '.build/module-cache'),
                '-parse-as-library', '-target', 'arm64-apple-macos13.0',
                str(root / 'unified' / 'Relay.swift'), '-o', str(binary)], check=True)
subprocess.run(['codesign', '--force', '--sign', '-', str(contents.parent)], check=True)
subprocess.run(['codesign', '--verify', '--deep', '--strict', str(contents.parent)], check=True)
archive = output / 'Relay-Legacy-Mac.zip'
subprocess.run(['/usr/bin/ditto', '-c', '-k', '--norsrc', '--keepParent',
                str(contents.parent), str(archive)], check=True)
print(archive)
