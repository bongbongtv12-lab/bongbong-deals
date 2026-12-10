#!/usr/bin/env python3
"""bongbong-deals → Cloudflare Pages 직접 업로드(Direct Upload) 배포.

CI 워크플로를 쓰지 않고, 빌드된 dist/ 폴더를 Cloudflare Pages API로 올린다.

    CLOUDFLARE_API_TOKEN=... python3 deploy.py            # 빌드 + 배포
    python3 deploy.py --project bongbong-deals

필요한 토큰 권한: Account → Cloudflare Pages → Edit
계정 ID: ACCOUNT_ID 상수(또는 CLOUDFLARE_ACCOUNT_ID 환경변수)
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "3ca44c0a51e48f74697b25563a89d2c0")
PROJECT = os.environ.get("CF_PROJECT", "bongbong-deals")
API = "https://api.cloudflare.com/client/v4"


def call(method: str, path: str, token: str, body: bytes | None = None, ctype: str | None = None):
    req = urllib.request.Request(f"{API}{path}", data=body, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if ctype:
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=120) as res:
            return json.loads(res.read().decode() or "{}")
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")
        raise SystemExit(f"HTTP {err.code} {method} {path}\n{detail}")


def ensure_project(token, account: str, project: str) -> None:
    res = call("GET", f"/accounts/{account}/pages/projects/{project}", token)
    if res.get("success"):
        print(f"project exists: {project}")
        return
    res = call(
        "POST",
        f"/accounts/{account}/pages/projects",
        token,
        json.dumps({"name": project, "production_branch": "main"}).encode(),
        "application/json",
    )
    if not res.get("success"):
        raise SystemExit(f"프로젝트 생성 실패: {json.dumps(res, ensure_ascii=False)}")
    print(f"project created: {project}")


def files_for_upload() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for path in sorted(DIST.rglob("*")):
        if path.is_file():
            files["/" + path.relative_to(DIST).as_posix()] = path.read_bytes()
    return files


def multipart(fields: dict[str, str], blobs: list[tuple[str, bytes]]) -> tuple[bytes, str]:
    boundary = "----pickle" + uuid.uuid4().hex
    out = bytearray()
    for name, value in fields.items():
        out += f"--{boundary}\r\n".encode()
        out += f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
        out += value.encode() + b"\r\n"
    for name, data in blobs:
        out += f"--{boundary}\r\n".encode()
        out += f'Content-Disposition: form-data; name="{name}"; filename="{name}"\r\n'.encode()
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        out += f"Content-Type: {ctype}\r\n\r\n".encode()
        out += data + b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={boundary}"


def main() -> None:
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        raise SystemExit("CLOUDFLARE_API_TOKEN 이 필요합니다.")
    project = PROJECT
    account = ACCOUNT_ID

    if "--skip-build" not in sys.argv:
        subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)

    ensure_project(token, account, project)

    files = files_for_upload()
    manifest = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    body, ctype = multipart(
        {"manifest": json.dumps(manifest), "branch": "main"},
        [(manifest[name], data) for name, data in files.items()],
    )
    res = call(
        "POST",
        f"/accounts/{account}/pages/projects/{project}/deployments",
        token,
        body,
        ctype,
    )
    if not res.get("success"):
        raise SystemExit(f"배포 실패: {json.dumps(res, ensure_ascii=False)}")
    result = res["result"]
    print("deployment id:", result.get("id"))
    print("url:", result.get("url"))
    for alias in result.get("aliases", []) or []:
        print("alias:", alias)


if __name__ == "__main__":
    main()
