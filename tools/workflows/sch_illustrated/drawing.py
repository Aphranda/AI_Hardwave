"""Capture XML schematic detail projection. Net connectivity comes from PST, never pixels."""

import math, collections


def project(root, target):
    def D(e):
        return e[0].attrib

    def n(e, k):
        return int(D(e).get(k, 0))

    def pt(e, k="loc"):
        return n(e, k + "X"), n(e, k + "Y")

    def props(a):
        return {D(k)["name"]: D(k)["val"] for k in a.findall("OccUserProp")}

    occ = collections.defaultdict(list)
    for a in root.iter("InstOccurrence"):
        occ[D(a)["refInstId"]].append(a)
    lib = {
        D(e)["CellName"] + ".Normal": e.find("NormalView") for e in root.iter("LibPart")
    }
    syms = {
        D(e)["name"]: e
        for e in root.find("Cache")
        if e.tag in ["GlobalSymbol", "PortSymbol", "OffPageSymbol"]
    }

    def ref(e):
        opts = occ[D(e)["dbId"]]
        return (props(opts[0]) if opts else {}).get(
            "Part Reference", D(e.find("Reference"))["name"] + D(e)["deviceDesignator"]
        )

    pages = list(root.iter("Page"))

    def wires(p):
        return {pt(w, k) for w in p.iter("WireScalar") for k in ["start", "end"]}

    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pdfmetrics.registerFont(TTFont("ch", "C:/Windows/Fonts/msyh.ttc"))
    c = Canvas(str(target), pagesize=(2600, 1850))

    def tx(p, s, z=8, col="#79152f", anchor=0, r=0):
        if not s:
            return
        c.saveState()
        c.translate(*p)
        c.scale(1, -1)
        c.rotate(r * 90)
        c.setFillColor(col)
        c.setFont("ch", z)
        c.drawString(-anchor * pdfmetrics.stringWidth(s, "ch", z), -z * 0.83, s)
        c.restoreState()

    def line(a, b):
        c.line(*a, *b)

    def glyph(e, sym, part):
        x, y = pt(e)
        rot = n(e, "rotation")
        mir = n(e, "mirror")
        b = sym.find("SymbolBBox")
        W, H = [n(b, k) for k in ["x2", "y2"]]

        def tr(i, j):
            if mir:
                i = W - i
            return [
                (x + i, y + j),
                (x + j, y + W - i),
                (x + W - i, y + H - j),
                (x + H - j, y + i),
            ][rot]

        if part:
            w, h = W, H

            def score(pair):
                nonlocal W, H
                W, H = pair
                return sum(tr(*pt(j, "hotpt")) in ws for j in e.iter("PortInstScalar"))

            W, H = max(
                [
                    (w, h),
                    (round(w / 10) * 10, round(h / 10) * 10),
                    (20, 20),
                    (10, 20),
                    (20, 10),
                ],
                key=score,
            )
        c.setStrokeColor("#172b49")
        c.setLineWidth(0.9)
        for a in sym:
            if a.tag in ["Line", "Rect", "Ellipse", "Arc"]:
                p, q = tr(n(a, "x1"), n(a, "y1")), tr(n(a, "x2"), n(a, "y2"))
                if a.tag == "Line":
                    line(p, q)
                elif a.tag == "Rect":
                    c.rect(*p, q[0] - p[0], q[1] - p[1])
                elif a.tag == "Ellipse":
                    c.ellipse(*p, *q)
                else:
                    mid = [(u + v) / 2 for u, v in zip(p, q)]

                    def ang(t):
                        i, j = tr(*pt(a, t))
                        return math.degrees(math.atan2(j - mid[1], i - mid[0]))

                    a1, a2 = ang("start"), ang("end")
                    if not mir:
                        a1, a2 = a2, a1
                    extent = (a2 - a1) % 360
                    if extent:
                        c.arc(*p, *q, a1, extent)
                    elif pt(a, "start") == pt(a, "end"):
                        c.ellipse(*p, *q)
            if a.tag == "Polygon":
                pts = [tr(n(k, "x"), n(k, "y")) for k in a.findall("PolygonPoint")]
                for u, v in zip(pts, pts[1:] + pts[:1]):
                    line(u, v)
        if part:
            nums = {
                D(j)["position"]: D(j)["number"]
                for j in phys[D(e.find("GraphicName"))["name"]].iter("PinNumber")
            }
            for a in e.iter("PortInstScalar"):
                if not n(a, "visible"):
                    continue
                p, q = tr(*pt(a, "hotpt")), tr(*pt(a, "start"))
                if p == q:
                    continue
                line(p, q)
                pin = nums.get(D(a)["position"], "")
                if p not in ws and not n(a.find("IsNoConnect"), "val"):
                    miss.append((ref(e), pin, p))
                if n(a.find("IsNoConnect"), "val"):
                    line((p[0] - 2, p[1] - 2), (p[0] + 2, p[1] + 2))
                    line((p[0] - 2, p[1] + 2), (p[0] + 2, p[1] - 2))
                if n(sym.find("IsPinNumbersVisible"), "val"):
                    tx(
                        (
                            (p[0] + q[0]) / 2 if p[0] != q[0] else q[0] + 2,
                            (p[1] + q[1]) / 2 - (8 if p[0] != q[0] else 4),
                        ),
                        pin,
                        6.6,
                        "#282635",
                        0.5 if p[0] != q[0] else 0,
                    )
                if n(sym.find("IsPinNamesVisible"), "val") and D(a)["name"] != pin:
                    if q[0] != p[0]:
                        tx(
                            (q[0] + (3 if p[0] < q[0] else -3), q[1] - 4),
                            D(a)["name"],
                            7,
                            "#172b49",
                            int(p[0] > q[0]),
                        )
                    else:
                        tx(
                            (q[0] - 4, q[1] + (3 if p[1] < q[1] else -3)),
                            D(a)["name"],
                            6,
                            "#172b49",
                            int(p[1] < q[1]),
                            1,
                        )
        displayed = set()
        for a in e:
            if not a.tag.endswith("DisplayProp"):
                continue
            key = D(a)["name"]
            if key in displayed:
                continue
            displayed.add(key)
            if key not in ["Part Reference", "Value", "Name"]:
                continue
            s = (
                ref(e)
                if key == "Part Reference"
                else D(e.find("PartValue"))["name"]
                if key == "Value"
                else D(e)["name"]
            )
            tx(
                (x + n(a, "locX"), y + n(a, "locY")),
                s,
                8 if part else 7.5,
                "#8b1831" if part else "#194d35",
                0,
                n(a, "rotation"),
            )

    phys = {D(e)["CellName"] + ".Normal": e for e in root.iter("LibPart")}
    index = []
    for i, p in enumerate(pages):
        ws = wires(p)
        miss = []
        size = p.find("PageSizeInfo")
        width, height = [
            max(minimum, math.ceil(n(size, key) * 10 / n(size, "PinToPin")))
            for minimum, key in [(2600, "width"), (1850, "height")]
        ]
        c.setPageSize((width, height))
        c.translate(0, height)
        c.scale(1, -1)
        c.setStrokeColor("#1548a7")
        c.setFillColor("#1548a7")
        c.setLineWidth(0.76)
        for w in p.iter("WireScalar"):
            line(pt(w, "start"), pt(w, "end"))
        for w in p.iter("Junction"):
            c.circle(*pt(w), 1.8, stroke=0, fill=1)
        for w in p.iter("Alias"):
            tx(
                (pt(w)[0], pt(w)[1] - 1),
                D(w)["name"],
                7.5,
                "#143879",
                0,
                n(w, "rotation"),
            )
        for key in ["PartInst", "Global", "Port", "OffPageConnector"]:
            for e in p.iter(key):
                part = key == "PartInst"
                sym = (
                    lib[D(e.find("GraphicName"))["name"]]
                    if part
                    else syms[D(e)["symbolName"]]
                )
                glyph(e, sym, part)
        index.append(
            dict(
                page=i + 1,
                name=D(p)["name"],
                width=width,
                height=height,
                unmatched_pins=miss,
            )
        )
        c.showPage()
    c.save()
    return index
