import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from scripts.align_duration_length import align, parse_srt
from scripts.group_sentences import build

class Tests(unittest.TestCase):
    def test_parse_srt(self):
        self.assertEqual(parse_srt("1\n00:00:01,000 --> 00:00:02,000\nسلام\n".encode()), [(1,2,"سلام")])

    def test_alignment(self):
        pairs = align([(0,2,"سلام"),(2,4,"خوبی؟")], [(0,2,"你好"),(2,4,"好吗？")])
        self.assertEqual([(p[0],p[1]) for p in pairs], [(1,1),(1,1)])

    def test_merge(self):
        pairs = align([(0,2,"abc"),(2,4,"def")], [(0,4,"甲乙")])
        self.assertEqual([(p[0],p[1]) for p in pairs], [(2,1)])

    def test_empty(self):
        self.assertEqual(align([], []), [])

    def test_grouping(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            stream=io.StringIO()
            w=csv.writer(stream,delimiter="\t")
            w.writerow(["ted_id","slug","recorded_date","published_date","start","end","fa","zh_cn"])
            w.writerow(["1","example","2017-01-01","2017-02-01","00:00:00,000","00:00:01,000","من","我"])
            w.writerow(["1","example","2017-01-01","2017-02-01","00:00:01,000","00:00:02,000","آمدم.","来了。"])
            w.writerow(["2","example2","2017-01-01","2017-02-01","00:00:00,000","00:00:01,000","سلام.","你好。"])
            with zipfile.ZipFile(root/"input.zip","w") as z:
                z.writestr("pairs_exact_timestamp.tsv",stream.getvalue())
            stats=build(root/"input.zip",root/"out")
            self.assertEqual(stats["sentence_groups"],2)
            self.assertEqual(stats["cues_consumed"],3)
            with (root/"out"/"sentence_candidates.tsv").open(encoding="utf8") as f:
                rows=list(csv.DictReader(f,delimiter="\t"))
            self.assertEqual(rows[0]["cue_count"],"2")
            self.assertEqual(rows[0]["fa"],"من آمدم.")

class TimestampTests(unittest.TestCase):
    def test_exact_match_uses_each_target_once(self):
        from scripts.match_timestamps import match
        a=[("s","e","الف"),("s","e","ب"),("s","e","ج")]
        b=[("s","e","甲"),("s","e","乙")]
        self.assertEqual(list(match(a,b)),[("s","e","الف","甲"),("s","e","ب","乙")])
