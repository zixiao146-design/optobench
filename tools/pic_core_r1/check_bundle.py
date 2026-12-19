"""回归发布包导入路径。独立进程只验旧协议装载，不读题。"""

from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frozen import ROOT, LEGACY, legacy_path, require  # noqa: E402


def main():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        src = ROOT / "integrations/pic_core_v11"
        dst = base / "integrations/pic_core_v11"
        dst.mkdir(parents=True)
        for name in ("adapter.py", "verify_public.py"):
            shutil.copyfile(src / name, dst / name)
        (base / "legacy").mkdir()
        shutil.copyfile(legacy_path(), base / "legacy" / LEGACY)
        sys.path.insert(0, str(dst))
        import verify_public

        verify_public.bootstrap(tmp)
        import adapter
        from optobench.microring import config
        from optobench.v11 import engine, core, flows, solver, judge, bank

        require(callable(adapter.invert), "inverse")
        for module in [config, engine, core, flows, solver, judge, bank]:
            require(Path(module.__file__).is_relative_to(base), "unexpected installed package")
        require(Path(config.__file__).with_name("config.json").is_file(), "public resource")
        require(core.TIME["tool"] == 2, "tool limit")
        print("原 ZIP 的 wheel、配置与公开协议导入通过")


if __name__ == "__main__":
    main()
