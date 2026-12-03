# -*- coding: utf-8 -*-
"""Temporary audit probe: verifies imports, metadata wiring and route table."""
import sys, traceback

print("python:", sys.version.split()[0])

# 1) import every project module
mods = [
    "config.db_config", "utils.security", "utils.response", "utils.exception",
    "utils.exception_handlers", "utils.auth",
    "models.news", "models.users", "models.favorite", "models.history",
    "crud.news", "crud.users", "crud.favorite", "crud.history",
    "schemas.base", "schemas.users", "schemas.favorite", "schemas.history",
    "routers.news", "routers.users", "routers.favorite", "routers.history",
]
ok, bad = [], []
for m in mods:
    try:
        __import__(m)
        ok.append(m)
    except Exception as e:
        bad.append((m, type(e).__name__, str(e)))
print("\n[1] imported ok:", len(ok), "/", len(mods))
for m, t, e in bad:
    print("    FAIL", m, "->", t, ":", e)

# 2) metadata fragmentation check
print("\n[2] Base / metadata wiring")
bases = {}
for m in ["models.news", "models.users", "models.favorite", "models.history"]:
    mod = sys.modules[m]
    if hasattr(mod, "Base"):
        b = mod.Base
        bases.setdefault(id(b), []).append(m)
        print(f"    {m:18s} Base id={id(b)} tables={sorted(b.metadata.tables)}")

print("    distinct Base classes:", len(bases))
for i, (bid, owners) in enumerate(bases.items()):
    md = sys.modules[owners[0]].Base.metadata
    print(f"    Base#{i} owners={owners} tables={sorted(md.tables)}")

# 3) which model classes landed in which metadata
print("\n[3] model class -> metadata")
for m in ["models.news", "models.users", "models.favorite", "models.history"]:
    mod = sys.modules[m]
    for name in dir(mod):
        obj = getattr(mod, name)
        if isinstance(obj, type) and hasattr(obj, "__tablename__"):
            print(f"    {m}.{name:12s} table={obj.__tablename__:16s} metadata_id={id(obj.metadata)}")

# 4) route table
print("\n[4] routes")
from main import app
rows = []
for r in app.routes:
    methods = ",".join(sorted(getattr(r, "methods", []) or []))
    if methods:
        rows.append((methods, getattr(r, "path", "?"), getattr(r, "name", "?")))
for m, p, n in sorted(rows, key=lambda x: x[1]):
    print(f"    {m:16s} {p:34s} {n}")
print("    total routes:", len(rows))

# 5) exception handlers
print("\n[5] exception handlers registered")
for k, v in app.exception_handlers.items():
    print("   ", getattr(k, "__name__", k), "->", getattr(v, "__name__", v))
