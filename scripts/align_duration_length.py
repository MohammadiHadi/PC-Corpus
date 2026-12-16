import csv, io, json, re, sys, zipfile, math, collections
from datetime import date
from pathlib import Path

CUT=date(2019,3,20)
TIME=re.compile(r'(\d\d):(\d\d):(\d\d)[,.](\d{3})')
CUES=re.compile(r'(\d\d:\d\d:\d\d[,.]\d{3})\s*-->\s*(\d\d:\d\d:\d\d[,.]\d{3})')
TRANS=((1,1),(2,1),(1,2),(1,0),(0,1))
LAMBDA=.5
GAP_PENALTY=2.0
MERGE_PENALTY=.12
BAND=12

def sec(s):
 m=TIME.search(s)
 return (int(m[1])*3600+int(m[2])*60+int(m[3])+int(m[4])/1000) if m else 0

def parse_srt(data):
 text=data.decode('utf-8-sig',errors='replace').replace('\r\n','\n')
 blocks=re.split(r'\n\s*\n',text)
 result=[]
 for b in blocks:
  m=CUES.search(b)
  if not m: continue
  t=re.sub(r'<[^>]*>','',b[m.end():]).strip()
  t=re.sub(r'\s+',' ',t)
  if t: result.append((sec(m[1]),sec(m[2]),t))
 return result

def align(a,b):
 n,m=len(a),len(b)
 if not n or not m:return []
 # Band centered on normalized elapsed time, allowing subtitle segmentation mismatch.
 aend=max(x[1] for x in a); bend=max(x[1] for x in b)
 total_a=sum(max(1,len(x[2])) for x in a)
 total_b=sum(max(1,len(x[2])) for x in b)
 da=max(aend,1); db=max(bend,1)
 # Sparse DP: each row stores only reachable columns.
 prev2={}; prev={0:(0,None)}
 back={}
 for i in range(n+1):
  current={} if i else {0:(0,None)}
  if i:
   # j based on elapsed time at i-th cue, fallback to index ratio.
   center=int(m*a[i-1][1]/da)
  else:center=0
  lo=max(0,center-BAND);hi=min(m,center+BAND)
  if i==n:lo=min(lo,m);hi=m
  if i==0:lo=0
  for j in range(lo,hi+1):
   if i==0 and j==0:continue
   best=(float('inf'),None)
   for x,y in TRANS:
    if i<x or j<y:continue
    pi,pj=i-x,j-y
    if pi==i: old=current.get(pj)
    elif pi==i-1:old=prev.get(pj)
    else:old=prev2.get(pj)
    if old is None:continue
    if x==0 or y==0:cost=GAP_PENALTY
    else:
     aa=a[pi:i];bb=b[pj:j]
     ad=sum(max(0,z[1]-z[0]) for z in aa)/da
     bd=sum(max(0,z[1]-z[0]) for z in bb)/db
     al=sum(len(z[2]) for z in aa)/total_a
     bl=sum(len(z[2]) for z in bb)/total_b
     # Published normalized duration/length squared error, rescaled to
     # a per-cue magnitude for numerical stability. Rescaling is an assumption.
     cost=(LAMBDA*((ad-bd)*max(n,m))**2+(1-LAMBDA)*((al-bl)*max(n,m))**2)
     if x+y==3:cost+=MERGE_PENALTY
    candidate=old[0]+cost
    if candidate<best[0]:best=(candidate,(pi,pj,x,y))
   if best[1] is not None:
    current[j]=best
    back[i,j]=best[1]
  prev2,prev=prev,current
 if (n,m) not in back:return []
 i,j=n,m;result=[]
 while i or j:
  z=back.get((i,j))
  if z is None:return []
  pi,pj,x,y=z
  if x and y:
   aa=a[pi:i];bb=b[pj:j]
   result.append((x,y,aa[0][0],aa[-1][1],bb[0][0],bb[-1][1], ' '.join(v[2] for v in aa),' '.join(v[2] for v in bb)))
  i,j=pi,pj
 result.reverse()
 return result

def run(SOURCE, OUT, limit=None):
 OUT.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(SOURCE) as z:
  names=set(z.namelist())
  manifest=list(csv.DictReader(io.TextIOWrapper(z.open('PC-Corpus-v3/manifest.csv'),encoding='utf-8')))
  stats=collections.Counter(); transitions=collections.Counter(); errors=[]
  with (OUT/'pairs_gale_church.tsv').open('w',encoding='utf-8',newline='') as f, (OUT/'talk_stats.csv').open('w',encoding='utf-8',newline='') as sf:
   writer=csv.writer(f,delimiter='\t');writer.writerow(['ted_id','slug','recorded_date','published_date','fa_start_seconds','fa_end_seconds','zh_start_seconds','zh_end_seconds','transition','fa','zh_cn','method'])
   sw=csv.writer(sf);sw.writerow(['ted_id','slug','fa_cues','zh_cues','aligned_pairs','status'])
   for k,r in enumerate(manifest):
    if r.get('status')!='downloaded_pair' or r.get('in_paper_cutoff')!='True':continue
    if limit is not None and stats['talks']>=limit:break
    try:
     rec=date.fromisoformat(r['recorded_date']);pub=date.fromisoformat(r['published_date'])
     if not (rec<CUT and pub<CUT):continue
     folder=r.get('folder','').strip()
     if not folder:
      matches=[p for p in names if p.endswith('/metadata.json') and p.startswith('PC-Corpus-v3/talks/') and r['slug'] in p]
      if not matches:raise ValueError('folder missing')
      prefix=matches[0].rsplit('/',1)[0]
     else:prefix='PC-Corpus-v3/talks/'+folder.strip('/')
     if prefix+'/fa.srt' not in names or prefix+'/zh-cn.srt' not in names:raise ValueError('SRT file missing')
     a=parse_srt(z.read(prefix+'/fa.srt'));b=parse_srt(z.read(prefix+'/zh-cn.srt'))
     pairs=align(a,b)
     if not pairs:raise ValueError('no DP path')
     for x,y,as_,ae,bs,be,fa,zh in pairs:
      writer.writerow([r['ted_id'],r['slug'],rec,pub,as_,ae,bs,be,f'{x}:{y}',fa,zh,'modified_gale_church_interpretation_v1'])
      transitions[f'{x}:{y}']+=1
     sw.writerow([r['ted_id'],r['slug'],len(a),len(b),len(pairs),'ok'])
     stats['talks']+=1;stats['pairs']+=len(pairs);stats['fa_cues']+=len(a);stats['zh_cues']+=len(b)
    except Exception as e:
     stats['failed_talks']+=1
     errors.append({'slug':r.get('slug'),'error':str(e)})
    if k%300==0:print(k,dict(stats),flush=True)
  report={'source_archive':SOURCE.name,'cutoff_exclusive':str(CUT),'algorithm':'experimental duration-length dynamic programming','lambda':LAMBDA,'gap_penalty':GAP_PENALTY,'merge_penalty':MERGE_PENALTY,'band':BAND,'counts':dict(stats),'transitions':dict(transitions),'errors_first_30':errors[:30],'human_evaluation':'NOT PERFORMED','historical_subtitle_versions':'NOT VERIFIED'}
  (OUT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
  print(json.dumps(report,indent=2),flush=True)

 return report

if __name__ == "__main__":
 import argparse
 parser=argparse.ArgumentParser(description="Experimental duration-length subtitle alignment.")
 parser.add_argument("input",type=Path)
 parser.add_argument("output",type=Path)
 parser.add_argument("--limit",type=int,help="Maximum successfully processed talks")
 args=parser.parse_args()
 run(args.input,args.output,args.limit)
