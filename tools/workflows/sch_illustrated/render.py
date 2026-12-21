"""OVLINK A4 landscape print and self-contained HTML views."""

import json, re
from pathlib import Path
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont


def render(event, sections, logo_path, out, db):
    project = event["project"]
    for f, n in [("r", "msyh"), ("b", "msyhbd")]:
        fm.registerFont(TTFont(f, "C:/Windows/Fonts/" + n + ".ttc", subfontIndex=0))
    W, H = landscape(A4)
    c = Canvas(str(out / "report.pdf"), pagesize=(W, H))
    c.setTitle(project + " | 原理图图示评审")
    navy = "#173f66"
    teal = "#2E75B6"
    gray = "#476175"
    red = "#AF3827"
    line = "#CCDADF"
    white = "#FFFFFF"
    import base64, html

    logo = str(logo_path)
    svg = [
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>PROJECT_NAME 原理图图示评审</title>
 <style>*{box-sizing:border-box;print-color-adjust:exact}body{margin:0;background:#e6ebf1;font-family:"Microsoft YaHei",sans-serif}nav{position:sticky;top:0;z-index:5;padding:9px;background:#0f2a47;color:white;text-align:center;font-size:13px}button{margin-left:1em;background:white;color:#173f66;border:0;padding:5px 14px;cursor:pointer}select{padding:4px;max-width:36vw}svg{scroll-margin-top:55px;display:block;background:white;width:min(98vw,297mm);height:auto;margin:16px auto;box-shadow:0 10px 30px #16345122}@page{size:A4 landscape;margin:0}@media print{nav,dialog{display:none!important}svg{margin:0;box-shadow:none;width:100%;height:209.8mm;break-inside:avoid}svg+svg{break-before:page}}</style><nav>OVLINK　/　PROJECT_NAME　·　补充评审　<select aria-label="跳转章节" onchange="location.hash=this.value;this.selectedIndex=0">JUMP_OPTIONS</select><button onclick="showN()">查网表与物料</button><button onclick="window.print()">打印 / 保存 PDF</button></nav><main><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 841.89 595.276">"""
    ]

    def t(x, y, s, z=10, f="r", col=navy, lim=800):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{z}" font-weight="{700 if f == "b" else 400}" fill="{col}">{html.escape(s)}</text>'
        )
        w = fm.stringWidth(s, f, z)
        if w > lim:
            raise ValueError("文字超宽，请精简 " + s)
        c.setFont(f, z)
        c.setFillColor(col)
        c.drawString(x, H - y, s)

    def box(x, y, w, h, col):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}"/>')
        c.setFillColor(col)
        c.rect(x, H - y - h, w, h, fill=1, stroke=0)

    def l(x, y, X, Y, col=line, w=0.7):
        svg.append(
            f'<line x1="{x}" x2="{X}" y1="{y}" y2="{Y}" stroke="{col}" stroke-width="{w}"/>'
        )
        c.setStrokeColor(col)
        c.setLineWidth(w)
        c.line(x, H - y, X, H - Y)

    def picture(path, x, y, w, h):
        iw, ih = Image.open(path).size
        ratio = min(w / iw, h / ih)
        x += (w - iw * ratio) / 2
        y += (h - ih * ratio) / 2
        w = iw * ratio
        h = ih * ratio
        c.drawImage(path, x, H - y - h, w, h, mask="auto")
        svg.append(
            f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,'
            + base64.b64encode(Path(path).read_bytes()).decode()
            + '"/>'
        )

    def lines(s, z, w, f="r"):
        out = []
        buf = ""
        for word in re.findall(r"[a-zA-Z0-9_./+#Ωµ−-]+|.", s):
            if (
                buf
                and fm.stringWidth(buf + word, f, z) > w - 2
                and word not in "，。；、）。"
            ):
                out.append(buf)
                buf = ""
            buf += word
        if buf:
            out.append(buf)
        return out

    def para(x, y, s, w, z=10, maxl=4, step=14, col=navy, f="r"):
        while z >= 8.5 and len(lines(s, z, w, f)) > maxl:
            z -= 0.15
        if z < 8.5:
            raise ValueError("文字过长，请精简 " + s)
        for k, u in enumerate(lines(s, z, w, f)):
            t(x, y + k * step, u, z, f, col, w + 9)

    titles = []
    c.setAuthor("OVLINK")
    c.showOutline()

    def top(num, title, section):
        if num > 1:
            c.showPage()
            svg.append(
                '</svg><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 841.89 595.276">'
            )
        svg[-1] = svg[-1].replace("<svg xmlns=", f'<svg id="p{num}" xmlns=')
        titles.append(title)
        c.bookmarkPage(f"p{num}")
        c.addOutlineEntry(f"{num:02}  {title}", f"p{num}")
        if num > 1:
            t(619, 43, "← 返回总览", 9.4, "b", teal)
            jump(home, 607, 25, 83, 25)
        picture(logo, 708, 14, 104, 37)
        t(30, 24, "" + project + "    /    " + section, 8.7, "b", teal)
        t(30, 47, title, 18, "b", navy, 565)
        l(30, 58, 812, 58, "#d0d6e4", 3)

    def foot(
        num,
        links="",
        note="表内主 P 指原图页码。确认有直接证据，修正为部分保留，不成立有反证，待核需补资料或实测。",
    ):
        l(30, 547, 812, 547, navy, 1.2)
        t(30, 563, note, 8.4, "r", gray, 623)
        t(
            30,
            578,
            "器件资料" if links else "图纸与复核记录    /    本报告不代替实板验证",
            8.3,
            "b",
            gray,
        )
        x = 79
        for k in links:
            z = 8.5
            w = fm.stringWidth(labels[k], "b", z)
            if x + w > 646:
                raise ValueError("资料链接名称过长")
            svg.append(f'<a href="{html.escape(urls[k])}">')
            t(x, 578, labels[k], z, "b", teal)
            svg.append("</a>")
            c.linkURL(urls[k], (x, H - 582, x + w, H - 567))
            x += w + 19
        t(662, 563, "OVLINK   /   光谷互连", 9, "b")
        t(662, 578, f"主子板图示评审        {num:02} / {total:02}", 8.5, "r", gray)

    def banner(s):
        box(30, 69, 782, 30, "#fff5df")
        box(30, 69, 3, 30, "#bc7000")
        t(43, 89, s, 10.8, "b", red, 758)

    def note(y, h, s):
        t(30, y, h, 11.5, "b", teal)
        para(30, y + 19, s, 779, 10, 3, 14)

    def jump(pg, x, y, w, h):
        c.linkRect("", f"p{pg}", (x, H - y - h, x + w, H - y), relative=0, thickness=0)
        svg.append(
            f'<a href="#p{pg}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="transparent" style="cursor:pointer"/></a>'
        )

    svg[0] = svg[0].replace("PROJECT_NAME", html.escape(project))
    if not db:
        svg[0] = svg[0].replace('<button onclick="showN()">查网表与物料</button>', "")
    lev = ["", "优先排除", "功能与精度", "资料与配置", "保留原设计"]
    total = sum(len(items) + 1 for _, items in sections)
    home = 1
    for section, items in sections:
        top(
            home,
            project + "   " + section + "  /  " + str(len(items)) + " 项",
            "图示评审   /   严重程度由高到低，同级沿用复核顺序",
        )
        banner(
            event.get(
                "notice",
                "本报告依据复核记录生成，条件性风险需验证，出图完成不代表允许投板。",
            )
        )
        t(
            30,
            123,
            "P1  优先排除损伤、失控和无法工作的风险      P2  功能与精度      P3  资料与配置      P4  保留原设计",
            10.5,
            "b",
        )
        for m in range(2):
            x = 30 + 397 * m
            box(x, 140, 385, 24, navy)
            for dx, q in [(9, "页"), (38, "级别"), (81, "编号"), (137, "检查项")]:
                t(x + dx, 156, q, 9.5, "b", white)
        half = (len(items) + 1) // 2
        for i, a in enumerate(items):
            x = 30 + 397 * (i // half)
            step = min(36, 300 // half)
            y = 164 + (i % half) * step
            num = home + i + 1
            a["page"] = num
            if i % half % 2 == 0:
                box(x, y, 385, step, "#f1f5fa")
            for dx, q in [
                (9, "%02d" % num),
                (38, "P" + str(a["severity"])),
                (81, a["id"]),
                (137, a["title"]),
            ]:
                t(
                    x + dx,
                    y + step / 2 + 4,
                    q,
                    9.8,
                    "b" if dx < 137 else "r",
                    red if dx == 38 and a["severity"] == 1 else navy,
                    54 if dx == 81 else 245,
                )
            jump(num, x, y, 385, step)
        note(
            488,
            "读图方法",
            "按列从上到下阅读。图框编号对应位置说明。"
            + event.get(
                "scope",
                "标注为核查范围。Excel 中复核确认的记录不重复列入，仍按原报告跟踪。",
            ),
        )
        foot(home, [], "A4 横向打印   /   " + event["event_id"])
        for a in items:
            ident, state, title, proof, action = [
                a[k] for k in ["id", "status", "title", "evidence", "action"]
            ]
            z = a["severity"]
            num = a["page"]
            top(
                num,
                ident + "    " + title,
                section + f"    /    P{z} {lev[z]}    /    " + state,
            )
            col = red if z == 1 else navy
            pics = a["figures"]
            x = 30
            w = 463
            for j, fig in enumerate(pics):
                srcname = fig["source"]
                label = fig["caption"]
                left, b, X, Y = fig["crop"]
                u, v, U, V = fig["mark"]
                f = str(out / fig["image"])
                y = 72 + j * 236
                h = 456 if len(pics) == 1 else 220
                box(x, y, w, 24, "#e9eff5")
                box(x, y, 27, 24, col)
                t(x + 10, y + 16, str(j + 1), 11, "b", white)
                t(x + 36, y + 16, label, 10.2, "b", navy, 278)
                t(
                    x + w - 7 - fm.stringWidth(srcname, "r", 8.8),
                    y + 16,
                    srcname,
                    8.8,
                    "r",
                    gray,
                    137,
                )
                iw, ih = Image.open(f).size
                r = min((w - 10) / iw, (h - 36) / ih)
                dx = x + (w - iw * r) / 2
                dy = y + 24 + (h - 24 - ih * r) / 2
                picture(f, x + 5, y + 30, w - 10, h - 36)
                L = dx + (u - left) * iw * r / (X - left)
                R = dx + (U - left) * iw * r / (X - left)
                T = dy + (v - b) * ih * r / (Y - b)
                B = dy + (V - b) * ih * r / (Y - b)
                assert dx <= L < R <= dx + iw * r and dy <= T < B <= dy + ih * r
                for x1, y1, x2, y2 in [
                    (L, T, R, T),
                    (R, T, R, B),
                    (R, B, L, B),
                    (L, B, L, T),
                ]:
                    l(x1, y1, x2, y2, white, 2.5)
                    l(x1, y1, x2, y2, col, 1.45)
                xx = L - 16 if L > x + 18 else R + 2
                box(xx, T, 14, 15, col)
                t(xx + 4, T + 11, str(j + 1), 9, "b", white)
                l(x, y + h, x + w, y + h)
            l(506, 72, 506, 529)
            for y, heading, txt in [
                (
                    73,
                    "01    " + ("复核依据" if state != "确认" else "接线与证据"),
                    proof,
                ),
                (
                    242,
                    "02    " + ("处理意见" if state == "不成立" else "修改建议"),
                    action,
                ),
                (399, "03    验证方法", a["verify"]),
            ]:
                box(520, y, 292, 25, "#eaf0f5" if y != 242 else "#dfedf0")
                t(530, y + 17, heading, 11.7, "b", navy)
                para(
                    524,
                    y + 46,
                    txt,
                    285,
                    11.3,
                    7 if y == 73 else 6 if y == 242 else 5,
                    17.5,
                    navy,
                )
            urls = a.get("links", {})
            labels = {k: k for k in urls}
            foot(
                num,
                urls,
                "原图框选位置对应右侧说明。条件与计算项需依据实际装配和测试数据复核。",
            )
        home += len(items) + 1
    svg[0] = svg[0].replace(
        "JUMP_OPTIONS",
        "<option disabled selected>跳转章节</option>"
        + "".join(
            f'<option value="p{i}">{i:02}　{html.escape(s)}</option>'
            for i, s in enumerate(titles, 1)
        ),
    )
    c.save()
    svg.append("</svg></main>")

    svg.append(
        """<style>dialog{width:94vw;max-width:1500px;color:#173f66;border:1px solid #aac1d7;padding:20px}dialog::backdrop{background:#132e45aa}dialog table{font-size:13px;width:100%;border-collapse:collapse;overflow-wrap:anywhere}td,th{padding:6px;border:1px solid #d4dfeb;text-align:left}th{position:sticky;top:0;color:white;background:#173f66}tr:nth-child(even){background:#f1f6fb}dialog input,dialog select{padding:6px;width:12em;margin:6px}dialog button{background:#173f66;color:white;margin-left:12px}</style>
 <dialog id="dlg"><button style="float:right" onclick="dlg.close()">关闭</button><b>网表端点与物料查询</b>
 <select id="br"><option value="">全部板卡</option></select><input placeholder="位号或位号.脚号" id="ref"><input id="net" placeholder="网络名或物料关键词"><span id="num"></span>
 <p style="font-size:13px">输入 U127.17 或 U32，网络可填 GND。行号对应原网表。NC 表示未接标记，同名 NC 不代表导通。</p>
 <div style="height:62vh;overflow:auto"><table><thead><tr>"""
        + "".join(
            "<th>" + v + "</th>"
            for v in [
                "板",
                "位号",
                "脚",
                "脚名",
                "网络",
                "原始器件标识",
                "行号",
                "物料属性",
            ]
        )
        + """</tr></thead><tbody id="bodyrows"></tbody></table></div></dialog><script>const entries="""
        + json.dumps(db, ensure_ascii=False).replace("</", "<\\/")
        + """;
 function searchN(){const a=document.getElementById('ref').value.trim().toUpperCase(),b=document.getElementById('net').value.trim().toUpperCase(),f=document.getElementById('br').value;
 const hits=entries.filter(e=>(!f||e[0]===f)&&(!a||e[1].toUpperCase()===a||(e[1]+'.'+e[2]).toUpperCase()===a)&&(!b||e.join(' ').toUpperCase().includes(b)));
 document.getElementById('num').textContent=hits.length+' 条'+(hits.length>800?'，仅显示前 800 条':'');
 const body=document.getElementById('bodyrows');body.replaceChildren();for(const e of hits.slice(0,800)){let row=body.insertRow();for(let v of e)row.insertCell().textContent=v;}body.parentNode.parentNode.scrollTop=0;}
 for(const board of new Set(entries.map(e=>e[0])))document.getElementById('br').add(new Option(board,board));
 function showN(){document.getElementById('dlg').showModal();searchN()}for(let a of ['br','ref','net'])document.getElementById(a).oninput=searchN;
 </script></html>"""
    )
    (out / "report.html").write_text("".join(svg), encoding="utf8")
