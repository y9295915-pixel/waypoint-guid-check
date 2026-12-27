# Waypoint GUID Check

Compare OpenCPN GPX 1.1 exports before importing them. This offline Python command reports identifiers associated with different coordinates, including references inside routes. It never edits files or accesses the live navigation database.

Inspired by [OpenCPN #3190](https://github.com/OpenCPN/OpenCPN/issues/3190). OpenCPN 5.14.2 can [assign a new GUID to an imported mark](https://github.com/OpenCPN/OpenCPN/blob/Release_5.14.2/model/src/nav_object_database.cpp#L1407-L1444) or [reuse an existing route point](https://github.com/OpenCPN/OpenCPN/blob/Release_5.14.2/model/src/nav_object_database.cpp#L526-L548). This independent check shows both source positions before that decision.

## Run

Extract the ZIP and open a terminal in that directory. Python 3.11+ is sufficient. No packages, installation, network connection or OpenCPN session required.

```sh
python waypoint_check.py existing.gpx incoming.gpx
python waypoint_check.py --json existing.gpx incoming.gpx
python -B -m unittest -v
```

The fictional example deliberately returns exit code 1. The first file's waypoint and the second file's first route point share a GUID but have latitudes 0.0100 and 0.0300. The second route point lacks a GUID and cannot be compared. The similarly named standalone mark with another GUID is ignored.

Use one or more GPX exports or compatible XML copies. Source numbers follow argument order, including files with identical names. Positions such as rte[1]/rtept[7] use one-based indexing. JSON reports include file names, coordinates and marks. Keep reports private. Delete the extracted directory to uninstall.

| Exit | Meaning |
|---|---|
| 0 | All files contain points, every point has a GUID and no coordinate conflicts were found |
| 1 | Conflicts, missing IDs or files with no eligible points require review |
| 2 | Input or usage error. No partial report |

## Limits and verification

- Only top-level wpt and direct rte/rtept, with GUIDs under extensions in the http://www.opencpn.org namespace. Track samples and route IDs are excluded. IDs are case-sensitive. Repeated references at the same numeric coordinates do not trigger a conflict.
- Coordinates use exact decimal comparison. Even changes below OpenCPN's standalone import tolerance are reported. This tool does not simulate imports, validate an entire GPX file, determine which location is correct or establish navigation safety. Use trusted files that fit in memory.
- Six offline test groups cover cross-file and internal conflicts, namespace handling, repeated references, invalid input, output and read-only behavior. For an independent check, use [OpenCPN's public fixture](https://github.com/OpenCPN/OpenCPN/blob/Release_5.14.2/test/testdata/foo.gpx). The original contains 13 route points. Compare it with a separate copy after changing only the seventh route point's latitude to see one conflict. No third-party fixtures are bundled.

## 中文说明

在导入前只读检查 OpenCPN 航点。解压后在该目录用 Python 3.11 或更高版本执行上方命令。将示例文件名替换为自己的 GPX 1.1 导出文件或兼容 XML 副本。无需安装依赖，不连接导航数据库，删除目录即可卸载。

输出会列出同一标识对应的不同坐标、文件序号、航点名称和位置。示例预期发现一组冲突和一个缺少标识的航点。退出码 0 表示未发现上述异常，1 表示需复核，2 表示输入或命令有误。加 --json 可输出结构化报告。

只检查独立航点和路线航点，忽略轨迹采样点。坐标按十进制数值严格比较，微小的舍入差异也可能触发提示。报告含位置数据，请勿随意分享。程序不会判断哪个位置正确，也不用于导航安全决策。

MIT license.
