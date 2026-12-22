#!/usr/bin/env bash
# Workers에 함께 올릴 Python 부품을 python_modules/ 에 내려받는다.
# Cloudflare의 pywrangler가 Windows에서 실패해 같은 일을 직접 한다. backend 폴더에서 실행.
set -e
uv="${UV:-.venv/Scripts/uv}"
rm -rf python_modules
"$uv" pip install --target python_modules --python-version 3.13 --python-platform wasm32-pyodide2025 \
  --only-binary :all: --extra-index-url https://index.pyodide.org/0.28.3 --index-strategy unsafe-best-match \
  argon2-cffi fastapi httpx pillow pydantic-settings pyjwt python-multipart workers-runtime-sdk
# httpx는 Workers의 fetch로 통신하도록 고쳐진 Pyodide 배포판을 덮어써야 한다(PyPI판은 연결 실패).
"$uv" pip install --target python_modules --python-version 3.13 --python-platform wasm32-pyodide2025 \
  --no-deps --reinstall-package httpx --index-url https://index.pyodide.org/0.28.3 httpx==0.28.1
