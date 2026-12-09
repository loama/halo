"""Independent overlap check: train user turns vs eval sets. Own code (not data/overlap.py)."""
import json, re, sys, unicodedata, difflib, collections
D="/Volumes/SSD 2TB/duo-training-scratch/"
def fold(s):
    s=unicodedata.normalize("NFKD",s.lower()); s="".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+",s))
def users(rows):  # every user turn incl. history
    out=[]
    for r in rows:
        ms=r["messages"] if "messages" in r else r.get("history",[])+[{"role":"user","content":r["user"]}]
        out+=[m["content"] for m in ms if m["role"]=="user" and isinstance(m["content"],str)]
    return out
train=[json.loads(l) for l in open(D+"ovl/train.jsonl")]
tr=collections.Counter(fold(t) for t in users(train)); tr.pop("",None)
print("train rows",len(train),"unique user turns",len(tr))
P=D+"halo-private/competition/duo-phone-tools/data/"
sets={"eval153":P+"tool_eval.jsonl","fresh1":P+"fresh-seed1.jsonl","fresh2":P+"fresh-seed2.jsonl","fresh3":P+"fresh-seed3.jsonl"}
def grams(f):
    w=f.split(); return {" ".join(w[i:i+3]) for i in range(max(1,len(w)-2))}
tg={t:grams(t) for t in tr}
for name,p in sets.items():
    ev=[json.loads(l) for l in open(p)]
    et=collections.Counter(fold(t) for t in users(ev)); et.pop("",None)
    exact=[t for t in et if t in tr]
    rep=[]
    for t in et:
        if len(t.split())<=3: continue   # bare confirmations / one-liners: exact only
        g=grams(t); best=(0,"")
        for s,sg in tg.items():
            j=len(g&sg)/len(g|sg)
            if j>best[0]: best=(j,s)
        r=difflib.SequenceMatcher(None,t,best[1]).ratio() if best[1] else 0
        rep.append((best[0],r,t,best[1]))
    n=len(rep)
    c=lambda f:sum(1 for x in rep if f(x))
    print(f"\n{name}: eval user turns {len(et)} (>3 words: {n}); EXACT {len(exact)}: {exact[:5]}")
    print(f"  near jaccard>=0.5: {c(lambda x:x[0]>=.5)}  >=0.4: {c(lambda x:x[0]>=.4)}  >=0.3: {c(lambda x:x[0]>=.3)}  difflib>=0.85 (of best-jaccard match): {c(lambda x:x[1]>=.85)}  difflib>=0.75: {c(lambda x:x[1]>=.75)}")
    for x in sorted(rep,reverse=True)[:3]: print(f"   top J={x[0]:.2f} r={x[1]:.2f}\n     E: {x[2][:110]}\n     T: {x[3][:110]}")

# ---- item level flags (an item is flagged if any of its user turns is exact (any length) or near by the thresholds above)
flag={}
for name,p in sets.items():
    ev=[json.loads(l) for l in open(p)]; ids=[]
    for it in ev:
        hit=False
        for t in users([it]):
            f=fold(t)
            if not f: continue
            if f in tr:
                if f not in {"yes please","go ahead","si","adelante","yes","vale","sure","ok","dale","venga","no","cancel that","si adelante","si hazlo","no thanks","mejor no"}: hit=True
                continue
            if len(f.split())<=3: continue
            g=grams(f)
            for s_,sg in tg.items():
                if len(g&sg)/len(g|sg)>=.5 or (len(g&sg)/len(g|sg)>=.3 and difflib.SequenceMatcher(None,f,s_).ratio()>=.85): hit=True; break
        # bare confirmations in history/turn are not a request: ignore exact hits that are <=3 words and not the only content
        if hit: ids.append(it["id"])
    flag[name]=ids
json.dump(flag,open(D+"w2/flagged_items.json","w"),indent=1)
print({k:len(v) for k,v in flag.items()})
