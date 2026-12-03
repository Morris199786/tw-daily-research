"""Render research into the pinned original template; fail closed on missing data."""
import json, re, sys, hashlib
from pathlib import Path
from bootstrap import main as bootstrap
ROOT = Path(__file__).resolve().parents[1]
def render(date):
    bootstrap()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",date): raise ValueError("Invalid date")
    source = ROOT / "research" / (date+".json")
    d=json.loads(source.read_text(encoding="utf-8"))
    if d["date"]!=date: raise ValueError("Date mismatch")
    for key in ("market","sectors","institutional","etf","memos","brokers","financial"):
        if key not in d: raise ValueError("Missing "+key)
    for key,n in (("sectors",3),("institutional",5),("etf",5),("memos",3),("brokers",3)):
        if len(d[key])!=n: raise ValueError("Incomplete "+key)
    if len(d.get("institutional_ratio",[]))!=5: raise ValueError("Incomplete ratio ranking")
    if not d.get("review_complete"): raise ValueError("Research not fully reviewed")
    m=d["market"]
    if not isinstance(m.get("score"),(int,float)) or not m.get("model") or len(m.get("breadth20",[]))<6 or len(m.get("breadth60",[]))<6: raise ValueError("Incomplete market data")
    template=(ROOT/"templates/2026-12-01.html").read_text(encoding="utf-8")
    # Section HTML is produced by the research author using the pinned template's classes.
    # The original head, CSS, navigation and footer remain unchanged unless date fields require replacement.
    sections=d["sections"]
    if set(sections)!={"s1","s2","s3","s4","s5"}: raise ValueError("Missing template sections")
    for id,classes in {"s1":["riskhero","riskgauge","marketgrid","<svg"],"s2":["sectorbar"],"s3":["rankgroup","minibar","etflist"],"s4":["story","companyindex"],"s5":["story","companyindex"]}.items():
        for c in classes:
            if c not in sections[id]: raise ValueError(id+" missing "+c)
    for id,content in sections.items():
        if not content.startswith('<section id="'+id+'">') or not content.endswith("</section>"): raise ValueError("Invalid section "+id)
        template,count=re.subn(r'<section id="'+id+r'">.*?</section>',lambda _:content,template,count=1,flags=re.S)
        if count!=1: raise ValueError("Template missing "+id)
    if d["financial"]:
        f=d.get("financial_html","")
        if not f.startswith('<section id="financial">') or not f.endswith("</section>"): raise ValueError("Missing financial section")
        template=template.replace(sections["s4"],f+sections["s4"],1)
    # Update title and date, plus author-supplied header/footer literal replacements only.
    template=template.replace("2026-12-01",date)
    for old,new in d.get("header_replacements",{}).items():
        if old not in template: raise ValueError("Missing header literal "+old)
        template=template.replace(old,new,1)
    if date not in template or "FZ14" not in sections["s1"]: raise ValueError("Stale report")
    out=ROOT/"public"/"reports"/(date+".html")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(template,encoding="utf-8")
    (ROOT/"public"/"index.html").write_bytes(out.read_bytes())
    print("Generated",out,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=="__main__":
    render(sys.argv[1])
