#!/usr/bin/python3
"""Собрать каталог крейтов Rust (cargo vendor) без установленного cargo.

Запуск: vendor-crates.py КАТАЛОГ КЭШ Cargo.lock [Cargo.lock ...]
Читает Cargo.lock, скачивает с crates.io недостающие архивы в КЭШ, сверяет
SHA-256 из Cargo.lock и распаковывает в КАТАЛОГ/<имя>-<версия>. Готовые
библиотеки Windows (.a, .lib, .dll) не распаковываются: в Linux они не нужны.
"""
import concurrent.futures, hashlib, io, json, os, re, shutil, sys, tarfile
import urllib.request

out, cache, locks = sys.argv[1], sys.argv[2], sys.argv[3:]
crates = {}
for lock in locks:
    for block in open(lock, encoding="utf-8").read().split("[[package]]")[1:]:
        f = dict(re.findall(r'^(\w+) = "([^"]*)"$', block, re.M))
        if "source" not in f:
            continue                       # крейт из самих исходников
        if not f["source"].startswith("registry+https://github.com/rust-lang/crates.io-index"):
            sys.exit(f"{lock}: {f['name']}: неизвестный источник {f['source']}")
        crates[(f["name"], f["version"])] = f["checksum"]

def fetch(item):
    (name, ver), want = item
    path = os.path.join(cache, f"{name}-{ver}.crate")
    if not os.path.exists(path):
        url = f"https://static.crates.io/crates/{name}/{name}-{ver}.crate"
        req = urllib.request.Request(url, headers={"User-Agent": "rpm-package-build"})
        for attempt in range(4):
            try:
                data = urllib.request.urlopen(req, timeout=60).read()
                break
            except OSError:
                if attempt == 3:
                    raise
        with open(path + ".part", "wb") as fh:
            fh.write(data)
        os.rename(path + ".part", path)
    data = open(path, "rb").read()
    if hashlib.sha256(data).hexdigest() != want:
        sys.exit(f"{path}: не сходится SHA-256")
    return name, ver, want, data

os.makedirs(cache, exist_ok=True)
shutil.rmtree(out, ignore_errors=True)
os.makedirs(out)
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    for name, ver, want, data in pool.map(fetch, sorted(crates.items())):
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            keep = [m for m in tar.getmembers() if not m.name.endswith((".a", ".lib", ".dll"))]
            tar.extractall(out, members=keep, filter="data")
        with open(os.path.join(out, f"{name}-{ver}", ".cargo-checksum.json"), "w") as fh:
            json.dump({"files": {}, "package": want}, fh)
print(f"{len(crates)} крейтов")
