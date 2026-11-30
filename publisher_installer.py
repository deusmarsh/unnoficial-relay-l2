"""Verify the publisher of a Windows launcher before installation."""
import json
from functools import lru_cache
from pathlib import Path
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
    except Exception as exc:
        raise ValueError('Could not verify the launcher signature: ' + str(exc)) from exc
    raise ValueError('The launcher must be signed by ' + item['publisher'] + '.')
