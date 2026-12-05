"""Record the provider and liboqs files used by the laboratory."""

from hashlib import sha256
from importlib.metadata import distribution
from inspect import getmodule
from pathlib import Path
import re

from .provenance import PROVIDER, ROOT


def _file_record(path):
    return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}


def _native_library():
    mappings = Path("/proc/self/maps").read_text()
    matches = re.findall(r" (/[^\n]*/liboqs\.so[^\n ]*)$", mappings, re.MULTILINE)
    paths = {Path(match).resolve() for match in matches}
    if len(paths) != 1:
        raise ValueError("could not identify one loaded liboqs shared library")
    return paths.pop()


def _provider_file(expected, imported, hashes):
    path = Path(imported.__file__).resolve()
    record = _file_record(path)
    if path != ROOT / expected or record["sha256"] != hashes[expected]:
        raise ValueError(f"imported provider source differs from Git: {expected}")
    return record


def _binding_files(package):
    binding = distribution("liboqs-python")
    sources = [item for item in binding.files or () if re.fullmatch(r"oqs/.+\.py", item.as_posix())]
    paths = {item.as_posix(): binding.locate_file(item).resolve() for item in sources}
    if Path(package.__file__).resolve() not in paths.values():
        raise ValueError("loaded oqs package does not match the installed distribution")
    return {item: _file_record(path) for item, path in paths.items()}


def backend_files(backend, hashes):
    module = getmodule(type(backend))
    adapter = module._backend
    providers = {expected: _provider_file(expected, imported, hashes)
                 for expected, imported in zip(PROVIDER, (module, adapter), strict=True)}
    return {"provider": providers, "liboqs_python": _binding_files(adapter.oqs),
            "native_liboqs": _file_record(_native_library())}
