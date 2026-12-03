"""Render structured research with the immutable 12/1 design. No stale template text."""
import json, re, sys, math, html, datetime, hashlib
from pathlib import Path
from bootstrap import main as bootstrap
ROOT=Path(__file__).resolve().parents[1]
def esc(x): return html.escape(str(x),quote=True)
def num(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x): raise ValueError("Invalid numeric data")
    return x
def fmt(x,n=2): return f"{num(x):,.{n}f}"
def signed(x,n=2): return ("+" if x>0 else "−" if x<0 else "")+fmt(abs(x),n)
def tone(x): return "up" if x>0 else "down" if x<0 else ""
def head(id,n,title,sub): return f'<section id="{id}"><div class="sectionhead"><span>{n:02d}</span><h2>{esc(title)}</h2><small>{esc(sub)}</small></div>'
def item(label,value,note="",extra=""): return f'<div class="marketitem"><small>{esc(label)}</small><strong>{value}</strong><small>{note}</small>{extra}</div>'
def chart(rows,key):
    vals=[(r["date"],num(r[key])) for r in rows if r.get(key) is not None]
    if len(vals)<2: return '<small>有效交易日不足，暫不繪圖</small>'
    maximum=max(40,math.ceil(max(v for _,v in vals)/10)*10)
    # Both series share a scale, passed via caller's common maximum.
    maximum=max(maximum,max(r.get("_max",40) for r in rows))
    ys=[64-v/maximum*56 for _,v in vals]
    points=" ".join(f"{5+310*i/(len(vals)-1):.2f},{y:.2f}" for i,y in enumerate(ys))
    lines="".join(f'<line stroke="#293647" stroke-width=".8" x1="5" x2="315" y1="{y}" y2="{y}"/>' for y in (8,22,36,50,64))
    return f'<svg aria-label="實際交易日市場廣度" role="img" viewBox="0 0 320 84">{lines}<polyline fill="none" points="{points}" stroke="#8ebadf" stroke-linejoin="round" stroke-width="2.4"/><circle cx="315" cy="{ys[-1]:.2f}" fill="#8ebadf" r="3"/><text fill="#9caabb" font-size="11" x="5" y="80">{esc(vals[0][0][5:])}</text><text fill="#9caabb" font-size="11" text-anchor="end" x="315" y="80">{esc(vals[-1][0][5:])}</text><text fill="#9caabb" font-size="9" x="5" y="7">{maximum:g}%</text><text fill="#9caabb" font-size="9" x="5" y="62">0%</text></svg>'
def futures_panel(m):
    f=m.get("futures")
    if not f: return ''
    if f.get("date")!=m["date"] or f.get("net") is None:
        return '<div class="futurespanel"><b>外資期貨 · 大台 TX</b><p class="note">當日資料尚未取得，不沿用舊數值。</p></div>'
    def change(k,label):
        v=f.get(k)
        if v is None:return f'<div><small>{label}</small><b>—</b></div>'
        desc="淨部位增加" if v>0 else "淨部位減少" if v<0 else "持平"
        return f'<div><small>{label}</small><b class="ft-{"better" if v>0 else "worse" if v<0 else "flat"}">{signed(v,0)} 口</b><small>{desc}</small></div>'
    rows=f.get("history",[])
    vals=[(r["date"],num(r["net"])) for r in rows if r.get("net") is not None]
    graph=""
    if len(vals)>=2 and len(vals)==len(rows):
        lo=min(v for _,v in vals);hi=max(v for _,v in vals);span=max(1,hi-lo)
        pts=" ".join(f"{8+304*i/(len(vals)-1):.2f},{12+44*(hi-v)/span:.2f}" for i,(_,v) in enumerate(vals))
        graph=f'<svg viewBox="0 0 320 82" role="img" aria-label="外資期貨淨部位走勢"><path d="M8 12H312 M8 34H312 M8 56H312" stroke="#293647" fill="none"/><polyline points="{pts}" fill="none" stroke="#8ebadf" stroke-width="2.2"/><text x="8" y="78" fill="#9caabb" font-size="11">{esc(vals[0][0][5:])}</text><text x="312" y="78" text-anchor="end" fill="#9caabb" font-size="11">{esc(vals[-1][0][5:])}</text></svg>'
    adj=f.get("adjustment")
    adjtext="未納入／資料不足" if adj is None else signed(adj,0)+" 分"
    return '<div class="futurespanel"><div class="fthead"><b>外資期貨 · 大台 TX</b><small>'+esc(f["date"][5:])+'</small></div><div class="ftmain"><small>未平倉淨部位</small><strong class="ft-'+("worse" if f["net"]<0 else "better" if f["net"]>0 else "flat")+'">'+signed(f["net"],0)+' 口</strong></div><div class="ftgrid">'+change("delta1","單日變化")+change("delta5","五日變化")+'</div>'+graph+'<div class="fthead"><small>FZ14 期貨分數調整</small><b>'+esc(adjtext)+'</b></div><small>多單減空單 · 不含小台及微台</small></div>'
