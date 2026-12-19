"""İzmir Engelsiz Destek'in tarayıcı içi (Pyodide) demo sürümünü üretir.

Kullanım:  python demo/build.py
Çıktı:     demo/site/  (Claude sayfası olarak veya herhangi bir statik sunucuda açılabilir)

Sitenin gerçek Python kodu (FastAPI + SQLAlchemy) Pyodide ile tarayıcıda çalışır; /api/ istekleri
fetch üzerinden doğrudan uygulamaya yönlendirilir. Veritabanı tarayıcı belleğindeki SQLite'tır ve
sayfa yenilenince demo verisiyle yeniden oluşur.

İnternet gerekir: Pyodide sürümü GitHub'dan, pyjwt ve python-multipart PyPI'dan indirilir (ilk çalıştırmada).
"""
import base64
import json
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

PYODIDE_VERSION = "314.0.8"
HERE = Path(__file__).resolve().parent
SRC = HERE.parent
CACHE = HERE / ".cache"
OUT = HERE / "site"
# Uygulamanın Pyodide'de ihtiyaç duyduğu hazır paketler (bağımlılıklarıyla birlikte)
ROOT_PACKAGES = ["fastapi", "pydantic", "sqlalchemy", "starlette", "anyio", "typing-extensions"]
CORE_FILES = ["pyodide.js", "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def fetch_pyodide() -> Path:
    dist = CACHE / f"pyodide-{PYODIDE_VERSION}"
    if (dist / "pyodide-lock.json").exists():
        return dist
    CACHE.mkdir(exist_ok=True)
    tar_path = CACHE / f"pyodide-{PYODIDE_VERSION}.tar.bz2"
    if not tar_path.exists():
        url = f"https://github.com/pyodide/pyodide/releases/download/{PYODIDE_VERSION}/pyodide-{PYODIDE_VERSION}.tar.bz2"
        print("Pyodide indiriliyor (~340 MB):", url)
        urllib.request.urlretrieve(url, tar_path)
    with tarfile.open(tar_path) as tar:
        lock = json.load(tar.extractfile("pyodide/pyodide-lock.json"))
        pkgs = {k.lower().replace("_", "-"): v for k, v in lock["packages"].items()}
        need, todo = set(), list(ROOT_PACKAGES)
        while todo:
            n = todo.pop().lower().replace("_", "-")
            if n not in need:
                need.add(n)
                todo += pkgs[n]["depends"]
        names = {f"pyodide/{f}" for f in CORE_FILES} | {f"pyodide/{pkgs[n]['file_name']}" for n in need}
        dist.mkdir(parents=True, exist_ok=True)
        for member in tar.getmembers():
            if member.name in names:
                (dist / Path(member.name).name).write_bytes(tar.extractfile(member).read())
    return dist


def fetch_pure_python() -> Path:
    """pyjwt ve python-multipart Pyodide'de hazır gelmez; kaynak olarak eklenir."""
    out = CACHE / "purepy"
    if (out / "jwt").exists():
        return out
    whl = CACHE / "whl"
    subprocess.check_call([sys.executable, "-m", "pip", "download", "--no-deps", "-q", "-d", str(whl), "pyjwt", "python-multipart"])
    for w in whl.glob("*.whl"):
        zipfile.ZipFile(w).extractall(out)
    return out


def main() -> None:
    dist, purepy = fetch_pyodide(), fetch_pure_python()
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "static").mkdir(parents=True)
    shutil.copytree(SRC / "frontend/css", OUT / "static/css")
    shutil.copytree(SRC / "frontend/js", OUT / "static/js")
    shutil.copytree(SRC / "frontend/img", OUT / "static/img")
    (OUT / "pyodide").mkdir()

    # Claude sayfaları .whl/.zip sunmadığı için bu dosyalar base64 olarak tek JSON'da taşınır.
    blobs = {}
    for f in sorted(dist.iterdir()):
        if f.suffix in (".whl", ".zip"):
            blobs[f.name] = base64.b64encode(f.read_bytes()).decode()
        else:
            shutil.copy(f, OUT / "pyodide" / f.name)
    (OUT / "pyodide/packages.json").write_text(json.dumps(blobs))

    files = {}
    for p in (SRC / "backend").rglob("*.py"):
        if "tests" in p.parts or "__pycache__" in p.parts:
            continue
        files["proj/" + p.relative_to(SRC).as_posix()] = p.read_text(encoding="utf-8")
    for pkg in ("jwt", "multipart", "python_multipart"):
        for p in (purepy / pkg).rglob("*"):
            if p.is_file() and p.suffix in (".py", ".typed"):
                files["site/" + p.relative_to(purepy).as_posix()] = p.read_text(encoding="utf-8")
    files["proj/backend/demo_bridge.py"] = (HERE / "demo_bridge.py").read_text(encoding="utf-8")
    (OUT / "py_src.json").write_text(json.dumps(files, ensure_ascii=False))

    html = (SRC / "frontend/index.html").read_text(encoding="utf-8")
    html = html.replace('href="/static/css/app.css"', 'href="static/css/app.css"')
    html = html.replace(
        "<title>İZED – İzmir Engelsiz Destek</title>",
        '<title>İZED – İzmir Engelsiz Destek</title>\n  <meta name="claude:search" content="İzmir Büyükşehir Belediyesi engelli '
        "hizmetleri için başvuru ve takip portalının tarayıcıda çalışan demo sürümü. Hizmet rehberi, hizmet merkezleri, "
        'vatandaş başvuruları, personel ve yönetici panelleri demo hesaplarla denenebilir.">',
    )
    html = html.replace('  <script type="module" src="/static/js/main.js"></script>', (HERE / "boot.html").read_text(encoding="utf-8"))
    (OUT / "index.html").write_text(html, encoding="utf-8")
    print(f"Hazır: {OUT}  ({len(files)} Python dosyası)")
    print("Yerelde denemek için:  python -m http.server 8765 --directory demo/site  →  http://localhost:8765")


if __name__ == "__main__":
    main()
