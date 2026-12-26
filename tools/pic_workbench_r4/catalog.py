"""只提取 R3 公开开发卡。重建时在完整仓库根运行。"""

from pathlib import Path
from pic_models.r3.io import sha, read, save, digest

src = Path("artifacts/pic_core_r3")
names = ("AdanW_MZI1", "AdanW_MZI2", "IME_die6_418")
roles = {r["id"]: r for r in read(src / "catalog/roles.json") if r["id"] in names}
out = {}
for r in read(src / "real/preflight/registry.json"):
    key = r["id"]
    if key not in names:
        continue
    assert roles[key]["role"] == r["role"] == "dev"
    path = src / f"arrays/preflight/{key}.json.gz"
    rec = read(path)
    b = rec["tracks"]["B"]
    assert rec["raw_sha256"] == r["raw_sha256"]
    for method in ["A0", "B1"]:
        card = b["runs"][method]["best"]["card"]
        out[key + "." + method] = dict(
            card=card,
            card_sha256=digest(card),
            source=r,
            url=roles[key]["url"],
            seen="R3 public dev",
            source_sha256=sha(path),
            fit=method,
            track="B",
            train_sha256=digest(b["train"]),
            n_train=len(b["train"]),
            version="pic-models/3.1.0",
        )
assert len(out) == 6
save("packages/pic_workbench/src/pic_workbench/models.json", out)
