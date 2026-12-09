import os
from pathlib import Path
from benchmarks.microring_v02.common import ROOT,encode,file_digest,json_digest,read_json,write_json
from benchmarks.microring_v02.report import csv_publish

HERE=Path(__file__).resolve().parent
STATE=Path(os.environ.get("OPTO_CONTROLS_STATE",ROOT/".optobench-evidence-controls")).resolve()
OUT=Path(os.environ.get("OPTO_CONTROLS_RESULTS",HERE/"results")).resolve()
BASE="12345d0fb312a75b77f30ed0bad2ccd4fc8aac0f"
QARMS=("Qold","Qsingle","Qextra","Qecho")
ARMS=("A","Qold","Rold","Min","Qsingle","Rsingle","Qextra","Rextra","Qecho","Recho","DualSingle","AllAlarm")