def market(m,day):
    score=num(m["score"]); level=int(m["level"])
    if level not in range(4): raise ValueError("Invalid signal")
    color=["down","","up","up"][level]; label=["綠燈","黃燈","橘燈","紅燈"][level]
    delta="".join(f'<span class="{tone(m[k])}">{n}日 {signed(m[k],1)} 分</span>' for k,n in (("delta1",1),("delta5",5)) if m.get(k) is not None)
    risk=f'<div class="riskhero"><div><small>{esc(m["model"])} 綜合風險</small><strong class="{color}">{fmt(score,1)} <span>● {label}</span></strong><small>{esc(m["risk_note"])}</small></div><div class="riskdelta">{delta}</div><div class="riskgauge"><div class="gauge"><i></i><i></i><i></i><i></i><em style="left:{min(100,max(0,score/110*100)):.2f}%"></em></div><div class="glabels"><span>0</span><span>38</span><span>52</span><span>65</span><span>110</span></div></div><div class="riskfoot"><b class="down">{esc(m.get("signal",""))}</b><small>{esc(m.get("signal_note",""))}</small></div><details class="riskdetails"><summary>分數構成</summary><p class="note">{esc(m["components"])}</p></details></div>'
    hero='<div class="hero">'+''.join(f'<div><small>{label}</small><strong>{fmt(m[k])}</strong><span class="chg {tone(m[k+"_change"])}">{signed(m[k+"_change"])} · {signed(m[k+"_pct"])}%</span></div>' for k,label in (("index","加權指數"),("otc","櫃買指數")))+'</div>'
    rows=m.get("breadth",[]); common=max([40]+[math.ceil(num(r[k])/10)*10 for r in rows for k in ("pct20","pct60") if r.get(k) is not None])
    rows=[dict(r,_max=common) for r in rows]
    grid=item("加權近五日",f'<span class="{tone(m["index5"])}">{signed(m["index5"])}%</span>',esc(m["index5_note"]))+item("外資買賣超",f'<span class="{tone(m["foreign"])}">{signed(m["foreign"])} 億</span>',"五日累計 "+signed(m["foreign5"])+" 億")
    for k,label in (("pct20","上市櫃站上20MA"),("pct60","上市櫃站上60MA")):
        grid+=item(label,fmt(m[k])+"%",esc(m[k+"_note"]),chart(rows,k))
    grid+=item("上市櫃合計融資",fmt(m["margin"])+" 億",esc(m["margin_note"]),f'<small>{esc(m["margin_split"])}</small>')
    return head("s1",1,"台股大盤觀測",day+" 收盤")+risk+hero+'<div class="marketgrid">'+grid+'</div>'+futures_panel(m)+'<div class="analysis">'+esc(m["analysis"])+'</div></section>'
def sectors(data,benchmark,window):
    scale=max([1,abs(benchmark)]+[abs(num(r["pct"])) for r in data])*1.05
    s=head("s2",2,"近五日強勢族群 TOP 3",window)+f'<div class="label">族群報酬 · 基準線為加權 {signed(benchmark)}%</div>'
    for i,r in enumerate(data[:3],1):
        p=num(r["pct"]);s+=f'<div class="sector"><div class="sectorhead"><small>{i:02d}</small><b>{esc(r["name"])}</b><strong class="{tone(p)}">{signed(p)}%</strong></div><div class="sectorbar"><i style="width:{max(0,p/scale*100):.2f}%"></i><em style="left:{max(0,benchmark/scale*100):.2f}%"></em></div><div class="sectorfoot"><span>{esc(r.get("members",""))}</span><span>相對加權 {signed(p-benchmark)} pp</span></div></div>'
    return s+("</section>" if data else '<p class="note">當日資料尚未取得</p></section>')
