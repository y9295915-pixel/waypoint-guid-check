import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from waypoint_check import scan

ROOT = Path(__file__).resolve().parent
BASE = ROOT/"existing.gpx"
NEW = ROOT/"incoming.gpx"
SOURCE = BASE.read_text(encoding="utf8")


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"航点.xml"

    def write(self, raw):
        self.path.write_text(raw,encoding="utf8")
        return self.path

    def test_cross_file(self):
        r = scan([BASE,NEW])
        self.assertEqual([f["points"] for f in r["files"]],[1,3])
        self.assertEqual(len(r["conflicts"]),1)
        c = r["conflicts"][0]
        self.assertEqual(c["positions"],2)
        self.assertEqual([(p["file"],p["point"],p["lat"]) for p in c["occurrences"]],
                         [(1,"wpt[1]","0.0100"),(2,"rte[1]/rtept[1]","0.0300")])
        self.assertEqual([p["name"] for p in r["missing_guid"]],["Unknown ID"])

    def test_repeated_reference_and_prefix(self):
        raw = SOURCE.replace("opencpn:","oc:").replace("xmlns:opencpn","xmlns:oc")
        raw = raw.replace("0.0100","0.01").replace("Example A","新名字")
        r = scan([BASE,self.write(raw),self.path])
        self.assertFalse(r["conflicts"] or r["missing_guid"])

    def test_same_file(self):
        point = SOURCE[SOURCE.index("<wpt"):SOURCE.index("</wpt>")+6]
        raw = SOURCE.replace("</gpx>",point+point.replace("0.0200","0.020000001")+"</gpx>")
        c = scan([self.write(raw)])["conflicts"][0]
        self.assertEqual((c["positions"],len(c["occurrences"])),(2,3))

    def test_other_namespace_and_case(self):
        foreign = SOURCE.replace("www.opencpn.org","example.org")
        self.assertEqual(len(scan([self.write(foreign)])["missing_guid"]),1)
        a = self.write(SOURCE.replace("11111111","AAAAAAAA"))
        b = a.with_name("case.gpx")
        b.write_text(a.read_text(encoding="utf8").replace("AAAAAAAA","aaaaaaaa").replace("0.01","0.08"))
        self.assertFalse(scan([a,b])["conflicts"])

    def test_invalid(self):
        for value in ["NaN","1e3","91","", "inf"]:
            with self.assertRaises(ValueError):
                scan([self.write(SOURCE.replace("0.0100",value))])
        for raw in ["<gpx",SOURCE.replace('version="1.1"','version="1.0"'),
                    SOURCE.replace("<gpx ","<!DOCTYPE gpx><gpx "),
                    SOURCE.replace("</extensions>","<opencpn:guid>x</opencpn:guid></extensions>"),
                    SOURCE.replace("0.0200","180")]:
            with self.assertRaises(ValueError):
                scan([self.write(raw)])

    def test_cli(self):
        def run(code,*paths):
            result = subprocess.run([sys.executable,ROOT/"waypoint_check.py","--json",*paths],
                                    capture_output=True)
            self.assertEqual(result.returncode,code,result.stderr)
            return result.stdout
        before = [p.read_bytes() for p in (BASE,NEW)]
        self.assertEqual(json.loads(run(1,BASE,NEW)),scan([BASE,NEW]))
        self.assertEqual(before,[p.read_bytes() for p in (BASE,NEW)])
        run(0,BASE)
        run(1,self.write(SOURCE.split("<wpt")[0]+"<trk><trkseg/></trk></gpx>"))
        self.assertEqual(run(2,BASE,self.write("<invalid>")),b"")


if __name__ == "__main__":
    unittest.main()
