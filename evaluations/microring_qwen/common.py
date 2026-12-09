import os
from pathlib import Path
from benchmarks.microring_v02.common import ROOT, encode, file_digest, json_digest, read_json, write_json
from benchmarks.microring_v02.report import csv_publish

HERE=Path(__file__).resolve().parent
OUT=Path(os.environ.get("OPTO_MODEL_RESULTS", HERE/"results")).resolve()
STATE=Path(os.environ.get("OPTO_MODEL_STATE",ROOT/".optobench-model-eval")).resolve()
BASE="44bb9e5f97ab38882d2bba390046cdb5e66ea2b9"
ARMS=("A","B","C","D")
