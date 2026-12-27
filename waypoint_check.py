"""Find OpenCPN waypoint GUIDs associated with multiple positions before import."""
import argparse
from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

GPX = "{http://www.topografix.com/GPX/1/1}"
GUID = "{http://www.opencpn.org}guid"


class NoDTD(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("DOCTYPE is not supported")


def points(path):
    root = ET.parse(path, parser=ET.XMLParser(target=NoDTD())).getroot()
    if root.tag != GPX+"gpx" or root.get("version") != "1.1":
        raise ValueError("Expected GPX 1.1 with its standard namespace")
    for i, point in enumerate(root.iterfind(GPX+"wpt"), 1):
        yield f"wpt[{i}]", point
    for i, route in enumerate(root.iterfind(GPX+"rte"), 1):
        for j, point in enumerate(route.iterfind(GPX+"rtept"), 1):
            yield f"rte[{i}]/rtept[{j}]", point


def scan(paths):
    groups = defaultdict(list)
    missing = []
    files = []
    for index, path in enumerate(paths, 1):
        count = 0
        try:
            for location, point in points(path):
                count += 1
                lat, lon = (point.get(k,"").strip() for k in ("lat","lon"))
                if not all(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)",v) for v in (lat,lon)):
                    raise ValueError(f"{location}: invalid decimal coordinates")
                if not (-90 <= Decimal(lat) <= 90 and -180 <= Decimal(lon) < 180):
                    raise ValueError(f"{location}: coordinates out of range")
                ids = point.findall(GPX+"extensions/"+GUID)
                if len(ids)>1 or (ids and len(ids[0])):
                    raise ValueError(f"{location}: malformed or repeated GUID element")
                key = (ids[0].text or "") if ids else ""
                item = dict(file=index, point=location, name=point.findtext(GPX+"name",""),
                            lat=lat, lon=lon)
                if not key.strip():
                    missing.append(item)
                elif key != key.strip():
                    raise ValueError(f"{location}: whitespace around GUID")
                else:
                    groups[key].append(item)
        except (ET.ParseError, ValueError) as error:
            raise ValueError(f"{path.name!r}: {error}") from error
        files.append(dict(file=index,name=path.name,points=count))
    conflicts = []
    for key, group in groups.items():
        positions = {(Decimal(v["lat"]), Decimal(v["lon"])) for v in group}
        if len(positions)>1:
            conflicts.append(dict(guid=key, positions=len(positions), occurrences=group))
    return dict(files=files, conflicts=conflicts, missing_guid=missing)


def describe(result):
    def describe_point(p):
        print(f"  [{p['file']}] {p['point']} {p['name']!r}  {p['lat']}, {p['lon']}")

    for f in result["files"]:
        print(f"[{f['file']}] {f['name']!r}: {f['points']} points")
        if not f["points"]:
            print("  UNCHECKED: no GPX waypoints or route points")
    for group in result["conflicts"]:
        print(f"CONFLICT {group['guid']!r}: {group['positions']} distinct positions")
        for point in group["occurrences"]:
            describe_point(point)
    if result["missing_guid"]:
        print("UNCHECKED: missing OpenCPN GUID")
        for point in result["missing_guid"]:
            describe_point(point)
    print(len(result["conflicts"]), "conflicting GUIDs,", len(result["missing_guid"]), "unchecked points")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+", help="GPX 1.1 exports or XML copies")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args()
    try:
        report = scan(args.files)
    except (OSError, ValueError, LookupError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        describe(report)
    return int(bool(report["conflicts"] or report["missing_guid"] or
                    any(f["points"]==0 for f in report["files"])))


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
