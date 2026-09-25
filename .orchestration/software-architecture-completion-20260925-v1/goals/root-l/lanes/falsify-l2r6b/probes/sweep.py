import re, subprocess, json, sys
REPO="/Users/yusuf/Repos/video-intelligence-pipeline"
def run(*a):
    return subprocess.run(["git","-C",REPO,*a],capture_output=True,text=True).stdout
rng=sys.argv[1]
files=run("diff","--name-only",rng).split()
report={"range":rng,"files":files,"findings":[],"stats":{}}
alladd=[];alldel=[]
for f in files:
    if "/tests/" not in f and not f.startswith("tests/"):
        continue
    d=run("diff","-U0",rng,"--",f)
    added=[l[1:] for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")]
    removed=[l[1:] for l in d.splitlines() if l.startswith("-") and not l.startswith("---")]
    alladd+=added; alldel+=removed
    def tests(lines): return {re.search(r"def (test_\w+)",l).group(1) for l in lines if re.search(r"^\s*def (test_\w+)",l)}
    ta,tr=tests(added),tests(removed)
    if tr-ta: report["findings"].append({"file":f,"kind":"REMOVED_TEST_FUNCTIONS","names":sorted(tr-ta)})
    for pat,kind in [(r"pytest\.mark\.skip|@pytest\.mark\.skipif","ADDED_SKIP_MARKER"),
                     (r"xfail","ADDED_XFAIL"),
                     (r"pytest\.raises","PYTEST_RAISES_LINE_ADDED"),
                     (r"match=","RAISES_MATCH_ADDED")]:
        hits=[l.strip() for l in added if re.search(pat,l)]
        if hits: report["findings"].append({"file":f,"kind":kind,"lines":hits[:12],"count":len(hits)})
    # tolerance-ish
    tol=[l.strip() for l in added+removed if re.search(r"approx|abs=|rel=|atol|rtol|tol",l)]
    if tol: report["findings"].append({"file":f,"kind":"TOLERANCE_LINES","lines":tol[:12]})
    # removed asserts
    ra=[l.strip() for l in removed if "assert" in l]
    if ra: report["findings"].append({"file":f,"kind":"REMOVED_ASSERTIONS","lines":ra[:20],"count":len(ra)})
    # removed skip/xfail
    rs=[l.strip() for l in removed if re.search(r"skip|xfail",l)]
    if rs: report["findings"].append({"file":f,"kind":"REMOVED_SKIP_OR_XFAIL","lines":rs[:10]})
report["stats"]={"added_lines":len(alladd),"removed_lines":len(alldel),
  "added_asserts":sum(1 for l in alladd if "assert" in l),
  "removed_asserts":sum(1 for l in alldel if "assert" in l),
  "added_test_defs":len({re.search(r"def (test_\w+)",l).group(1) for l in alladd if re.search(r"def (test_\w+)",l)}),
  "removed_test_defs":len({re.search(r"def (test_\w+)",l).group(1) for l in alldel if re.search(r"def (test_\w+)",l)})}
print(json.dumps(report,indent=1))
