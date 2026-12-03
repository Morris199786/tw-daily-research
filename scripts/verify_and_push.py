import os, json, time, hashlib, re
from urllib.error import HTTPError
from pathlib import Path
from urllib.request import Request, urlopen
date=os.environ["REPORT_DATE"]
root=Path(__file__).resolve().parents[1]
expected=(root/"public"/"reports"/(date+".html")).read_bytes()
base="https://tw-daily-research.vercel.app/"
for attempt in range(12):
    try:
        for path in ("", "reports/"+date+".html"):
            req=Request(base+path+"?verify="+str(time.time()),headers={"Cache-Control":"no-cache"})
            with urlopen(req,timeout=20) as r:
                if r.read()!=expected: raise ValueError("Production content mismatch")
        break
    except Exception:
        if attempt==11: raise
        time.sleep(10)
print("Production HTML verified:",date,flush=True)
token=os.environ.get("LINE_REPORT_TOKEN")
if not token: raise SystemExit("Missing LINE_REPORT_TOKEN; report published, LINE not sent")
req=Request("https://line-pdf-upload.morris860910.workers.dev/daily-report/push",data=json.dumps({"date":date}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},method="POST")
print("LINE request: POST /daily-report/push; Bearer configured; date="+date,flush=True)
try:
    with urlopen(req,timeout=30) as response:
        print("Worker HTTP status:",response.status,flush=True)
        result=json.load(response)
except HTTPError as exc:
    print("Worker HTTP status:",exc.code,flush=True)
    for header in ("Content-Type","CF-Ray","Server"):
        print(header+": "+str(exc.headers.get(header,"")),flush=True)
    body=exc.read(8192).decode("utf-8","replace")
    # Only emit recognized diagnostic phrases; never print arbitrary response or credentials.
    patterns={"forbidden":r"forbidden","unauthorized":r"unauthorized","invalid token":r"invalid.token","invalid secret":r"invalid.secret","missing token":r"missing.token","LINE API":r"line.api","access denied":r"access.denied","Cloudflare challenge":r"challenge|just a moment","Cloudflare block":r"error 1020|error 1010|you have been blocked","invalid signature":r"invalid.signature"}
    matches=[label for label,pattern in patterns.items() if re.search(pattern,body,re.I)]
    print("Response diagnostic:",", ".join(matches) if matches else "unrecognized response; inspect Worker logs with CF-Ray",flush=True)
    print("Response format:","JSON" if body.lstrip().startswith("{") else "HTML" if body.lstrip().startswith("<") else "text",flush=True)
    raise SystemExit("LINE push rejected; production report remains published") from None
if result.get("ok") is not True: raise SystemExit("LINE delivery not confirmed")
print("Production verified; LINE accepted:",date)
