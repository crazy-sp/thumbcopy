"""Find free (CC0 / public-domain) photos of people. Same as: fetch_images.py PROJECT --people "query" ...

usage: python fetch_people.py PROJECT "man holding laptop" "man pointing" ... [--max 20]
Sheets in PROJECT/people/candidates/sheet_*.jpg show each candidate's number and how many faces it has.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_images

a = sys.argv[1:]
if not a or a[0] in ("-h", "--help"):
    print(__doc__); sys.exit(0)
mx = 20
if "--max" in a:
    i = a.index("--max"); mx = int(a[i + 1]); del a[i:i + 2]
qs = a[1:] or ["man holding laptop", "man holding smartphone", "man smiling portrait", "man holding tablet", "man pointing", "man confident portrait"]
fetch_images.search(os.path.abspath(a[0]), qs, mx, ["openverse", "wikimedia"], people=True)
