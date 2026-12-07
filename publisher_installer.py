"""Verify the publisher of a Windows launcher before installation."""
import json
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


@lru_cache(maxsize=None)
def verifier(cache):
    from install import fetch

    cache.mkdir(parents=True, exist_ok=True)
    wheels = json.loads(Path(__file__).with_name('publisher-verifier-wheels.json').read_text())
    # These pinned pure-Python wheels need no build or system installation.
    directory = tempfile.TemporaryDirectory(prefix='lineage-publisher-verifier-')
    try:
        for item in wheels:
            with zipfile.ZipFile(fetch(item, cache)) as wheel:
                wheel.extractall(directory.name)
        sys.path.insert(0, directory.name)
        if sys.platform == 'darwin':
            # Resolve LibreSSL through Apple's Python SSL extension. Its linked
            # libraries live in the dyld cache on current macOS releases.
            import _ssl
            import oscrypto
            oscrypto.use_openssl(_ssl.__file__, _ssl.__file__)
        from signify.authenticode.signed_file.pe import SignedPEFile
    except BaseException:
        directory.cleanup()
        raise
    return SignedPEFile, directory


def verify_publisher(stream, item, cache):
    pe_file, keep_alive = verifier(cache)
    try:
        signatures = pe_file(stream).verify(signature_types='embedded')
        for _, _, chains in signatures:
            for chain in chains:
                subject = chain[-1].asn1.subject.native
                if (subject.get('organization_name') == item['publisher']
                        and subject.get('country_name') == item['country']):
                    return
    except OSError as exc:
        raise RuntimeError('The system signature verifier is unavailable: ' + str(exc)) from exc
    except Exception as exc:
        raise ValueError('Could not verify the launcher signature: ' + str(exc)) from exc
    raise ValueError('The launcher must be signed by ' + item['publisher'] + '.')

def fetch_installer(item, cache, selected):
    """Keep the tested installer fast path and accept signed publisher updates."""
    import install

    if selected is None:
        try:
            return install.fetch(item, cache)
        except (RuntimeError, subprocess.CalledProcessError) as exc:
            print(f'Automatic installer download failed: {exc}', file=sys.stderr)
            raise SystemExit(42) from exc

    target = cache / item['file']
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as temp:
        candidate = Path(temp.name)
    try:
        shutil.copyfile(selected, candidate)
        if install.digest(candidate, 'sha256') != item['sha256']:
            with candidate.open('rb') as stream:
                verify_publisher(stream, item, cache / 'publisher-verifier')
        candidate.replace(target)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'Could not verify the selected installer: {exc}', file=sys.stderr)
        raise SystemExit(42) from exc
    finally:
        candidate.unlink(missing_ok=True)
    return target
