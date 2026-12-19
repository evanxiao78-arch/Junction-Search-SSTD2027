"""Check the shared-six Baytown example using archived responses only.
Run python -B figures/check_baytown.py /path/to/Evidence.zip
No inference, planner execution or external GIS files are needed.
"""
from pathlib import Path
import gzip,json,sys,zipfile
D=Path(__file__).resolve().parent
KEY=['Baytown',41,2,'random']
def graph_audit(d):
    def reach(s,arcs):
        r={s}
        while True:
            n=r|{b for a,b in arcs if a in r}
            if n==r:return n
            r=n
    common=d['vis']+d['hits'][:6]
    assert d['hits'][6:8]==[[207,236],[202,203]]
    assert [203,205] in common and [205,207] in common and [203,207] not in common
    assert all(not set(d['out'])&reach(s,common) for s in d['src'])
    for t in (7,8):
        for path in d['paths'][str(t)]:
            assert path[-1]==236
            assert 236 not in reach(path[0],d['vis']+d['hits'][:t-1])
            assert all([a,b] in d['vis']+d['hits'][:t] for a,b in zip(path,path[1:]))
    assert [99,201,202,203,205,207,236] in d['paths']['8']
def audit(zpath):
    d=json.loads((D/'panels.json').read_bytes())['41']
    graph_audit(d)
    trace=json.loads((D/'baytown.json').read_bytes())
    with zipfile.ZipFile(zpath)as archive:
        def load(n):return json.loads(gzip.decompress(archive.read(n)))
        (base,)= (r[-1] for r in load('v6/own_observations.gz')if r[:4]==KEY)
        (pair,)= (r for k,r in load('joint19/independent_paths.json.gz')if k==KEY)
        (groups,)= (g for k,_,g in load('filter18/panels.gz') if k==KEY[:2])
        (filtered,)= (r['I3F']for k,r,*rest in groups if k==KEY)
    assert filtered==pair['6']['I3_d0']==base['X']
    sample={m:base[m]for m in ('X','H','T')}
    sample['I3F']=filtered
    for m,(ids,proofs,_) in sample.items():
        assert len(ids)==len({i//2 for i in ids})==12 and all(x%2==1 for x in ids)
        assert ids[:6]==base['X'][0][:6]
        assert len(dict(proofs))==len(proofs)
        out=[sum(min(maskset)<(1<<t) for _,maskset in proofs) for t in range(1,13)]
        assert out==trace['policies']['X' if m=='I3F'else m]['proofs']
        print(m,'12 hits, cumulative proofs',out)
    assert dict(filtered[1])[278]==[192]
    for t,count in [(7,5),(8,6)]:
        new=[idx for idx,sup in filtered[1] if min(sup).bit_length()==t]
        assert len(new)==count==len(d['paths'][str(t)])
        print('check',t,'new request IDs',new)
    print('PASS Baytown 41. X and I3F have identical checks and proof supports in the shared-six replay.')
if __name__=='__main__':audit(Path(sys.argv[1]))
