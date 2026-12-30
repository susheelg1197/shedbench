"""python3 traces.py TRACE_ORDERED.json OUT_DIR: one file of response times (ms) per service"""
import json, os, sys
T = json.load(open(sys.argv[1])); O = sys.argv[2]; os.makedirs(O, exist_ok=True)
known = {"FME9Tstnuy": "T01", "VqY4vkqzu-": "T10", "VMyh749EU9": "VMy", "snPEbQbBcv": "snP"}
for i, k in enumerate(T): open(f"{O}/tr_{next((b for a, b in known.items() if a in k), f'S{i+1:02d}')}.txt", "w").write("\n".join(map(str, T[k])))
