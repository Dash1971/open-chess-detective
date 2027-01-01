# SPDX-License-Identifier: AGPL-3.0-only
import hashlib

HASHES = {
    "maia.pt": "3fc6181d5db789b45a15305732148757ae74efa3e0028e81ba335b462dac45c2",
    "ponder.pt": "0ac9fb74256f9be7d74808404364b90130c4d193f999c45b01e9b5ef64281bd1",
    "models.py": "14e97220bc28ead9b374329a64a76e8dc8ebb7ac2716fa61fc35aba746953ece",
    "model_registry.py": "f93b53bd92c9d54eef8f314b3242df2f0d0703ca448aeaf853fff320209bf10a",
    "full.parquet": "14f2df9c0448b76adda21a69cd786fa9881cde66d4cebbe5121d27590bcf7110",
    "tempo.py": "f930a58047d8abdadcc1e3c702acf5b1383e458ef20fa6653862b9b8c1af42f0",
    "rhythm.py": "5a7fe6a09178fb59899c71f953cd6eba48ddf7a7d80c98d5549550394eed8e44",
    "tempo.json": "2250790d32fd9541f84f3a650348181817a1d451822b7af27c4ae1e20091966f",
}


def verify(path):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != HASHES[path.name]:
            raise ValueError(f"Unexpected input: {path}")
