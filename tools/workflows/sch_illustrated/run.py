"""Offline consumer of schematic.review.completed/v1 events."""

import argparse, csv, hashlib, json, math, subprocess, sys, time, uuid, zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "out/sch/illustrated"
EVENT = "schematic.review.completed/v1"


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def rect(r, bounds):
    if len(r) != 4 or not all(type(n) in (int, float) and math.isfinite(n) for n in r):
        raise ValueError("无效坐标")
    x, y, X, Y = r
    if not (bounds[0] <= x < X <= bounds[2] and bounds[1] <= y < Y <= bounds[3]):
        raise ValueError(f"标注或截图越界 {r}")
    return r


def plan(data):
    if data["event"] != EVENT:
        raise ValueError("事件版本错误")
    for k in ["project", "event_id"]:
        if not isinstance(data[k], str) or not data[k].strip():
            raise ValueError(k)
    seen = set()
    groups = [[], []]
    skip = []
    for item in data["findings"]:
        ident = item["id"]
        if not ident.strip() or ident in seen:
            raise ValueError(f"重复或空编号 {ident}")
        seen.add(ident)
        origin = item["origin"]
        if origin not in ("new", "excel", "project"):
            raise ValueError(ident + " 来源错误")
        if origin == "excel" and item["status"] == "确认":
            skip.append(ident)
            continue
        for key in ("title", "status", "evidence", "action", "verify"):
            if not item.get(key, "").strip():
                raise ValueError(ident + " 缺少 " + key)
        if type(item["severity"]) != int or item["severity"] not in range(1, 5):
            raise ValueError(ident + " 严重度错误")
        if not 1 <= len(item["figures"]) <= 2:
            raise ValueError(ident + " 需要一至两幅图")
        for link in item.get("links", {}).values():
            if urlsplit(link).scheme != "https" or not urlsplit(link).hostname:
                raise ValueError(ident + " 资料地址必须是 HTTPS")
        groups[origin != "new"].append(item)
    if not any(groups):
        raise ValueError("筛选后没有保留项")
    sections = []
    for title, items in zip(("新增发现", "初审复核与项目核查"), groups):
        items.sort(key=lambda item: item["severity"])
        for i in range(0, len(items), 20):
            sections.append((title, items[i : i + 20]))
    return sections, skip


