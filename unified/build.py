"""Build the standalone RU installer using system frameworks only."""
import json
from pathlib import Path
import plistlib
import shutil
import subprocess

root = Path(__file__).resolve().parents[1]
contents = root / '.build' / 'Relay Legacy.app' / 'Contents'
binary = contents / 'MacOS' / 'RelayLegacy'
resources = contents / 'Resources'
resources.mkdir(parents=True, exist_ok=True)
binary.parent.mkdir(exist_ok=True)
deps = json.loads((root / 'dependencies.json').read_text())
for name in ('support', '4game_installer'):
    for key in ('url', 'sha256'):
        (resources / f'{name}.{key}').write_text(deps[name][key])
shutil.copyfile(root / 'unified' / 'prepare.sh', resources / 'prepare.sh')
(contents / 'Info.plist').write_bytes(plistlib.dumps(dict(
    CFBundleIdentifier='org.lineagemacos.relay.unified.ru',
    CFBundleName='Relay Legacy', CFBundleExecutable='RelayLegacy',
    CFBundlePackageType='APPL', CFBundleVersion='1', CFBundleShortVersionString='0.1',
    LSMinimumSystemVersion='13.0', NSHighResolutionCapable=True)))
subprocess.run(['xcrun', 'swiftc', '-parse-as-library', '-target', 'arm64-apple-macos13.0',
                str(root / 'unified' / 'Relay.swift'), '-o', str(binary)], check=True)
subprocess.run(['codesign', '--force', '--sign', '-', str(contents.parent)], check=True)
subprocess.run(['codesign', '--verify', '--deep', '--strict', str(contents.parent)], check=True)
print(contents.parent)
