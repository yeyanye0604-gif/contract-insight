#!/usr/bin/env python3
"""下载可本地部署的 GGUF 大模型，或通过 Ollama 拉取模型。

示例：
    python scripts/download_model.py --list
    python scripts/download_model.py --quant q4_k_m
    python scripts/download_model.py --repo Qwen/Qwen2.5-3B-Instruct-GGUF --quant q4_k_m
    python scripts/download_model.py --ollama qwen2.5:7b

下载完成后仍需使用 llama.cpp / Ollama 将模型以 OpenAI 兼容接口启动，
再把 LLM_BASE_URL 指向该接口，详见 docs/LLM.md。

脚本只依赖 Python 标准库，支持断点续传。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_REPO = "Qwen/Qwen2.5-7B-Instruct-GGUF"
DEFAULT_ENDPOINT = os.environ.get("HF_ENDPOINT", "https://huggingface.co")
CHUNK_SIZE = 1024 * 1024


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def request_json(url: str) -> object:
    headers = {"User-Agent": "contract-insight-model-downloader/1.0"}
    token = os.environ.get("HF_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def list_gguf_files(endpoint: str, repo: str) -> list[dict]:
    api_url = f"{endpoint.rstrip('/')}/api/models/{repo}/tree/main?recursive=true"
    payload = request_json(api_url)
    if not isinstance(payload, list):
        raise RuntimeError("模型仓库返回了无法识别的数据。")
    files = []
    for item in payload:
        path = str(item.get("path", ""))
        if item.get("type") == "file" and path.lower().endswith(".gguf"):
            files.append(
                {
                    "path": path,
                    "size": int((item.get("lfs") or {}).get("size") or item.get("size") or 0),
                }
            )
    return sorted(files, key=lambda item: item["path"])


def resolve_files(files: list[dict], quant: str) -> list[dict]:
    needle = quant.lower().replace("-", "_")
    selected = [item for item in files if needle in item["path"].lower()]
    # 说明文件与视觉投影文件不是主模型权重，默认跳过。
    selected = [
        item
        for item in selected
        if "mmproj" not in item["path"].lower()
        and not item["path"].lower().endswith(".md")
    ]
    return selected


def download_file(endpoint: str, repo: str, remote_path: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    encoded_path = urllib.parse.quote(remote_path, safe="/")
    url = f"{endpoint.rstrip('/')}/{repo}/resolve/main/{encoded_path}?download=true"
    headers = {"User-Agent": "contract-insight-model-downloader/1.0"}
    token = os.environ.get("HF_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    existing = target.stat().st_size if target.exists() else 0
    if existing:
        headers["Range"] = f"bytes={existing}-"
        print(f"发现未完成文件，从 {human_size(existing)} 处续传：{target.name}")

    request = urllib.request.Request(url, headers=headers)
    try:
        response = urllib.request.urlopen(request, timeout=120)
    except urllib.error.HTTPError as exc:
        if exc.code == 416 and target.exists():
            print(f"文件已完整：{target}")
            return
        raise RuntimeError(f"下载失败：HTTP {exc.code} {exc.reason}") from exc

    mode = "ab" if existing and getattr(response, "status", 200) == 206 else "wb"
    if mode == "wb":
        existing = 0
    content_length = int(response.headers.get("Content-Length") or 0)
    total = existing + content_length if content_length else 0
    downloaded = existing
    started = time.monotonic()
    last_report = 0.0

    with target.open(mode) as output:
        while True:
            chunk = response.read(CHUNK_SIZE)
            if not chunk:
                break
            output.write(chunk)
            downloaded += len(chunk)
            now = time.monotonic()
            if now - last_report > 0.5:
                elapsed = max(now - started, 0.01)
                speed = (downloaded - existing) / elapsed
                if total:
                    percent = min(100, downloaded / total * 100)
                    text = (
                        f"\r{percent:5.1f}%  {human_size(downloaded)} / {human_size(total)}"
                        f"  {human_size(int(speed))}/s"
                    )
                else:
                    text = f"\r{human_size(downloaded)}  {human_size(int(speed))}/s"
                print(text, end="", flush=True)
                last_report = now
    print()
    if total and downloaded < total:
        raise RuntimeError(
            f"文件未下载完整（{human_size(downloaded)} / {human_size(total)}），请重新运行脚本续传。"
        )
    print(f"已保存：{target}")


def run_ollama(model: str) -> int:
    executable = shutil.which("ollama")
    if not executable:
        print("[错误] 未检测到 Ollama。请先安装：https://ollama.com/download")
        print("安装后可执行：ollama pull qwen2.5:7b")
        return 1
    print(f"通过 Ollama 拉取模型：{model}")
    result = subprocess.run([executable, "pull", model], check=False)
    if result.returncode != 0:
        print("[错误] Ollama 模型下载失败，请检查网络或模型名称。")
        return result.returncode
    print("\n下载完成。启动模型服务并让合同慧眼连接：")
    print("  ollama serve")
    print("  # .env 中设置：")
    print("  LLM_PROVIDER=openai")
    print("  LLM_BASE_URL=http://127.0.0.1:11434/v1")
    print("  LLM_API_KEY=ollama")
    print(f"  LLM_MODEL={model}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="下载合同慧眼可用的本地大模型")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"HF 模型仓库，默认 {DEFAULT_REPO}")
    parser.add_argument("--quant", default="q4_k_m", help="量化版本关键字，默认 q4_k_m")
    parser.add_argument("--output", default="models", help="下载目录，默认 ./models")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="HF 站点或镜像，可用 HF_ENDPOINT")
    parser.add_argument("--list", action="store_true", help="仅列出仓库中的 GGUF 文件")
    parser.add_argument("--ollama", metavar="MODEL", help="改用 Ollama 下载，如 qwen2.5:7b")
    args = parser.parse_args()

    if args.ollama:
        return run_ollama(args.ollama)

    endpoint = args.endpoint.rstrip("/")
    print(f"读取模型仓库：{args.repo}")
    print(f"镜像/站点：{endpoint}")
    try:
        files = list_gguf_files(endpoint, args.repo)
    except (urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"[错误] 无法读取模型仓库：{exc}")
        print("如在中国大陆网络环境，可尝试：")
        print("  $env:HF_ENDPOINT='https://hf-mirror.com'   # PowerShell")
        print("  export HF_ENDPOINT=https://hf-mirror.com    # Linux/macOS")
        return 1

    if not files:
        print("该仓库未找到 GGUF 文件。")
        return 1
    if args.list:
        print(f"\n共 {len(files)} 个 GGUF 文件：")
        for item in files:
            print(f"  {item['path']}  ({human_size(item['size'])})")
        return 0

    selected = resolve_files(files, args.quant)
    if not selected:
        print(f"[错误] 没找到包含 “{args.quant}” 的 GGUF 文件。可先运行 --list 查看。")
        return 1

    total_size = sum(item["size"] for item in selected)
    print(f"\n将下载 {len(selected)} 个文件，约 {human_size(total_size)}：")
    for item in selected:
        print(f"  - {item['path']} ({human_size(item['size'])})")
    print("\n模型文件较大，下载可能持续较长时间；中断后重新运行可断点续传。")

    output_dir = Path(args.output).resolve()
    try:
        for item in selected:
            target = output_dir / Path(item["path"]).name
            if target.exists() and item["size"] and target.stat().st_size == item["size"]:
                print(f"已存在且大小一致，跳过：{target}")
                continue
            download_file(endpoint, args.repo, item["path"], target)
    except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
        print(f"\n[错误] {exc}")
        return 1

    print("\n下载完成。使用 llama.cpp 启动 OpenAI 兼容服务：")
    print(f"  llama-server -m \"{output_dir / selected[0]['path']}\" --port 8080 -c 16384")
    print("  如果文件为分片模型，请使用第一个分片文件加载，llama.cpp 会自动读取其余分片。")
    print("\n然后修改 .env：")
    print("  LLM_PROVIDER=openai")
    print("  LLM_BASE_URL=http://127.0.0.1:8080/v1")
    print("  LLM_API_KEY=local")
    print("  LLM_MODEL=local-qwen")
    print("\n更多部署方式见 docs/LLM.md。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
