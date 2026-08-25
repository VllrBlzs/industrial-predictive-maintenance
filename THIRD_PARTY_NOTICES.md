# Third-Party Software Notices

This project uses third-party Python packages. The complete resolved dependency
inventory and exact versions are recorded in `requirements-lock.txt`.

Dependencies are not vendored into the source repository. Docker images install
the original, unmodified package distributions. Every dependency remains
subject to its own license; the project's MIT License does not replace those
licenses.

## Direct Dependencies

| Package | Version | License |
|---|---:|---|
| FastAPI | 0.141.1 | MIT |
| Starlette | 1.3.1 | BSD-3-Clause |
| Joblib | 1.5.3 | BSD-3-Clause |
| NumPy | 2.5.1 | BSD-3-Clause and bundled-component licenses |
| pandas | 3.0.5 | BSD-3-Clause |
| Psycopg | 3.3.4 | LGPL-3.0-only |
| Psycopg Binary | 3.3.4 | LGPL-3.0-only |
| Pydantic | 2.13.4 | MIT |
| python-dotenv | 1.2.2 | BSD-3-Clause |
| scikit-learn | 1.9.0 | BSD-3-Clause |
| Uvicorn | 0.52.1 | BSD-3-Clause |
| Streamlit | 1.61.1 | Apache-2.0 |
| pytest | 9.1.1 | MIT |
| HTTPX2 | 2.12.0 | BSD-3-Clause |

## Psycopg

The API uses `psycopg` and `psycopg-binary` as unmodified PostgreSQL driver
dependencies.

- Version: `3.3.4`
- License: GNU Lesser General Public License v3.0 only
- Source: https://github.com/psycopg/psycopg
- License text: https://www.gnu.org/licenses/lgpl-3.0.html

The installed distributions retain their original `LICENSE.txt` files. No
Psycopg source code is copied into or modified by this repository.

## Certifi

`certifi` is installed transitively and provides the Mozilla CA certificate
bundle used for TLS verification.

- Version: `2026.7.22`
- License: Mozilla Public License 2.0
- Source: https://github.com/certifi/python-certifi
- License text: https://www.mozilla.org/MPL/2.0/

The installed distribution retains its original license file. No Certifi source
or certificate bundle is modified by this repository.

## Remaining Dependencies

The remaining locked dependencies use permissive MIT, BSD, Apache-2.0,
PSF-2.0, MIT-CMU, 0BSD, Zlib, or CC0 licenses. Package-specific license files
and metadata remain part of their installed distributions.

This inventory must be reviewed whenever `requirements-lock.txt` changes.