def produce(event_file, out, receipt):
    data = json.loads(event_file.read_text(encoding="utf-8-sig"))
    sections, skip = plan(data)
    from PIL import Image
    from pypdf import PdfReader
    from render import render

    receipt.update(event_id=data["event_id"], excluded=skip, inputs={})

    def asset(name):
        p = (event_file.parent / name).resolve()
        if not p.is_relative_to(event_file.parent):
            raise ValueError("输入必须位于事件目录内")
        if name not in receipt["inputs"]:
            receipt["inputs"][name] = digest(p)
        return p

    logo = asset(data["logo"])
    db = []
    pdfs = {}
    if data.get("designs"):
        from capture import prepare

        if data.get("pins"):
            raise ValueError("DSN 模式自动生成端点表，请移除 pins")
        designs = [(asset(item["file"]), item) for item in data["designs"]]
        pdfs, db = prepare(designs, out, receipt)
    elif data.get("pins"):
        with asset(data["pins"]).open(encoding="utf-8-sig", newline="") as f:
            db = list(csv.reader(f))[1:]
        if any(len(r) != 8 for r in db):
            raise ValueError("端点表必须为八列")
    figs = out / "figures"
    figs.mkdir()
    readers = {}
    locations = []
    print("[2/4] 提取原理图与校验框选位置")
    for _, items in sections:
        for item in items:
            for fig in item["figures"]:
                try:
                    src = pdfs.get(fig["file"]) or asset(fig["file"])
                    if not fig["caption"].strip() or not fig["source"].strip():
                        raise ValueError("缺图注或图页来源")
                    if src not in readers:
                        readers[src] = PdfReader(src)
                    pg = fig["page"]
                    if type(pg) != int or not 1 <= pg <= len(readers[src].pages):
                        raise ValueError("页码越界")
                    page = readers[src].pages[pg - 1]
                    w, h = float(page.mediabox.width), float(page.mediabox.height)
                    if page.rotation % 180:
                        w, h = h, w
                    if page.user_unit != 1:
                        raise ValueError("请先将 PDF 转换为标准点单位")
                    width = fig.get("width", w)
                    if not 0 < width < 1e6:
                        raise ValueError("无效图宽")
                    x, y, X, Y = rect(fig["crop"], [0, 0, width, h * width / w])
                    rect(fig["mark"], fig["crop"])
                    scale = 1800 / (X - x)
                    if (Y - y) * scale > 4000 or width * scale > 200000:
                        raise ValueError("截图过窄")
                    target = figs / f"{len(locations) + 1:03}.png"
                    cmd = [
                        "pdftoppm",
                        "-png",
                        "-singlefile",
                        "-f",
                        str(pg),
                        "-l",
                        str(pg),
                        "-r",
                        str(72 * scale * width / w),
                    ]
                    for key, v in zip(["-x", "-y", "-W", "-H"], [x, y, X - x, Y - y]):
                        cmd.extend([key, str(round(v * scale))])
                    subprocess.run(
                        cmd + [str(src), str(target.with_suffix(""))],
                        check=True,
                        timeout=80,
                    )
                    with Image.open(target) as im:
                        if min(im.size) < 70 or im.convert("L").getextrema()[0] > 245:
                            raise ValueError("截图空白或过小")
                    fig["image"] = target.relative_to(out).as_posix()
                    locations.append((item, fig))
                except Exception as e:
                    raise ValueError(f"{item['id']} 图纸处理失败 {e}") from e
    print("[3/4] 生成 A4 横向 PDF 和离线 HTML")
    render(data, sections, logo, out, db)
    pdf = PdfReader(out / "report.pdf")
    pages = sum(len(items) + 1 for _, items in sections)
    if len(pdf.pages) != pages or len(pdf.outline) != pages:
        raise ValueError("目录与页数不符")
    for p in pdf.pages:
        if (
            abs(float(p.mediabox.width) - 841.89) > 0.1
            or abs(float(p.mediabox.height) - 595.28) > 0.1
        ):
            raise ValueError("纸张规格错误")
    for _, items in sections:
        for item in items:
            if item["id"] not in pdf.pages[item["page"] - 1].extract_text():
                raise ValueError("页码错位 " + item["id"])
    print("[4/4] 核验输入与证据包")
    with (out / "locations.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        keys = [
            "id",
            "page",
            "severity",
            "origin",
            "status",
            "title",
            "evidence",
            "action",
            "verify",
        ]
        cols = ["file", "page", "source", "caption", "crop", "mark", "image"]
        writer.writerow(keys + ["figure_" + k for k in cols])
        for item, fig in locations:
            writer.writerow(
                [
                    (
                        "'" + v
                        if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                        else v
                    )
                    for v in [item[k] for k in keys] + [fig[k] for k in cols]
                ]
            )
    for name in data.get("attachments", []):
        asset(name)
    dump(out / "sources.json", receipt["inputs"])
    with zipfile.ZipFile(out / "evidence.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(event_file, "event.json")
        for p in [
            out / "locations.csv",
            out / "sources.json",
            *sorted(figs.glob("*.png")),
        ]:
            z.write(p, p.relative_to(out))
        if data.get("pins"):
            z.write(asset(data["pins"]), "all_pins.csv")
        if data.get("designs"):
            z.write(out / "all_pins.csv", "all_pins.csv")
            for f in (out / "capture").rglob("*"):
                if (
                    f.is_file()
                    and "work" not in f.relative_to(out).parts
                    and f.suffix.lower()
                    in (".dat", ".xml", ".json", ".pdf", ".md", ".csv")
                ):
                    z.write(f, f.relative_to(out))
        for i, name in enumerate(data.get("attachments", [])):
            z.write(asset(name), f"attachments/{i + 1}/{Path(name).name}")
    if digest(event_file) != receipt["sha256"] or any(
        digest(asset(n)) != v for n, v in receipt["inputs"].items()
    ):
        raise ValueError("输入在运行中变化")
    receipt.update(
        pages=pages,
        findings=pages - len(sections),
        figures=len(locations),
        artifacts={p.name: digest(p) for p in out.iterdir() if p.is_file()},
    )


def run(path, root=OUT, designs=None):
    out = root / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8])
    out.mkdir(parents=True)
    rec = dict(
        workflow="wf.sch.illustrated",
        run_id=out.name,
        verdict="FAIL",
        source=str(path.resolve()),
    )
    print("[1/4] 读取复核完成事件", out)
    try:
        if designs:
            from capture import prepare

            rec["mode"] = "prepare"
            entries = [
                (p.resolve(), dict(file=str(p.resolve()), board=p.stem))
                for p in designs
            ]
            prepare(entries, out, rec)
            rec["artifacts"] = {"all_pins.csv": digest(out / "all_pins.csv")}
        else:
            rec["sha256"] = digest(path)
            produce(path.resolve(), out, rec)
        rec["verdict"] = "PASS"
        if any(
            check["verdict"] != "PASS"
            for board in rec.get("designs", [])
            for check in board["checks"].values()
        ):
            print("WARN 设计检查存在非通过项，详见 receipt.json 的 designs 字段")
    except Exception as e:
        rec["error"] = str(e)
        print("FAIL", e, file=sys.stderr)
    finally:
        dump(out / "receipt.json", rec)
    print(rec["verdict"], out)
    return rec


