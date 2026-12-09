import json,sys,collections
ex=set(json.load(open(sys.argv[1])))
for tag in ['run2full','run1']:
    ids=None
    for sub,name in [('all',None),('clean',ex)]:
        cat=collections.defaultdict(lambda:[0,0]); seeds=[]
        for s in (1,2,3):
            rows=[json.loads(l) for l in open(f'results/verify-run2/fresh4-{tag}/adapter/fresh-seed4/seed{s}/transcripts.jsonl')]
            ids=set(r['id'] for r in rows)
            rr=[r for r in rows if not name or r['id'] not in name]
            seeds.append(100*sum(r['score']['pass'] for r in rr)/len(rr))
            for r in rr: cat[r['cat']][0]+=r['score']['pass']; cat[r['cat']][1]+=1
        print(tag,sub,'n=%d'%len(rr),'seeds',[round(x,1) for x in seeds],'mean %.1f'%(sum(seeds)/3),{c:'%.1f(n%d)'%(100*a/(3*b/3*3)*1 if False else 100*a/b,b//3) for c,(a,b) in sorted(cat.items())})
    print(tag,'ids match excluded subset:',ex<=ids,len(ex),len(ids))
