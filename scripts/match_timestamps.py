"""Match bilingual subtitle cues with identical start and end timestamps."""
import argparse
import collections
import csv
import io
import json
import re
import zipfile
from datetime import date
from pathlib import Path

CUTOFF = date(2019, 3, 20)
PATTERN = re.compile(r'(?m)^\s*\d+\s*\n(\d\d:\d\d:\d\d,\d{3})\s*-->\s*(\d\d:\d\d:\d\d,\d{3})[^\n]*\n(.*?)(?=\n\s*\n|\Z)', re.S)

def parse(text):
    return [(a, b, ' '.join(re.sub('<[^>]*>', '', t).split())) for a,b,t in PATTERN.findall(text)]

def match(a, b):
    index = collections.defaultdict(collections.deque)
    for start, end, text in b:
        if text:
            index[start, end].append(text)
    for start, end, text in a:
        if text and index[start, end]:
            yield start, end, text, index[start, end].popleft()

def run(source, output):
    output.mkdir(parents=True, exist_ok=True)
    stats, failures = [], []
    count = 0
    with zipfile.ZipFile(source) as archive:
        manifest = list(csv.DictReader(io.TextIOWrapper(archive.open('PC-Corpus-v3/manifest.csv'), encoding='utf-8')))
        selected = [r for r in manifest if r['status'] == 'downloaded_pair' and r['in_paper_cutoff'] == 'True' and date.fromisoformat(r['recorded_date']) < CUTOFF and date.fromisoformat(r['published_date']) < CUTOFF]
        with (output/'pairs_exact_timestamp.tsv').open('w',encoding='utf-8',newline='') as f:
            writer = csv.writer(f,delimiter='\t',lineterminator='\n')
            writer.writerow(['ted_id','slug','recorded_date','published_date','start','end','fa','zh_cn','alignment_method'])
            for r in selected:
                prefix = 'PC-Corpus-v3/talks/'+r['folder']+'/'
                try:
                    a = parse(archive.read(prefix+'fa.srt').decode('utf-8-sig'))
                    b = parse(archive.read(prefix+'zh-cn.srt').decode('utf-8-sig'))
                    n = 0
                    for start,end,fa,zh in match(a,b):
                        writer.writerow([r['ted_id'],r['slug'],r['recorded_date'],r['published_date'],start,end,fa,zh,'exact_timestamp_1to1'])
                        n += 1
                    count += n
                    stats.append([r['ted_id'],r['slug'],len(a),len(b),n])
                except (KeyError, UnicodeError) as e:
                    failures.append({'slug':r['slug'],'error':str(e)})
        with (output/'talk_stats.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f);w.writerow(['ted_id','slug','fa_cues','zh_cues','exact_pairs']);w.writerows(stats)
        with (output/'historical_manifest.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=manifest[0].keys());w.writeheader();w.writerows(selected)
    report={'historical_talks':len(selected),'exact_timestamp_cue_pairs':count,'failed_talks':failures}
    (output/'processing_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    print(run(args.input,args.output))