def ranks(rows,kind):
    key="ratio" if kind=="ratio" else "amount"
    maximum=max([1e-9]+[num(r[key]) for r in rows])
    out=""
    for i,r in enumerate(rows[:5],1):
        val=num(r[key]); primary=signed(val)+("%" if kind=="ratio" else " 億")
        secondary=signed(r["amount"])+" 億" if kind=="ratio" else signed(r["shares"]/1000,0)+" 張"
        out+=f'<div class="compactrank"><span class="rankno">{i:02d}</span><div class="rankname"><b>{esc(r["name"])}</b><small>{esc(r["code"])}</small></div><div class="rankvalue"><b class="{tone(val)}">{primary}</b><small>{secondary}</small></div><div class="minibar"><i style="width:{max(0,val/maximum*100):.3f}%"></i></div></div>'
    return out or '<p class="note">當日資料尚未取得</p>'
def flows(d,day):
    return head("s3",3,"法人與主動式 ETF 籌碼",day)+'<div class="rankgrid"><div class="rankgroup amount"><h3>買超金額 TOP 5</h3>'+ranks(d.get("institutional",[]),"amount")+'</div><div class="rankgroup ratio"><h3>買超占市值 TOP 5</h3>'+ranks(d.get("institutional_ratio",[]),"ratio")+'</div></div><details class="method"><summary>法人統計口徑</summary><p class="note">上市櫃原始排行榜合併；ETF已包含於投信買盤，不重複加總。</p></details><div class="etfhead"><h3>主動式 ETF 增持金額 TOP 5</h3><small>'+esc(d.get("etf_coverage","更新狀態待確認"))+'</small></div><div class="rankgroup etflist"><h3></h3>'+ranks(d.get("etf",[]),"amount")+'</div><details class="method"><summary>ETF 統計口徑</summary><p class="note">當日正向持股增加股數乘以當日成交均價，不與減持互抵，非實際成交金額。</p></details></section>'
def url(u):
    if not isinstance(u,str) or not u.startswith("https://"): raise ValueError("Invalid source URL")
    return esc(u)
def story(r):
    metrics=''.join(f'<div><small>{esc(k)}</small><b>{esc(v)}</b></div>' for k,v in r.get("metrics",[])[:2])
    paragraphs=''.join(f'<p class="expanded-research"><b>{esc(k)}｜</b>{esc(v)}</p>' for k,v in r["paragraphs"])
    return f'<article class="story"><div class="storytop"><span>{esc(r["source"])}</span><a href="{url(r["url"])}">來源 ↗</a></div><h3>{esc(r["title"])}<span>{esc(r["headline"])}</span></h3><div class="metrics two">{metrics}</div>{paragraphs}</article>'
def research(id,n,title,rows,index,complete):
    entries=list(index)
    s=head(id,n,title,f"收錄 {len(entries)} 篇 · 精選 {len(rows)} 篇"+("" if complete else " · 暫選"))
    def chips(a):
        out='<div class="chips">'
        for x in a:
            key=id+"-summary-"+str(entries.index(x))
            out+=f'<button type="button" class="summarychip" aria-controls="{key}" aria-expanded="false" data-summary="{key}">{esc(x["name"])}</button>'
        out+='</div>'
        for x in a:
            key=id+"-summary-"+str(entries.index(x))
            summary=x.get("summary",[])
            if isinstance(summary,str): summary=[summary]
            out+=f'<div class="index-summary" id="{key}" hidden><h3>{esc(x["name"])}</h3>'+''.join(f'<p>{esc(v)}</p>' for v in summary)+f'<a href="{url(x["url"])}" rel="noopener" target="_blank">網站原始研究資料 ↗</a></div>'
        return out
    s+=f'<div class="companyindex"><div class="indexlabel">當日研究索引 <small>{len(entries)} 項</small></div>'+chips(entries[:8])
    if len(entries)>8:s+=f'<details><summary>展開其餘{len(entries)-8}項</summary>'+chips(entries[8:])+'</details>'
    s+='</div>'
    return s+(''.join(story(x) for x in rows[:3]) or '<p class="note">當日尚無可確認的研究內容</p>')+'</section>'
def replace_once(text,pattern,value):
    text,n=re.subn(pattern,lambda _:value,text,count=1,flags=re.S)
    if n!=1:raise ValueError("Template anchor missing: "+pattern)
    return text
