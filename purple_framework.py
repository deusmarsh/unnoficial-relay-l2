"""Automatic provider prerequisites; publisher agreements and sign-in stay interactive."""
from pathlib import Path
import re
import subprocess
import tempfile
from xml.dom import minidom

def prepare_japanese_wpf_fallback(prefix):
    """Extend Japanese WPF fallback lists in this private .NET Framework prefix."""
    if not any(Path('/System/Library/Fonts').glob('*角* W3.ttc')):
        return
    framework_root = prefix / 'drive_c/windows/Microsoft.NET'
    for path in framework_root.glob('Framework*/v4.0.30319/WPF/Fonts/GlobalUserInterface.CompositeFont'):
        if prefix.resolve() not in path.resolve().parents:
            continue
        with minidom.parse(str(path)) as document:
            changed = False
            for mapping in document.getElementsByTagName('FontFamilyMap'):
                if mapping.getAttribute('Language') != 'ja':
                    continue
                target = mapping.getAttribute('Target')
                families = [name.strip() for name in target.split(',')]
                if 'MS Gothic' in families and 'Hiragino Sans W3' not in families:
                    mapping.setAttribute('Target', target + ', Hiragino Sans W3')
                    changed = True
            if changed:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
                    pending = Path(out.name)
                try:
                    pending.write_bytes(document.toxml(encoding='utf-8'))
                    pending.chmod(path.stat().st_mode & 0o777)
                    pending.replace(path)
                finally:
                    pending.unlink(missing_ok=True)


def winpath(path):
    return 'Z:' + str(Path(path).resolve()).replace('/', '\\')


def framework(config, archives, work, setup):
    prefix = Path(config['prefix'])
    if config.get('distribution') != 'purple-na' or not (prefix/setup.MARKER).is_file():
        raise RuntimeError('Framework setup requires an owned PURPLE environment.')
    env = setup.wine_env(config)
    log = work / 'framework-setup.log'
    def invoke(args, timeout=180, allowed=(0,)):
        with log.open('a') as output:
            log.chmod(0o600)
            done = subprocess.run([config['wine'], *map(str,args)], env=env, stdout=output, stderr=output, timeout=timeout)
        if done.returncode not in allowed:
            raise RuntimeError('Microsoft .NET setup failed; preparation is kept. See framework-setup.log.')
    if (prefix/'.microsoft-net471-ready').is_file():
        invoke([prefix/'drive_c/FrameworkProbe.exe'])
        return
    # Remove only Mono packages found inside this owned provider prefix.
    listing = subprocess.run([config['wine'], 'uninstaller', '--list'], env=env, capture_output=True, timeout=60, check=True)
    for line in listing.stdout.decode(errors='replace').splitlines():
        parts = line.split('|')
        if len(parts)>1 and parts[-1].strip() in ('Wine Mono','Wine Mono Runtime','Wine Mono Windows Support'):
            guid = parts[0].strip()
            if not re.fullmatch(r'\{[0-9A-Fa-f-]{36}\}', guid):
                raise RuntimeError('Unexpected Mono package identifier; no package removed.')
            invoke(['uninstaller','--remove',guid])
    # Shared Mono can advertise .NET without an MSI uninstall entry. Detect its
    # actual loader, remove only its fake version keys, and preserve the stub.
    mono_loaders = [prefix/'drive_c/windows'/arch/'mscoree.dll' for arch in ('syswow64','system32')]
    if any(p.is_file() and b'WINE_MONO_OVERRIDES' in p.read_bytes() for p in mono_loaders):
        for version in ('v3.5','v4'):
            for view in ('32','64'):
                invoke(['reg','delete',r'HKLM\Software\Microsoft\NET Framework Setup\NDP'+'\\'+version,'/f','/reg:'+view],allowed=(0,1))
        for loader in mono_loaders:
            if loader.is_file() and b'WINE_MONO_OVERRIDES' in loader.read_bytes():
                backup=loader.with_name('mscoree.wine-mono-backup.dll')
                if not backup.exists():backup.write_bytes(loader.read_bytes())
                loader.unlink()
        invoke(['reg','add',r'HKCU\Software\Wine\DllOverrides','/v','mscoree','/d','native','/f'])
    # This disables unsupported background precompilation in Wine, not the CLR.
    invoke(['reg','add',r'HKCU\Software\Wine\DllOverrides','/v','mscorsvw.exe','/d','','/f'])
    invoke(['reg','add',r'HKCU\Software\Wine\DllOverrides','/v','ngen.exe','/d','','/f'])
    for name in ('ngen.exe','mscorsvw.exe'):
        invoke(['taskkill','/F','/IM',name], allowed=(0,128))
    native = prefix / 'drive_c/windows/syswow64/mscoree.dll'
    base_marker = prefix / '.microsoft-net40-ready'
    try:
        if not base_marker.is_file():
            invoke(['winecfg','-v','winxp'])
            invoke([archives['dotnet40'],'/q','/norestart'], timeout=1200, allowed=(0,3010))
            invoke(['reg','add',r'HKCU\Software\Wine\DllOverrides','/v','mscoree','/d','native','/f'])
            if not native.is_file() or b'WINE_MONO_OVERRIDES' in native.read_bytes():
                raise RuntimeError('Microsoft CLR loader was not installed; the existing environment was kept.')
            base_marker.write_text('Microsoft .NET 4 base installer completed\n')
        invoke(['winecfg','-v','win7'])
        marker = prefix / '.microsoft-net471-ready'
        if not marker.is_file():
            invoke([archives['dotnet471'],'/q','/norestart'], timeout=1200, allowed=(0,3010))
        invoke(['reg','add',r'HKCU\Software\Wine\DllOverrides','/v','mscoree','/d','native','/f'])
        compiler = prefix / 'drive_c/windows/Microsoft.NET/Framework/v4.0.30319/csc.exe'
        probe = prefix / 'drive_c/FrameworkProbe.exe'
        invoke([compiler,'/nologo','/platform:x86','/out:'+winpath(probe),winpath(setup.ROOT/'FrameworkProbe.cs')])
        invoke([probe])
        marker.write_text('Microsoft .NET 4.7.1 verified on native CLR\n')
    finally:
        invoke(['winecfg','-v','win10'])
