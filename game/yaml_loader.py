"""Fast YAML loading helper using PyYAML's compiled CSafeLoader when available."""

from __future__ import annotations

from typing import Any, IO, Union

import yaml

_LOADER: Any = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def load_yaml(stream: Union[str, bytes, IO[str], IO[bytes]]) -> Any:
    return yaml.load(stream, Loader=_LOADER)
