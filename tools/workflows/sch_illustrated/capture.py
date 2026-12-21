"""Prepare offline Capture evidence without opening original designs in Cadence."""

import csv, hashlib, json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_pins(folder, board, root):
    # Preserve the exact source-line references used in the HTML inspector.
    def lines(name):
        return (folder / name).read_text(encoding="utf8", errors="replace")

    pr = dict(re.findall(r"^ (\S+) '([^']+)':;", lines("pstxprt.dat"), re.M))
    props = {
        i.find("Defn").get("name"): {
            j.get("name"): j.get("val") for j in i.findall("PartInstUserProp/Defn")
        }
        for i in root.iter("PartInst")
    }
    data = lines("pstxnet.dat").splitlines()
    rows = []
    for i, s in enumerate(data):
        if s == "NET_NAME":
            net = data[i + 1].split("'")[1]
        if not s.startswith("NODE_NAME"):
            continue
        _, ref, pin = s.split()[:3]
        name = data[i + 2].split("'")[1]
        match = re.search(r":(INS\d+)@", data[i + 1])
        p = props.get(match[1], {}) if match else {}
        extra = " ".join(
            p.get(key) or ""
            for key in [
                "物料编码（PN）",
                "制造商编码",
                "描述",
                "Description",
                "Parameter",
                "LOAD",
            ]
        ).strip()
        rows.append([board, ref, pin, name, net, pr[ref], str(i + 1), extra])
    if not rows:
        raise ValueError("PST 未找到端点")
    return rows


def check_result(wf, rc, reports, checks):
    """Power WARN and topology FAIL both exit 4. Require the matching receipt."""
    if len(reports) != 1:
        raise RuntimeError(f"{wf} 预期一份回执，实际 {len(reports)} 份")
    result = json.loads(reports[0].read_text(encoding="utf8")).get("verdict")
    checks[wf] = dict(rc=rc, verdict=result)
    expected = {"PASS": 0}
    if wf == "sch_erc_power":
        expected["WARN"] = 4
    elif wf == "sch_erc_single":
        expected["WARN"] = 0
    if result not in expected or rc != expected[result]:
        raise RuntimeError(
            f"{wf} 检查失败或返回值不一致 ({result}, rc={rc})，参见 {reports[0]}"
        )


def prepare(designs, out, receipt):
    if not os.environ.get("CDSROOT"):
        raise ValueError("请设置 CDSROOT 指向 Cadence 安装目录")
    cds = Path(os.environ["CDSROOT"])
    tcl = cds / "tools/bin/tclsh.exe"
    cfg = cds / "tools/capture/allegro.cfg"
    if not tcl.is_file() or not cfg.is_file():
        raise FileNotFoundError("请检查 CDSROOT、tclsh 和 allegro.cfg")
    db = []
    pdfs = {}
    receipt["designs"] = []
    for i, (source, item) in enumerate(designs, 1):
        if source.suffix.lower() != ".dsn":
            raise ValueError("需要 DSN 文件")
        board = item["board"]
        if not board or board in [r["board"] for r in receipt["designs"]]:
            raise ValueError("板名缺失或重复")
        folder = out / "capture" / str(i)
        folder.mkdir(parents=True)
        fingerprint = sha(source)
        rec = dict(board=board, source=source.name, sha256=fingerprint, checks={})
        receipt["designs"].append(rec)
        if item.get("sha256", fingerprint) != fingerprint:
            raise ValueError(f"{board} DSN 版本不符，请重新复核")
        work = folder / "work"
        work.mkdir()
        design = work / "design.dsn"
        shutil.copyfile(source, design)
        if sha(design) != fingerprint:
            raise ValueError("DSN 副本指纹不一致")
        print(f"Capture {board} {source.name}", flush=True)

        def execute(name, cmd):
            with (folder / (name + ".log")).open("wb") as f:
                return subprocess.run(
                    cmd, cwd=work, stdout=f, stderr=subprocess.STDOUT, timeout=1800
                ).returncode

        if execute(
            "pst",
            [
                sys.executable,
                TOOLS / "domains/sch/dsn_export/run.py",
                "--design",
                design,
                "--cdsroot",
                cds,
                "--cfg",
                cfg,
                "--out",
                folder,
            ],
        ):
            raise RuntimeError("网表导出失败 " + str(folder / "export.log"))
        xml = folder / "capture.xml"
        if (
            execute("xml", [tcl, HERE / "export_xml.tcl", design, xml])
            or not xml.is_file()
        ):
            raise RuntimeError("XML 导出失败 " + str(folder / "xml.log"))
        if sha(source) != fingerprint or sha(design) != fingerprint:
            raise ValueError("DSN 指纹变化")
        root = ET.parse(xml).getroot()
        pins = read_pins(folder, board, root)
        rec.update(
            pins=len(pins),
            nets=len({r[4] for r in pins}),
            parts=len({r[1] for r in pins}),
        )
        db.extend(pins)
        for wf in ("sch_review_topology", "sch_erc_single", "sch_erc_power"):
            rc = execute(
                wf,
                [
                    sys.executable,
                    TOOLS / "workflows" / wf / "run.py",
                    "--netlist",
                    folder / "pstxnet.dat",
                    "--out-root",
                    folder / wf,
                ],
            )
            reports = list((folder / wf).glob("*/receipt.json"))
            check_result(wf, rc, reports, rec["checks"])
        if item.get("render", True):
            from drawing import project

            pdf = folder / "schematic.pdf"
            pages = project(root, pdf)
            (folder / "pages.json").write_text(
                json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf8"
            )
            pdfs[item["file"]] = pdf
            rec["pages"] = len(pages)
        (folder / "design.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf8"
        )
    with (out / "all_pins.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["板", "位号", "脚号", "脚名", "网络", "器件", "行号", "属性"])
        writer.writerows(db)
    return pdfs, db
