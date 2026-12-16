import csv,zipfile,re,collections,json,sys
from pathlib import Path

END_FA=re.compile(r'[.!?؟。！？][\s»”"\)\]]*$')
END_ZH=re.compile(r'[。！？!?][\s”"\)\]]*$')
def duration(s):
 try:
  a=s.replace(',','.').split(':');return int(a[0])*3600+int(a[1])*60+float(a[2])
 except:return 0
def build(src, out):
 out.mkdir(exist_ok=True,parents=True)
 stats=collections.Counter();talks=collections.defaultdict(lambda:collections.Counter());rows=[]
 def flush(group):
  if not group:return
  f=' '.join(x['fa'].strip() for x in group).strip();z=' '.join(x['zh_cn'].strip() for x in group).strip()
  if not f or not z:return
  first=group[0];last=group[-1]; n=len(group)

  ratio=len(f)/max(len(z),1)
  flags=[]
  if n>8:flags.append('long_group')
  if ratio<0.4 or ratio>7:flags.append('length_ratio_outlier')
  if not END_FA.search(f):flags.append('fa_no_terminal_punctuation')
  if not END_ZH.search(z):flags.append('zh_no_terminal_punctuation')
  if duration(last['end'])-duration(first['start'])>90:flags.append('long_duration')
  q='review' if 'long_group' in flags or 'length_ratio_outlier' in flags or 'long_duration' in flags else 'candidate'
  rows.append([first['ted_id'],first['slug'],first['recorded_date'],first['published_date'],first['start'],last['end'],n,f,z,q,';'.join(flags),'exact_time_cue_grouping_v1'])
  stats['sentence_groups']+=1;stats['cues_consumed']+=n;stats['review_groups']+=q=='review';talks[first['ted_id']]['groups']+=1
 
 def process():
  with zipfile.ZipFile(src) as z, z.open('pairs_exact_timestamp.tsv') as f:
   import io
   reader=csv.DictReader(io.TextIOWrapper(f,encoding='utf-8'),delimiter='\t')
   prev=None;group=[]
   for r in reader:
    stats['input_cues']+=1
    if prev is not None and r['ted_id']!=prev:
     flush(group);group=[]
    prev=r['ted_id'];group.append(r)
    # close when both translations exhibit sentence-final punctuation; cap at 8 cues
    if (END_FA.search(r['fa']) and END_ZH.search(r['zh_cn'])) or len(group)>=8:
     flush(group);group=[]
   flush(group)
 process()
 with (out/'sentence_candidates.tsv').open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(['ted_id','slug','recorded_date','published_date','start','end','cue_count','fa','zh_cn','review_status','flags','method']);w.writerows(rows)
 with (out/'talk_stats.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['ted_id','sentence_groups']);w.writerows((k,v['groups']) for k,v in sorted(talks.items()))
 stats['talks_with_groups']=len(talks)
 (out/'report.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
 print(stats)

 return dict(stats)

if __name__ == "__main__":
 import argparse
 parser=argparse.ArgumentParser(description="Group exact-timestamp subtitle pairs into candidate sentences.")
 parser.add_argument("input",type=Path)
 parser.add_argument("output",type=Path)
 args=parser.parse_args()
 build(args.input,args.output)
