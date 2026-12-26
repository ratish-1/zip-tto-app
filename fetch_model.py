"""Build-time downloads only. Verify both files before extraction."""

from pathlib import Path
import hashlib, urllib.request, zipfile, shutil, time

root = Path("/opt/owl")
root.mkdir(exist_ok=True)


def fetch(url, digest, name):
    out = root / name
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as src, out.open("wb") as f:
                shutil.copyfileobj(src, f)
            with out.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError("Checksum mismatch for " + name)
            return out
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)


archive = fetch(
    "https://github.com/ggml-org/llama.cpp/releases/download/b5046/llama-b5046-bin-ubuntu-x64.zip",
    "10195e6ccc8ef5908e6d5842f9ca34389a22338b0d6ab618cfa0f909b461a28e",
    "runtime.zip",
)
with zipfile.ZipFile(archive) as z:
    for item in z.namelist():
        name = Path(item).name
        if name == "llama-cli" or name.endswith(".so") or name.startswith("LICENSE"):
            (root / name).write_bytes(z.read(item))
(root / "llama-cli").chmod(0o755)
archive.unlink()
fetch(
    "https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf",
    "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d",
    "mini.gguf",
)
