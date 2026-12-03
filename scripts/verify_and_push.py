import os, json, time, hashlib, re, subprocess, tempfile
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
if not re.fullmatch(r"[\x21-\x7e]+",token):
    raise SystemExit("LINE_REPORT_TOKEN contains whitespace or invalid characters")
print("LINE request: curl POST /daily-report/push; date="+date,flush=True)
with tempfile.TemporaryDirectory() as tmp:
    headers=Path(tmp)/"request-headers"
    headers.write_text("Authorization: Bearer "+token+"\nContent-Type: application/json\n",encoding="utf-8")
    headers.chmod(0o600)
    bodyfile=Path(tmp)/"response"
    headerfile=Path(tmp)/"response-headers"
    proc=subprocess.run(["curl","--silent","--show-error","--max-time","40","--request","POST","--header","@"+str(headers),"--data",json.dumps({"date":date},separators=(",",":")),"--dump-header",str(headerfile),"--output",str(bodyfile),"--write-out","%{http_code}","https://line-pdf-upload.morris860910.workers.dev/daily-report/push"],capture_output=True,text=True)
    print("curl exit code:",proc.returncode,flush=True)
    if proc.returncode: raise SystemExit("curl transport failed; production report remains published")
    status=int(proc.stdout.strip())
    print("Worker HTTP status:",status,flush=True)
    for line in headerfile.read_text(errors="replace").splitlines():
        if line.partition(":")[0].lower() in ("content-type","cf-ray","server"):
            print(line,flush=True)
    body=bodyfile.read_bytes()[:8192].decode("utf-8","replace")
    try: result=json.loads(body)
    except ValueError: result={}
    if not isinstance(result,dict):result={}
    safe_errors={"unauthorized","push_not_configured","invalid_json","invalid_date","method_not_allowed","report_unavailable","report_mismatch","report_fetch_failed","report_read_failed","line_token_invalid_format","line_redirect_blocked","line_push_failed","line_connection_failed","report_redirect_missing","report_redirect_blocked","report_redirect_limit"}
    if result.get("error") in safe_errors:print("Worker error:",result["error"],flush=True)
    for key in ("reportStatus","lineStatus"):
        if type(result.get(key)) is int:print(key+":",result[key],flush=True)
    # For non-JSON responses, report known error markers without exposing raw content.
    if not result:
        print("Response format:","HTML" if body.lstrip().startswith("<") else "text",flush=True)
        for pattern in ("error 1010","error 1020","error 1015","error 1006","error 1009","error 1101","forbidden","access denied","unauthorized","blocked","challenge"):
            if pattern in body.lower():print("Response marker:",pattern,flush=True)
    if status!=200 or result.get("ok") is not True:
        raise SystemExit("LINE delivery not confirmed; production report remains published")
    print("Production verified; LINE accepted:",date,"duplicate:",result.get("duplicate") is True,flush=True)
