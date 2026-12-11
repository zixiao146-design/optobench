"""Verified byte ranges for large Zenodo objects; completed chunks survive interruption."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import time
from urllib.request import Request, urlopen

def transfer(url, target, total, chunk=32<<20, workers=6):
    folder = target.with_suffix(".chunks")
    folder.mkdir(exist_ok=True)
    def block(index):
        first=index*chunk
        last=min(total,first+chunk)-1
        path=folder/str(index)
        if path.exists() and path.stat().st_size==last-first+1:
            return path
        tmp=path.with_suffix(".part")
        for attempt in range(4):
            try:
                request=Request(url+("?optobench_range=" if "?" not in url else "&optobench_range=")+str(first),
                                headers={"Range":f"bytes={first}-{last}"})
                with urlopen(request,timeout=90) as response, tmp.open("wb") as out:
                    if response.headers.get("Content-Range")!=f"bytes {first}-{last}/{total}":
                        raise ValueError("server did not return the requested byte range")
                    shutil.copyfileobj(response,out,1<<20)
                if tmp.stat().st_size!=last-first+1:
                    raise ValueError("incomplete byte range")
                tmp.replace(path)
                return path
            except (OSError, ValueError):
                if attempt==3: raise
                time.sleep(2**attempt)
    with ThreadPoolExecutor(workers) as pool:
        paths=list(pool.map(block,range((total+chunk-1)//chunk)))
    with target.open("wb") as out:
        for path in paths:
            with path.open("rb") as f:
                shutil.copyfileobj(f,out,4<<20)
