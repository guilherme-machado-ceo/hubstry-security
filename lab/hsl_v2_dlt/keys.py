"""Ephemeral private material and exportable public registry."""

import hashlib
import json
import os
import tempfile
from importlib.metadata import version
from pathlib import Path


class BackendUnavailable(RuntimeError):
    """The pinned real backend could not be used."""


def provider():
    from hsl.hsl_auth_v2 import PQCProvider

    try:
        backend = PQCProvider()
        versions = backend.backend_metadata()
        if versions["oqs_version"] != "0.16.0" or version("liboqs-python") != "0.16.0":
            raise ValueError("unexpected backend version")
    except (ImportError, RuntimeError, OSError, ValueError) as error:
        raise BackendUnavailable from error
    return backend, versions


def private_directory(repo):
    location = Path("/tmp").resolve()
    if location.is_relative_to(repo.resolve()):
        raise RuntimeError("temporary keys would be inside the repository")
    return tempfile.TemporaryDirectory(prefix="hsl-dlt-", dir=location)


def generate(backend, directory, identities):
    registry = {}
    for name in identities:
        key = backend.generate_sig_keypair()
        path = directory / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(key.secret_key)
        registry[name] = {"pk_hex": key.public_key.hex(),
                          "fingerprint": hashlib.sha256(key.public_key).hexdigest()}
    return registry


def scan(directory, secrets):
    """Return paths containing private bytes or their hexadecimal encoding."""
    patterns = [pattern for key in secrets for pattern in (key, key.hex().encode(), key.hex().upper().encode())]
    matches = []
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            if any(pattern in data for pattern in patterns):
                matches.append(str(path.relative_to(directory)))
    return matches


def save_registry(path, registry):
    path.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
