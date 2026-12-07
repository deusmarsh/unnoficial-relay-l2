"""Install prebuilt 4game modules into a private, relocatable runtime."""
import argparse
import fcntl
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

import install
import material_fix
import metal_runtime
import x87_audio
from runtime_environment import METAL_PROFILE

ROOT = Path(__file__).resolve().parent
BASE = {'metal_engine': 'metal-engine', 'metal_renderer': 'metal-renderer', 'support': 'support'}
MODULES = {'ntoskrnl.exe': 'corrected-metal/runtime/lib/wine/x86_64-windows/ntoskrnl.exe',
           'mtld3d.so': 'corrected-metal/runtime/lib/wine/x86_64-unix/mtld3d.so',
           'GuardedMutexProbe.exe': 'GuardedMutexProbe.exe',
           'X87AudioProbe.exe': 'x87-audio/X87AudioProbe.exe'}


def pack(work, output):
    config = json.loads((work / 'config.prepared.json').read_text())
    if config['runtime_identity'] != metal_runtime.identity(ROOT, install.MANIFEST):
        raise RuntimeError('Build recipe mismatch.')
    material_fix.verify_renderer(config)
    validation = json.loads((work / 'x87-audio/validation.json').read_text())
    if not all(validation.get(key) for key in ('metal_d3d9_present', 'active_audio_endpoint',
                                               'cooperative_hook_confirmed', 'x87_numeric_check')):
        raise RuntimeError('Missing successful runtime validation.')
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, source in MODULES.items():
            archive.write(work / source, name)
        for name in ('licenses/WINE-COPYING.LIB', 'licenses/WINE-LICENSE', 'licenses/MTLD3D-LICENSE',
                     'GuardedMutexProbe.c', 'MetalAudioProbe.c', 'patches/mtld3d-zero-multiply.patch',
                     'patches/sync.c.patch', 'patches/ntoskrnl.exe.spec.patch', 'THIRD_PARTY_NOTICES.md'):
            archive.write(ROOT / name, name)
    print(install.digest(output, 'sha256'))


def prepare(work):
    work.mkdir(exist_ok=True, parents=True)
    with (work / '.prepare.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return prepare_locked(work)


def prepare_locked(work):
    item = json.loads((ROOT / 'regional-runtime.json').read_text())
    cache = work / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    destination = work / item['sha256']
    if item['base_identity'] != metal_runtime.identity(ROOT, install.MANIFEST) or (
            item['material_patch_sha256'] != material_fix.sha(ROOT / material_fix.PATCH)):
        raise RuntimeError('Prebuilt modules do not match this source release.')
    if not destination.exists():
        bundled = ROOT / 'unified' / item['file']
        if bundled.is_file():
            install.verify(bundled, item)
            archive = bundled
        else:
            archive = install.fetch(item, cache)
        with tempfile.TemporaryDirectory(dir=work) as temporary:
            stage = Path(temporary) / 'runtime'
            stage.mkdir()
            for key, folder in BASE.items():
                install.unpack(install.fetch(install.MANIFEST[key], cache), stage / folder)
            tree = stage / 'metal-engine/engine/lib/wine'
            renderer = stage / 'metal-renderer'
            for arch in ('i386-windows', 'x86_64-windows'):
                shutil.copy2(renderer / 'wine' / arch / 'mtld3d.dll', tree / arch / 'mtld3d.dll')
            paths = {'ntoskrnl.exe': tree / 'x86_64-windows/ntoskrnl.exe',
                     'mtld3d.so': tree / 'x86_64-unix/mtld3d.so',
                     'GuardedMutexProbe.exe': stage / 'GuardedMutexProbe.exe',
                     'X87AudioProbe.exe': stage / 'X87AudioProbe.exe'}
            with zipfile.ZipFile(archive) as modules:
                for name, path in paths.items():
                    path.write_bytes(modules.read(name))
                    path.chmod(0o755)
            install.support_libraries(stage / 'support/Wine Devel.app/Contents/Resources/wine/lib', stage / 'libraries')
            shutil.rmtree(stage / 'support')
            sidecar = install.fetch(install.MANIFEST['x87_sidecar'], cache)
            x87_audio.unpack_sidecar(sidecar, stage / 'x87sidecar')
            stage.rename(destination)
    engine = destination / 'metal-engine/engine'
    for name, relative in {'ntoskrnl.exe': 'metal-engine/engine/lib/wine/x86_64-windows/ntoskrnl.exe',
                           'mtld3d.so': 'metal-engine/engine/lib/wine/x86_64-unix/mtld3d.so',
                           'GuardedMutexProbe.exe': 'GuardedMutexProbe.exe',
                           'X87AudioProbe.exe': 'X87AudioProbe.exe'}.items():
        install.verify(destination / relative, {'sha256': item['modules_sha256'][name]})
    return dict(wine=str(engine / 'bin/wine'), wineserver=str(engine / 'bin/wineserver'),
                library_paths=[str(engine / 'lib'), str(destination / 'libraries')],
                framework_path=str(destination / 'metal-engine/frameworks'), runtime_profile=METAL_PROFILE,
                metal_renderer_dir=str(destination / 'metal-renderer'), probes=str(destination),
                x87_audio={'sidecar': str(destination / 'x87sidecar'), 'version': x87_audio.dependency()['version']},
                material_fix={'patch_sha256': material_fix.sha(ROOT / material_fix.PATCH),
                              'native_sha256': item['renderer_sha256']})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Package modules from a validated source build.')
    parser.add_argument('work', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    pack(args.work, args.output)