def history(root):
    done = {}
    for p in sorted(
        root.glob("*/receipt.json"), key=lambda path: path.stat().st_mtime_ns
    ):
        try:
            r = json.loads(p.read_text(encoding="utf8"))
            if r["verdict"] == "PASS" and "sha256" in r:
                done[(r["source"], r["sha256"])] = (p.parent, r)
        except (OSError, KeyError, ValueError, TypeError):
            continue
    return done


def changed(base, hashes, cache):
    base = base.resolve()
    for name, expected in hashes.items():
        path = (base / name).resolve()
        if not path.is_relative_to(base) or not path.is_file():
            return name
        stat = path.stat()
        stamp = (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        if path not in cache or cache[path][0] != stamp:
            cache[path] = (stamp, digest(path))
        if cache[path][1] != expected:
            return name
    return None


def poll(folder, root, done, cache, warnings):
    for p in sorted(folder.glob("*.review.json")):
        try:
            if not p.is_file():
                continue
            path = p.resolve()
            key = (str(path), digest(path))
            if key in done:
                output, r = done[key]
                if r["verdict"] != "PASS":
                    continue
                name = changed(path.parent, r["inputs"], cache)
                if name is not None:
                    if warnings.get(key) != name:
                        print(
                            f"WARN {p.name} 输入变化或缺失 {name}，请复核图纸并更新 event_id",
                            flush=True,
                        )
                        warnings[key] = name
                    continue
                warnings.pop(key, None)
                if changed(output, r["artifacts"], cache) is None:
                    continue
            r = run(path, root)
            done[key] = (root / r["run_id"], r)
        except (OSError, KeyError, ValueError, TypeError) as exc:
            print(f"WARN {p}: {exc}", file=sys.stderr)


def watch(folder):
    if not folder.is_dir():
        raise ValueError("事件目录不存在")
    done = history(OUT)
    cache, warnings = {}, {}
    while True:
        poll(folder, OUT, done, cache, warnings)
        time.sleep(3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--event", type=Path)
    group.add_argument("--watch", type=Path)
    group.add_argument(
        "--design", type=Path, nargs="+", help="仅预检一份或多份 DSN 并导出定位材料"
    )
    args = parser.parse_args()
    if args.watch:
        watch(args.watch)
    else:
        sys.exit(
            0
            if run(args.event or args.design[0], designs=args.design)["verdict"]
            == "PASS"
            else 1
        )