def render(date):
    bootstrap()
    day=datetime.date.fromisoformat(date)
    d=json.loads((ROOT/"research"/(date+".json")).read_text(encoding="utf-8"))
    if d["date"]!=date:raise ValueError("Date mismatch")
    if not d.get("market") or d["market"].get("date")!=date:raise ValueError("Market date missing or stale")
    m=d["market"]; short=f"{day.month}/{day.day}"
    for key in ("institutional","institutional_ratio","etf","sectors","memos","brokers","financial"):
        if key not in d:raise ValueError("Missing explicit section: "+key)
    # Missing optional research is disclosed, never invented. Structured data is the sole input.
    complete=d.get("review_complete") is True
    sections=[market(m,short),sectors(d["sectors"],m["index5"],d["sector_window"]),flows(d,short)]
    financial=d["financial"]; nav=[("s1","大盤"),("s2","強勢族群"),("s3","法人籌碼")]
    if financial:
        sections.append(head("financial",4,"財報與自結",short)+''.join(story(r) for r in financial)+"</section>")
        nav.append(("financial","財報自結"))
    n=5 if financial else 4
    sections.extend([research("s4",n,"法說／訪談精選",d["memos"],d.get("memo_index",[]),complete),research("s5",n+1,"券商個股報告精選",d["brokers"],d.get("broker_index",[]),complete)])
    nav.extend([("s4","法說訪談"),("s5","券商報告")])
    t=(ROOT/"templates/2026-12-01.html").read_text(encoding="utf-8")
    t=replace_once(t,r"<title>.*?</title>",f"<title>台股每日研究日報｜{date}</title>")
    t=replace_once(t,r'<div class="muted">.*?</div>',f'<div class="muted">{date.replace("-",".")} · 盤後回顧</div>')
    t=replace_once(t,r"<nav>.*?</nav>","<nav>"+''.join(f'<a href="#{id}">{label}</a>' for id,label in nav)+"</nav>")
    t=replace_once(t,r'<div class="intro">.*?</div>',f'<div class="intro"><b>今日重點</b><p>{esc(d["intro"])}</p></div>')
    t=replace_once(t,r'<section id="s1">.*?</section>.*?<section id="s5">.*?</section>',"".join(sections))
    t=replace_once(t,r"<footer>.*?</footer>",f'<footer><small>{short} 盤後回顧</small></footer>')
    t=t.replace("</head>",'<style>.futurespanel{margin:12px 0;padding:12px 0;border-top:1px solid #293647;border-bottom:1px solid #293647}.fthead{display:flex;justify-content:space-between;align-items:center;gap:8px}.ftmain{display:grid;gap:3px;margin:9px 0}.ftmain strong{font-size:24px}.ftgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.ftgrid>div{display:grid;gap:3px}.futurespanel svg{width:100%;max-height:110px;margin:6px 0}.futurespanel small{color:#9caabb}.ft-better{color:#65bfa0}.ft-worse{color:#e88991}</style></head>',1)
    if financial:t=t.replace("</head>",'<style>#financial{--accent:var(--cyan)}</style></head>',1)
    t=t.replace("</head>",'<style>.summarychip{font:inherit;font-size:12px;line-height:1.45;color:var(--text);background:#182432;border:0;border-radius:4px;padding:3px 7px;cursor:pointer}.summarychip[aria-expanded="true"]{background:#29394b;color:var(--accent)}.index-summary{margin:9px 0;padding:12px;border-left:2px solid var(--accent);background:var(--panel);border-radius:4px;font-size:13px;line-height:1.65}.index-summary[hidden]{display:none}.index-summary h3{margin:0 0 6px;color:var(--accent)}.index-summary p{margin:7px 0}.index-summary a{color:var(--accent)}</style></head>',1)
    t=t.replace("</body>",'<script>document.addEventListener("click",function(e){var b=e.target.closest("[data-summary]");if(!b)return;var p=document.getElementById(b.dataset.summary);if(!p)return;var open=p.hidden;var group=b.closest(".companyindex");group.querySelectorAll(".index-summary").forEach(function(x){x.hidden=true});group.querySelectorAll("[data-summary]").forEach(function(x){x.setAttribute("aria-expanded","false")});p.hidden=!open;b.setAttribute("aria-expanded",String(open));});</script></body>',1)
    out=ROOT/"public"/"reports"/(date+".html");out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(t,encoding="utf-8")
    index=ROOT/"public"/"index.html"
    existing=re.search(r"<title>台股每日研究日報｜(\d{4}-\d{2}-\d{2})</title>",index.read_text(encoding="utf-8")) if index.exists() else None
    if not existing or existing.group(1)<=date:index.write_bytes(out.read_bytes())
    print("Generated",out,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=="__main__":render(sys.argv[1])
