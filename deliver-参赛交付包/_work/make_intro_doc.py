# -*- coding: utf-8 -*-
"""
生成《作品介绍文档》docx —— 严格对齐赛题「6. 作品介绍文档」七条要求

(1) 描述项目详情及使用方式
(2) 描述项目的亮点
(3) AI 测试技术落地使用情况概述
(4) 描述项目中涉及的关键技术
(5) 项目相关的图片/照片
(6) 项目之前是否发表过或获奖，请说明
(7) 若项目是在其他项目基础上优化，请说明优化部分

所有数字均来自本机实测（测试脚本实跑 / git rev-list / 文件行数），不编造。
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = r"{{REPO}}"
IMG = os.path.join(BASE, "deliver-参赛交付包", "作品介绍文档-附图")
OUT = os.path.join(BASE, "deliver-参赛交付包", "匿名作者_作品介绍文档.docx")

UID = "已隐去"
NAME = "匿名作者"

DARK = RGBColor(0x1A, 0x1A, 0x1A)
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
MUTED = RGBColor(0x59, 0x59, 0x59)


def set_cn(run, font="微软雅黑", size=10.5, bold=False, color=DARK):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)


def para(doc, text="", size=10.5, bold=False, color=DARK, align=None,
         space_before=0, space_after=4, indent=0, line=1.38, font="微软雅黑"):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Cm(indent)
    if text:
        r = p.add_run(text)
        set_cn(r, font, size, bold, color)
    return p


def h1(doc, text):
    p = doc.add_paragraph()
    # 一级标题自带「段前分页」：既能每节新起一页，又不会像手动分页符那样在页满时多插空白页
    p.paragraph_format.page_break_before = True
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    set_cn(r, "微软雅黑", 15, True, ACCENT)
    # 底部细线
    pPr = p._element.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), "1F4E79")
    pbdr.append(bottom)
    pPr.append(pbdr)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    # 标题不与正文分家：段落属性设为「与下段同页」
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_cn(r, "微软雅黑", 11.5, True, DARK)
    return p


def body(doc, text, indent=0.74):
    return para(doc, text, size=10.5, indent=indent, space_after=4)


def bullet(doc, text, size=10.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.9)
    pf.first_line_indent = Cm(-0.45)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.5
    r = p.add_run("· ")
    set_cn(r, "微软雅黑", size, True, ACCENT)
    r2 = p.add_run(text)
    set_cn(r2, "微软雅黑", size)
    return p


def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    # 表头跨页重复 + 行内不断页
    trPr = t.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    cantSplit = OxmlElement("w:cantSplit")
    trPr.append(cantSplit)
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        set_cn(r, "微软雅黑", 9.5, True, RGBColor(0xFF, 0xFF, 0xFF))
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "1F4E79")
        hdr[i]._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        tr = t.add_row()
        trPr2 = tr._tr.get_or_add_trPr()
        trPr2.append(OxmlElement("w:cantSplit"))
        cells = tr.cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.25
            r = p.add_run(str(v))
            set_cn(r, "微软雅黑", 9.5)
    if widths:
        # 关闭自动调整 + 固定布局，否则 Word 会按内容重新分配列宽，白名单宽度形同虚设
        t.autofit = False
        tblPr = t._tbl.tblPr
        for tag in ("w:tblLayout", "w:tblW"):
            for e in tblPr.findall(qn(tag)):
                tblPr.remove(e)
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        tblW = OxmlElement("w:tblW")
        tblW.set(qn("w:w"), str(int(sum(widths) / 2.54 * 1440)))
        tblW.set(qn("w:type"), "dxa")
        tblPr.append(tblW)
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def add_img(doc, fname, caption, width=13.0, new_page=False):
    p = os.path.join(IMG, fname)
    if not os.path.exists(p):
        para(doc, "〔缺图：%s〕" % fname, color=RGBColor(0xC0, 0, 0))
        return
    doc.add_picture(p, width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.space_before = Pt(6)
    if new_page:
        # 用段前分页代替手动分页符，避免页满时多出空白页
        doc.paragraphs[-1].paragraph_format.page_break_before = True
    para(doc, caption, size=9, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)


# ============ 文档开始 ============
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.2)

style = doc.styles["Normal"]
style.font.name = "微软雅黑"
style.font.size = Pt(10.5)
style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

# 封面标题
para(doc, "作品介绍文档", size=24, bold=True, color=ACCENT,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_before=40, space_after=6)
para(doc, "反向传播可视化实验室", size=17, bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para(doc, "Backpropagation Visual Lab", size=11, color=MUTED,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=26)

add_table(doc,
          ["项目", "内容"],
          [["作品名称", "反向传播可视化实验室（单文件网页教学工具）"],
           ["参赛方向", "方向五 · AI 教育/教学辅助应用"],
           ["参赛者", "%s（UID：%s）" % (NAME, UID)],
           ["作品形态", "单文件 HTML，零依赖、零构建、离线可运行"],
           ["代码规模", "index.html 共 1432 行；另有 7 个自动化测试脚本"],
           ["技术栈", "原生 JavaScript（ES6+）、Canvas 2D、Web 标准 DOM API"],
           ["测试规模", "四组自动化测试合计 350 项 + 梯度数值校验 631 项，全部 0 失败"],
           ["代码仓库", "Gitee（公开仓库，无需登录即可克隆）\n"
                        "https://gitee.com/dev-3hesx/chuanzhi-cup\n"
                        "git clone https://gitee.com/dev-3hesx/chuanzhi-cup.git"],
           ["演示视频", "7 分 35 秒，1920×1080，含 AI 协同过程复现\n"
                        "哔哩哔哩：https://www.bilibili.com/video/BV1W8Wb6UEhh/\n"
                        "短链：https://b23.tv/V9pSM3O"]],
          widths=[3.4, 12.2])

para(doc, "", space_after=10)
para(doc, "本文档共七节，与赛题「6. 作品介绍文档」的（1）—（7）条要求一一对应。",
     size=10, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
para(doc, "文中所有数字均来自本机实际运行与仓库实测，可逐项复核。",
     size=10, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER)


# ---------- 一 ----------
h1(doc, "一、项目详情及使用方式")

h2(doc, "1.1 这个项目是什么")
body(doc, "「反向传播可视化实验室」是一个用于讲授神经网络反向传播的网页教学工具。它把课本上只有一行公式的链式法则，"
          "拆成可以逐帧观看、可以逐条对账的画面：误差从输出层怎么一路倒流回输入层，最终怎样变成每一条连线上权重的改变量。")
body(doc, "项目是一个 HTML 文件，双击即可打开，不联网、不装任何环境、不需要构建。这不是技术上的偷懒，"
          "而是针对评审场景的刻意选择——任何安装步骤都是演示当天的风险。")

h2(doc, "1.2 要解决的问题")
body(doc, "在机器学习课程里，反向传播是公认的难点。学生能背出「链式法则」，却答不出三个具体问题：")
bullet(doc, "这一层的误差，具体是从哪几条路径传回来的？")
bullet(doc, "屏幕上这个梯度的数，是在哪一步、用哪一份参数算出来的？")
bullet(doc, "把学习率调大，为什么会先变快、后来反而崩掉？")
body(doc, "课本的公式没有回答这些问题，静态示意图也没有——因为它们都不含真实数值。本项目坚持一个原则："
          "画面上出现的每一个数字，都来自浏览器内真实跑的一次前向/反向传播，可被独立复算验证。")

h2(doc, "1.3 两种使用模式")

h2(doc, "　自由实验模式")
body(doc, "面向「想拖动、想试」的使用者。选数据集 → 点播放 → 拖学习率 → 点任意一条连线看它的数值。"
          "可调项包括数据集（XOR 异或 / 同心圆 / 双螺旋）、隐藏层结构（5 种，如 2→8→8→1）、"
          "激活函数（tanh / ReLU / Sigmoid）、学习率（0.01 – 3）、训练速度（5 档）。")

h2(doc, "　教学模式")
body(doc, "面向课堂教学。五幕递进流程，每一幕都设「知识点检查点」，答对才能进入下一幕：")
add_table(doc,
          ["幕", "主题", "解决什么"],
          [["第 1 幕", "神经网络为什么会预测错误", "建立「预测偏差 → 损失」的直观"],
           ["第 2 幕", "误差从哪里来", "损失对输出层的作用"],
           ["第 3 幕", "误差怎么往回传", "逐层链式法则的可视化"],
           ["第 4 幕", "一个权重该改多少", "梯度 → 参数更新"],
           ["第 5 幕", "让训练真的转起来", "多轮迭代收敛与失稳"]],
          widths=[2.0, 5.2, 8.4])
body(doc, "教学模式下方是六张「如果…会怎样」交互实验卡：先让学生预测结果，再点运行，用真实训练数据检验猜想。"
          "六张卡分别覆盖：学习率过大、隐藏层神经元过少、激活函数换成 ReLU、训练样本太少、数据集换成双螺旋、去掉所有偏置。")

h2(doc, "1.4 使用方式（30 秒上手）")
bullet(doc, "双击 index.html，浏览器直接打开，默认就在自由实验模式。")
bullet(doc, "选数据集 → 点「播放」→ 拖学习率滑块 → 点任意连线查看该权重的数值链路。")
bullet(doc, "点右上角「教学模式」进入五幕流程，按提示操作，答完检查点进入下一幕。")
bullet(doc, "在实验卡区域选一个猜想 → 点「运行实验」→ 对比你的预测与真实结果。")

h2(doc, "1.5 项目规模（实测）")
add_table(doc,
          ["项目", "实测值", "来源"],
          [["index.html", "1432 行，单文件", "wc -l"],
           ["自动化测试脚本", "7 个（冒烟 / 回归 / 预设 / 教学 / 浏览器 / 一致性 / 梯度校验）", "_*.js"],
           ["四组主测试通过项", "350 项（79 + 39 + 166 + 66），0 失败", "2026 年实跑"],
           ["梯度数值校验", "631 项，最大绝对误差 3.780813e-11", "_gradcheck.js 实跑"],
           ["Git 提交", "43 个（逐功能推进，非一次性提交）", "git rev-list --count HEAD"]],
          widths=[2.9, 7.0, 5.7])


# ---------- 二 ----------
h1(doc, "二、项目的亮点")

body(doc, "六条亮点，每条都给可验证的判据，而不是形容词。")

h2(doc, "亮点 1：数值可核验——画面上每一个数字都能被独立复算")
body(doc, "页面上任意一个梯度值，都可以用有限差分从外部独立验算。项目自带 _gradcheck.js，"
          "覆盖 2 种激活函数 × 3 个数据集共 6 组配置，每组 105 个参数逐一做中心差分对比，"
          "合计 630 项，另加 1 项输出层 δ 核验，共 631 项检查全部通过，最大绝对误差 3.78×10⁻¹¹。"
          "换句话说：这不是「看起来像对的动画」，而是「可以被第三方复算的数」。")

h2(doc, "亮点 2：边级数值链路——把链式法则落到单条权重上")
body(doc, "常见演示只给「层」级别的梯度热力图。本项目更进一步：点任意一条连线，面板会展开这条边的完整乘式链路，"
          "逐项列出该边上游的每个因子及其数值，让你亲眼看到 ∂L/∂w 是怎样由若干个数连乘得来的。"
          "这是把「链式法则」从符号变成算术。")

h2(doc, "亮点 3：时间语义显式化——明确回答「这是哪一时刻的数」")
body(doc, "反向传播最容易讲错的一点，是「用哪一份参数算梯度」。项目把这一点显式化：每一步更新后，"
          "面板会明确标出梯度是在「更新前参数」上计算的，并给出与新参数的关系。"
          "这个细节连很多教材插图都含糊带过，而它恰恰是学生出错的高频点。")

h2(doc, "亮点 4：剧本式教学模式——从「能看」到「能学会」")
body(doc, "教学模式不是把功能按钮重新排列，而是按教学法组织成五幕递进剧本，每幕设检查点，答对才放行。"
          "配套六张「先预测、再验证」的实验卡，把「如果……会怎样」的直觉变成可检验的假设。"
          "教学流程本身由 166 项自动化测试守住，改动代码不会悄悄破坏教学逻辑。")

h2(doc, "亮点 5：单文件零依赖——可复现性做到极致")
body(doc, "1432 行放一个文件里，没有 npm install、没有构建产物、没有 CDN。评审拿到就是双击打开。"
          "这在工程上看似朴素，但对「可复现性」这一评分维度（25%）是最直接的保障："
          "复现成本为零，就不可能因为环境问题跑不起来。")

h2(doc, "亮点 6：诚实边界——明确写出「哪些不是创新」")
body(doc, "页面与文档都标注了已知局限：只支持二分类、只做全批量梯度下降、没有 Momentum / Adam、"
          "不支持多分类与卷积。把边界说清楚，反而让真正的创新点更可信。")


# ---------- 三 ----------
h1(doc, "三、AI 测试技术落地使用情况概述")

body(doc, "本项目在测试环节大量使用 AI 辅助，但坚持一条底线：AI 可以帮我想「该测什么」和「怎么测」，"
          "但测试结论必须由机器真跑出来，不接受「AI 说通过」。下面分四层说明落地情况。")

h2(doc, "3.1 分层测试体系（全部自动化，可一键复跑）")
add_table(doc,
          ["层级", "脚本", "覆盖内容", "规模", "结果"],
          [["冒烟", "_smoke_test.js", "数学层基本正确性", "7 组", "全过"],
           ["回归", "_regression_test.js", "A1/A2/C1/C2 等历史缺陷复现", "79 项", "0 失败"],
           ["预设", "_preset_test.js", "演示预设多种子成功率", "39 项", "0 失败"],
           ["教学", "_teach_test.js", "五幕流程 / 检查点 / 公式一致性", "166 项", "0 失败"],
           ["浏览器", "_browser_test.js", "真实 Edge 打开，端到端验收", "66 项", "0 失败"],
           ["一致性", "_consistency_test.js", "面板数值与模型状态对账", "—", "全过"],
           ["数值", "_gradcheck.js", "6 组 × 105 参数中心差分校验", "631 项", "误差 3.78e-11"]],
          widths=[1.7, 4.5, 5.6, 1.7, 2.1])

body(doc, "本机实测耗时（Node 22.22.2 / Windows）：冒烟 5.7 秒、回归 0.3 秒、预设 170.1 秒、"
          "教学 5.9 秒、浏览器 15.3 秒、梯度校验 0.2 秒。四组主测试 350 项合计约 3 分 12 秒，"
          "其中预设测试因含多种子真实训练占了大头；这一点如实写出来，不把「能高频跑」说成全部都是秒级。")

h2(doc, "3.2 AI 在测试中的四种具体用法")

h2(doc, "　用法一：让 AI 从「需求」反推「该测什么」")
body(doc, "我先描述功能意图，AI 列出边界条件与易错分支，再由我筛掉不现实的、补上它漏掉的。"
          "例如「学习率为零时梯度是否被正确视为 0」这一条，就是 AI 提出、我判断值得测，"
          "最终写成 _gradcheck.js 的检查项——事后证明它抓到了一个真实的语义隐患。")

h2(doc, "　用法二：让 AI 写最小复现，我去验证它是否真能复现")
body(doc, "遇到 Bug 时，我让 AI 先产出一个能稳定复现的最小脚本，然后自己跑一遍确认失败、修完再跑一遍确认通过。"
          "AI 给的复现脚本如果不失败，说明它没抓到根因，直接退回。这一条挡掉过好几次「看起来对症、其实没打到点上」的修改。")

h2(doc, "　用法三：交叉验证——用两种独立方法算同一个数")
body(doc, "这是本项目最看重的一条。反向传播的实现正确性不能靠「看起来像」，"
          "所以用有限差分（数值法）独立算一遍梯度，与手写反向传播（解析法）对比。"
          "631 项检查的最大绝对误差 3.78×10⁻¹¹，达到 float64 精度极限，说明两条路径互相印证。")

h2(doc, "　用法四：真实浏览器验收，不信任 DOM 桩")
body(doc, "Node + DOM 桩能测状态与数值，但测不到像素渲染、样式与动画。所以额外写了 _browser_test.js，"
          "用系统已装的 Edge 真实打开页面，模拟点击、读取画布、检查控制台错误数（要求为 0）。"
          "66 项验收全部通过，这是「演示当天不会翻车」的直接依据。")

h2(doc, "3.3 AI 生成内容的验证纪律")
bullet(doc, "AI 提出的每一个数字，必须能被脚本重新算出来，否则不写进文档。")
bullet(doc, "AI 说「修好了」，一律以测试实跑输出为准，口头结论不作数。")
bullet(doc, "文档里的测试项数，每次改动后重跑确认，不用上一次的旧值。")
bullet(doc, "不补造历史：没有录屏的开发阶段，如实写明「无可追溯记录」，不伪造过程。")

h2(doc, "3.4 一个真实的 AI 协同纠错案例")
body(doc, "开发中我曾让 AI 写「学习率等于零」情形下的梯度校验。AI 生成的脚本对比的是函数内部的临时变量，"
          "但页面真实存在的副作用是「参数被写回一遍」，两者并不等价。我追问「有副作用吗」，"
          "AI 承认了这一点，改为基于自己拷贝的那份参数做差分，才真正对上。"
          "这个案例直接写进了演示视频——因为它说明 AI 协同的价值不在「一次生成对」，而在「能被追问出哪里不对」。")


# ---------- 四 ----------
h1(doc, "四、项目中涉及的关键技术")

h2(doc, "4.1 手写反向传播（解析梯度）")
body(doc, "不调用任何机器学习库，从零实现三层全连接网络的前向与反向。核心是把链式法则逐层展开，"
          "对每个权重单独求偏导。这部分只有一百来行，但它就是整个教具的价值所在——"
          "如果用一个库一行 solve，就没有任何可讲的了。")

h2(doc, "4.2 有限差分交叉验证（数值梯度）")
body(doc, "对每个参数施加极小扰动，用中心差分 (L(w+ε) − L(w−ε)) / 2ε 独立估算梯度，"
          "与解析梯度逐项比较。判据采用混合阈值 |数值 − 解析| ≤ 1e-7 + 1e-5 × |数值|，"
          "避免梯度接近 0 时纯相对误差产生假阳性。覆盖 6 组配置 × 105 个参数 = 630 项，"
          "另加 1 项输出层 δ 核验，共 631 项，失败 0 项，最大绝对误差 3.780813×10⁻¹¹。"
          "这是「代码算对了」的硬证据。")
body(doc, "另需说明：V1.0 审计阶段还做过一套更早的独立验证——2→3→1 与 2→4→3→2→1 两种网络结构 × "
          "3 种激活函数，共 285 个参数，最大相对误差 2.4×10⁻⁸。两套验证的参数口径与误差定义不同"
          "（前者按相对误差、后者按混合阈值判据），结论一致，均记录在《技术文档/03-测试报告》。"
          "本文档引用的是现行脚本 _gradcheck.js 的 631 项口径。")

h2(doc, "4.3 Canvas 2D 图元级渲染")
body(doc, "网络结构、热力图、损失曲线、决策边界全部用 Canvas 2D 手绘，不上框架。"
          "原因是图元量级只有几百个，框架带来的收益小于它增加的复现成本。"
          "渲染层与数学层解耦，数学层可脱离 DOM 在 Node 中直接测试——这是能写自动化测试的前提。")

h2(doc, "4.4 动画时钟与训练步进的分离")
body(doc, "这是一个实际修过的架构问题。最初动画帧率与训练速度耦合，导致「慢了看不见、快了看不清」。"
          "重构为两个独立时钟：训练按固定步数推进，渲染按 requestAnimationFrame 插值。"
          "这样训练速度可调 5 档而不影响动画流畅度，也不会因为掉帧而漏掉训练步。")

h2(doc, "4.5 学习率的两种语义")
body(doc, "同一个「学习率」在课程里其实有两个含义：一是「每次参数更新的步长」，"
          "二是「演示时的训练速度」。混在一起会造成理解混乱。项目把它显式拆开，"
          "并在面板上分别标注，配套写了专门的回归测试（R2 项）守住这个语义不被后续改动破坏。")

h2(doc, "4.6 无 DOM 环境下可测的架构")
body(doc, "数学层不触碰 document / window，输入是纯数据、输出是纯数据。"
          "因此可以在 Node 中用最小 DOM 桩直接跑：回归 79 项 0.3 秒、教学 166 项 5.9 秒、"
          "梯度校验 631 项 0.2 秒，改一行代码立刻就能复跑。只有预设测试因要跑 10 个随机种子的"
          "完整训练需要 170 秒，所以单独放在提交前跑。这是「测试能高频跑」的关键，"
          "否则每改一行都要开浏览器点一遍，没人会坚持。")

h2(doc, "4.7 关键数值与结论（实测）")
add_table(doc,
          ["指标", "实测值", "说明"],
          [["梯度最大绝对误差", "3.780813e-11", "解析梯度 vs 有限差分，631 项"],
           ["梯度校验通过率", "631 / 631", "失败 0 项"],
           ["四组主测试", "350 / 350", "79 + 39 + 166 + 66"],
           ["真实浏览器验收", "66 / 66，控制台错误 0", "Edge 实开"],
           ["演示预设成功率", "多种子实测表，见 README", "10 个随机种子"],
           ["单文件规模", "1432 行", "index.html"]],
          widths=[4.4, 5.6, 5.6])


# ---------- 五 ----------
h1(doc, "五、项目相关的图片 / 照片")

body(doc, "以下截图均为本项目真实运行界面，由 Edge 浏览器实际打开 index.html 后截取，"
          "非设计稿、非示意稿。截图过程中控制台错误数为 0。", indent=0.74)


add_img(doc, "01-自由实验模式-训练中.png",
        "图 1　自由实验模式：左为控制台，中为网络结构与边级数值链路（红=负梯度，蓝=正梯度，粗细=权重绝对值），"
        "右上为损失曲线，右下为决策边界；底部为链式法则的逐项数值展开。")

add_img(doc, "02-梯度视图-边级数值链路.png",
        "图 2　梯度视图：点击任意连线，面板展开该权重完整的乘式链路，逐项列出每个因子及其数值。")

add_img(doc, "03-双螺旋数据集.png",
        new_page=True,
        caption="图 3　切换到双螺旋数据集：非线性可分问题上，决策边界随训练逐步成形。")


add_img(doc, "04-教学模式-第一幕.png",
        "图 4　教学模式第 1 幕：左侧为剧本式引导，右侧为「当前状态」（损失、准确率、当前步数），"
        "底部为知识点检查点，答对才能进入下一幕。")

add_img(doc, "05-教学模式-含实验卡.png",
        new_page=True, width=12.0,
        caption="图 5　教学模式全貌：五幕教学流程在上，六张「如果…会怎样」实验卡居中（先选预测、再运行实验），"
        "下方为实时网络与数值面板。")

para(doc, "", space_after=6)
h2(doc, "图片来源说明")
bullet(doc, "截图工具：puppeteer-core 驱动 Microsoft Edge，视口 1760×1100，2 倍像素密度。")
bullet(doc, "截图对象：backprop-lab/index.html 本地文件，file:// 协议直接打开，未做任何后期修饰。")
bullet(doc, "截图时间：2026-11-09。截图时控制台错误 0 条。")
bullet(doc, "交付方式：5 张图已全部内嵌于本文档，原始 PNG（3520×2200）同时存放于"
            "《作品介绍文档-附图》目录，便于评审核对细节。")


# ---------- 六 ----------
h1(doc, "六、项目之前是否发表过或获奖")

h2(doc, "6.1 是否发表过")
body(doc, "否。本作品（源代码与教学工具本体）此前未在任何期刊、会议、平台或公开渠道发表过，"
          "未 fork、未复用任何开源项目。代码仓库为本人独立创建，全部 43 个提交均由本人完成"
          "（截至 2026-11-10，此后仅文档与仓库维护提交）。")
body(doc, "需要说明的一点：按本次赛题要求，演示视频已上传至公开视频平台并回填链接——"
          "哔哩哔哩《反向传播可视化实验室》，BV1W8Wb6UEhh，"
          "https://www.bilibili.com/video/BV1W8Wb6UEhh/ "
          "（短链 https://b23.tv/V9pSM3O）。"
          "该视频仅用于本次评审的演示用途，不构成作品本身的发表。")

h2(doc, "6.2 是否获奖")
body(doc, "否。本作品此前未参加过任何竞赛，也未获得任何奖项。")
body(doc, "本作品是专为本次「传智杯 AI 创新应用挑战赛」方向五（AI 教育/教学辅助应用）从零开发的，"
          "开发起点为 2026 年 10 月 9 日，此前不存在任何可参赛的版本。")

h2(doc, "6.3 提交前状态说明")
body(doc, "为便于评审核实，如实说明以下三点：")
bullet(doc, "代码仓库地址：https://gitee.com/dev-3hesx/chuanzhi-cup（HTTPS 克隆 "
            "https://gitee.com/dev-3hesx/chuanzhi-cup.git，分支 master）。仓库已设为公开，"
            "评审无需账号或公钥即可获取全部源码与提交历史。")
bullet(doc, "仓库演进记录完整：截至 2026-11-10 共 43 个提交，按功能模块逐次推进，可通过 git log 逐条核对，不存在「一次性提交全部功能」的情况。")
bullet(doc, "首个提交时 index.html 为 547 行，当前为 1432 行。教学模式、演示预设、浏览器验收等主体功能均在后续提交中落地。")


# ---------- 七 ----------
h1(doc, "七、是否在其他项目基础上优化")

h2(doc, "7.1 结论")
body(doc, "本项目不是在其他项目基础上优化的，是全新从零开发的原创作品。")
body(doc, "具体说明：")
bullet(doc, "未使用任何开源项目作为底座，未 fork、未复制任何现有代码库。")
bullet(doc, "未使用任何机器学习框架（TensorFlow / PyTorch / ml.js 等），反向传播为本人手写实现。")
bullet(doc, "无任何第三方依赖，index.html 内不引入 CDN 资源，离线可完整运行。")
bullet(doc, "参考对象是教材中的链式法则公式与课堂讲授方式，属于知识来源，不构成代码或工程意义上的「基础项目」。")

h2(doc, "7.2 如果一定要说「建立在什么之上」")
body(doc, "本项目建立在两项公共知识之上，此处如实说明：")
add_table(doc,
          ["基础", "性质", "本项目的增量"],
          [["反向传播 / 链式法则", "教科书公共知识（Rumelhart 等 1986）",
            "把公式拆成可逐项对账的浏览器内实时计算，并做到数值可独立复算"],
           ["神经网络可视化教学", "领域内已有大量静态示意图",
            "从「看图」推进到「看数」：每个显示值都是本机真实训练结果，可点开链路逐项核对"]],
          widths=[4.2, 5.0, 6.4])

h2(doc, "7.3 演进过程（本项目自身）")
body(doc, "虽然不是基于他项目优化，本项目自身经历了两轮明显演进，记录如下：")
add_table(doc,
          ["阶段", "时间", "主要变化"],
          [["V1.0 原型", "2026-10-09", "单文件网络 + 训练 + 可视化，自由实验模式"],
           ["V1.0 修复", "2026-10-09", "A1/A2/C1/C2 四类缺陷修复，演示预设与稳定性加固"],
           ["V1.1 教学模式", "2026-10-13", "五幕教学流程 + 六张交互实验卡 + 教学回归测试 166 项"],
           ["V1.1.1 收口", "2026-11", "梯度校验扩充至 631 项、浏览器验收 66 项、演示视频重制"]],
          widths=[3.4, 3.2, 9.0])


# ---------- 附录 ----------
h1(doc, "附录 A：材料自查对照表")

para(doc, "下表为本文档对赛题「6. 作品介绍文档」七条要求的逐条自检结果。",
     indent=0.74, space_after=8)

add_table(doc,
          ["赛题要求", "本文档对应位置", "状态"],
          [["（1）描述项目详情及使用方式", "第一节 1.1 – 1.5", "已完成"],
           ["（2）描述项目的亮点", "第二节 亮点 1 – 6", "已完成"],
           ["（3）AI 测试技术落地使用情况概述", "第三节 3.1 – 3.4", "已完成"],
           ["（4）描述项目中涉及的关键技术", "第四节 4.1 – 4.7", "已完成"],
           ["（5）项目相关的图片/照片", "第五节 图 1 – 图 5（真实运行截图）", "已完成"],
           ["（6）项目之前是否发表过或获奖", "第六节 6.1 – 6.3", "已说明（均为「否」）"],
           ["（7）若在其他项目基础上优化，请说明优化部分", "第七节 7.1 – 7.3", "已说明（原创，非二次开发）"]],
          widths=[6.4, 6.2, 3.0])

para(doc, "附：演示视频公开链接已核验可访问——哔哩哔哩《反向传播可视化实验室》"
          "https://www.bilibili.com/video/BV1W8Wb6UEhh/（短链 https://b23.tv/V9pSM3O，"
          "2026-11-10 实测返回 HTTP 200，标题与时长 7:36 均与本作品一致）。",
     size=10, color=MUTED, indent=0.74, space_after=10)


h1(doc, "附录 B：配套交付材料清单")
para(doc, "本文档之外，本次提交还包含以下材料。列出清单是为了让评审不必逐个目录翻找，"
          "也便于核对「作品介绍文档所述内容」与「实际交付物」是否一一对应。",
     indent=0.74, space_after=8)

add_table(doc,
          ["类别", "文件", "说明"],
          [["作品本体", "作品/index.html", "单文件教学工具，1432 行，双击即可运行"],
           ["作品本体", "作品/_*.js（7 个）", "冒烟 / 回归 / 预设 / 教学 / 浏览器 / 一致性 / 梯度校验"],
           ["作品本体", "作品/README.md", "10 分钟极速复现指南：环境、依赖、命令、耗时、常见问题"],
           ["本文件", "匿名作者_作品介绍文档.docx", "七节对应赛题（1）—（7）条，含 5 张运行截图"],
           ["演示视频", "演示视频/匿名作者_演示视频.mp4",
            "7 分 35 秒，1920×1080，30fps；已发布于哔哩哔哩 BV1W8Wb6UEhh"],
           ["技术文档", "01-项目说明书 / 02-技术设计 / 03-测试报告 / 04-用户操作手册",
            "项目定位与边界、架构分层、七套测试判据与结果、两种模式的逐步操作"],
           ["技术文档", "05-开发过程记录与AI协同 / 06-创新点说明 / 07-答辩材料初稿 / 08-赛事规则原文摘录",
            "开发阶段与 AI 协同记录、与现有方案的逐项对比、常见提问、规则原文"],
           ["技术文档", "09-学习手册 / 10-进度记录 / 11-AI协同Prompt链 / 12-分镜脚本 / 13-技术文档网页 / "
                    "14-教学工具审查报告 / 15-答辩前自查报告",
            "过程与支撑材料：底层原理学习、进度留痕、Prompt 链、视频脚本、审查与自查"],
           ["测试记录", "测试结果/2026-10-26-测试记录.md", "测试执行留痕"],
           ["答辩课件", "答辩课件/*.pptx / *.pdf", "现场讲解用课件（两种格式）"],
           ["附图原图", "作品介绍文档-附图/（5 张 PNG）", "3520×2200 原始截图，与正文图 1–图 5 一一对应"]],
          widths=[2.2, 7.4, 6.0])

para(doc, "", space_after=8)
para(doc, "参赛者：%s　　UID：%s" % (NAME, UID),
     size=10.5, align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=12)

doc.save(OUT)
print("已生成:", OUT)
print("大小: %.2f MB" % (os.path.getsize(OUT) / 1048576))
