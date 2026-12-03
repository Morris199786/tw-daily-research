import os, json, time, hashlib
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
token=os.environ.get("LINE_REPORT_TOKEN")
if not token: raise SystemExit("Missing LINE_REPORT_TOKEN; report published, LINE not sent")
req=Request("https://line-pdf-upload.morris860910.workers.dev/daily-report/push",data=json.dumps({"date":date}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},method="POST")
with urlopen(req,timeout=30) as response:
    result=json.load(response)
if result.get("ok") is not True: raise SystemExit("LINE delivery not confirmed")
print("Production verified; LINE accepted:",date)
