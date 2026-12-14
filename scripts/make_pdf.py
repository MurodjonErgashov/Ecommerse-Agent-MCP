"""Build docs/Olist_Agent_Explained.pdf.

    uv run --with reportlab python scripts/make_pdf.py
"""
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    CondPageBreak, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)

OUT = Path(__file__).resolve().parents[1] / "docs" / "Olist_Agent_Explained.pdf"
WIDTH = A4[0] - 36 * mm

INK = colors.HexColor("#0b0b0b")
MUTED = colors.HexColor("#52514e")
LINE = colors.HexColor("#c9c8c2")
# one tint per kind of thing, the same in every diagram
FILL = {
    "you": colors.HexColor("#f1f0ec"),
    "agent": colors.HexColor("#dbe9fb"),
    "model": colors.HexColor("#ece5fa"),
    "mcp": colors.HexColor("#dcf1e4"),
    "data": colors.HexColor("#fdf0cf"),
    "stop": colors.HexColor("#fbe0dd"),
}

base = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=base["Heading1"], fontSize=16, spaceBefore=4, spaceAfter=8, textColor=INK)
H2 = ParagraphStyle("h2", parent=base["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=5, textColor=INK)
BODY = ParagraphStyle("body", parent=base["BodyText"], fontSize=9.6, leading=13.6, spaceAfter=6, textColor=INK)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.6, leading=11, spaceAfter=0)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold")
CODE = ParagraphStyle("code", fontName="Courier", fontSize=7.8, leading=10, textColor=INK,
                      backColor=colors.HexColor("#f4f3ef"), borderPadding=6, leftIndent=6,
                      spaceBefore=6, spaceAfter=12)

story: list = []


def h1(text):
    story.append(Paragraph(text, H1))


def h2(text):
    story.append(CondPageBreak(40 * mm))
    story.append(Paragraph(text, H2))


def p(text):
    story.append(Paragraph(text, BODY))


def bullets(*items):
    for item in items:
        story.append(Paragraph(item, BODY, bulletText="-"))


def code(text):
    story.append(Preformatted(text, CODE))


def table(rows, widths):
    data = [[Paragraph(str(v), HEAD if i == 0 else CELL) for v in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=[w * WIDTH for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), FILL["you"]),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.extend([t, Spacer(1, 8)])


def figure(drawing, caption):
    note = Paragraph(f"<font color='#52514e'><i>{caption}</i></font>", CELL)
    story.append(KeepTogether([Spacer(1, 4), drawing, Spacer(1, 3), note, Spacer(1, 10)]))


# ------------------------------------------------------------------ drawing helpers
def box(d, x, y, w, h, title, sub="", kind="you"):
    d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=FILL[kind], strokeColor=LINE, strokeWidth=0.8))
    lines = [(title, "Helvetica-Bold", 8.6, INK)] + [(s, "Helvetica", 7.4, MUTED) for s in sub.split("\n") if s]
    top = y + h / 2 + (len(lines) - 1) * 4.8 - 3
    for i, (text, font, size, color) in enumerate(lines):
        assert stringWidth(text, font, size) <= w - 4, f"too wide for its box: {text!r}"
        d.add(String(x + w / 2, top - i * 9.6, text, fontName=font, fontSize=size,
                     fillColor=color, textAnchor="middle"))


def arrow(d, x1, y1, x2, y2, label="", dashed=False, lx=0, ly=4):
    d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=0.9,
               strokeDashArray=[3, 2] if dashed else None))
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    d.add(Polygon([x2, y2, x2 - 6 * ux - 3 * uy, y2 - 6 * uy + 3 * ux,
                   x2 - 6 * ux + 3 * uy, y2 - 6 * uy - 3 * ux], fillColor=MUTED, strokeColor=None))
    if label:
        d.add(String((x1 + x2) / 2 + lx, (y1 + y2) / 2 + ly, label, fontName="Helvetica",
                     fontSize=7.2, fillColor=INK, textAnchor="middle"))


def path(d, points, label="", lx=0, ly=0):
    """An arrow with corners."""
    for (x1, y1), (x2, y2) in zip(points[:-2], points[1:-1]):
        d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=0.9))
    arrow(d, *points[-2], *points[-1])
    if label:
        d.add(String(lx, ly, label, fontName="Helvetica", fontSize=7.2, fillColor=INK, textAnchor="middle"))


def chain(items, per_row=4, h=40, gap=22):
    """Boxes left to right with arrows; long chains wrap to a new row."""
    rows = [items[i:i + per_row] for i in range(0, len(items), per_row)]
    w = (WIDTH - gap * (per_row - 1)) / per_row
    d = Drawing(WIDTH, len(rows) * h + (len(rows) - 1) * gap)
    for r, row in enumerate(rows):
        y = d.height - (r + 1) * h - r * gap
        for i, (title, sub, kind) in enumerate(row):
            x = i * (w + gap)
            box(d, x, y, w, h, title, sub, kind)
            if i:
                arrow(d, x - gap, y + h / 2, x, y + h / 2)
        if r + 1 < len(rows):
            last_x = (len(row) - 1) * (w + gap) + w / 2
            path(d, [(last_x, y), (last_x, y - gap / 2), (w / 2, y - gap / 2), (w / 2, y - gap)])
    return d


def sequence(actors, messages, step=19):
    """actors: (name, kind); messages: (from, to, label, dashed)."""
    lane = WIDTH / len(actors)
    d = Drawing(WIDTH, 34 + step * len(messages) + 10)
    top = d.height - 28
    for i, (name, kind) in enumerate(actors):
        cx = lane * i + lane / 2
        box(d, cx - lane / 2 + 6, top, lane - 12, 26, name, kind=kind)
        d.add(Line(cx, top, cx, 2, strokeColor=LINE, strokeDashArray=[2, 3]))
    for n, (a, b, label, dashed) in enumerate(messages):
        y = top - 18 - n * step
        x1, x2 = lane * a + lane / 2, lane * b + lane / 2
        if a == b:  # something done inside one actor
            box(d, x1 - 66, y - 7, 132, 15, label, kind="data")
        else:
            arrow(d, x1, y, x2, y, label, dashed, ly=3)
    return d


# ------------------------------------------------------------------ content
story.append(Spacer(1, 6 * mm))
story.append(Paragraph("Olist analytics agent with MCP", ParagraphStyle("title", parent=H1, fontSize=22, leading=26)))
p("How the project works, what every technology is for, and why it was chosen. "
  "Project 6 of the AI and ML roadmap, built with the OpenAI API.")

h2("The problem")
p("A business user asks <i>\"How many orders were delivered late?\"</i>. Normally an analyst has to "
  "find the tables, write SQL and reply. This application does those steps itself: it explores the "
  "data, writes SQL, runs it read-only, checks the result, can draw a chart, and explains the answer.")

h2("Contents")
table([["Part", "Topic"],
       ["1", "The whole system on one page"], ["2", "Data pipeline and data model"],
       ["3", "A real question, step by step"], ["4", "The agent loop and tool use"],
       ["5", "MCP (Model Context Protocol)"], ["6", "Guardrails and safety"],
       ["7", "Evals, tracing and testing"], ["8", "Topics explained: LLM, NLP, RAG and more"],
       ["9", "Run it, fix it, explain it"]], [0.1, 0.9])

# 1
story.append(PageBreak())
h1("1. The whole system on one page")
d = Drawing(WIDTH, 250)
w, h = 112, 46
right = WIDTH - w
box(d, 0, 190, w, h, "You", "CLI or web UI", "you")
box(d, (WIDTH - w) / 2, 190, w, h, "Agent", "agent.py\nloop and limits", "agent")
box(d, right, 190, w, h, "OpenAI model", "decides the next step", "model")
box(d, (WIDTH - w) / 2, 100, w, h, "MCP server", "4 tools\nguardrails", "mcp")
box(d, (WIDTH - w) / 2, 10, w, h, "agent.duckdb", "masked, read-only", "data")
box(d, 0, 10, w, h, "Semantic layer", "business meaning", "data")
box(d, right, 100, w, h, "Trace file", "traces/*.jsonl", "you")
mid = WIDTH / 2
arrow(d, w, 220, mid - w / 2, 220, "question")
arrow(d, mid - w / 2, 206, w, 206, "answer", ly=-9)
arrow(d, mid + w / 2, 220, right, 220, "messages, tools")
arrow(d, right, 206, mid + w / 2, 206, "tool request", ly=-9)
arrow(d, mid - 8, 190, mid - 8, 146, "call", lx=-18, ly=-2)
arrow(d, mid + 8, 146, mid + 8, 190, "result", lx=19, ly=-2)
arrow(d, mid, 100, mid, 56, "SELECT", lx=22, ly=-2)
arrow(d, w, 40, mid - w / 2, 110, "read", ly=6)
path(d, [(mid + w / 2, 193), (right - 14, 193), (right - 14, 123), (right, 123)], "log", right - 26, 150)
figure(d, "Figure 1. The model never touches the database. It asks; your code decides and runs.")

p("The important idea is that last sentence. Every guardrail lives in the gap between the model "
  "asking for something and your code doing it.")
table([["Layer", "Job", "Files"],
       ["Data", "load, model, mask, describe", "scripts/, dbt/, semantic/"],
       ["Model", "understand the question, write SQL, explain", "agent.py, prompts.py"],
       ["Application", "tools and user interfaces", "mcp_server.py, cli.py, app/ui.py"],
       ["Operations", "limits, traces, evals, tests", "tracing.py, evals/, tests/"]], [0.18, 0.47, 0.35])

# 2
story.append(PageBreak())
h1("2. Data pipeline and data model")
p("<b>make data</b> runs four steps. Raw data is never edited, so everything can be rebuilt.")
figure(chain([("Kaggle zip", "9 CSV files", "you"), ("Raw tables", "untouched copy", "data"),
              ("Staging views", "rename, set types", "data"), ("Mart tables", "star schema, tests", "data"),
              ("Publish", "copy marts only", "agent"), ("agent.duckdb", "what the agent sees", "mcp")]),
       "Figure 2. warehouse.duckdb holds raw, staging and marts; agent.duckdb holds only the masked marts.")

h2("Star schema")
d = Drawing(WIDTH, 232)
cx = (WIDTH - 130) / 2
box(d, 0, 182, 130, 46, "dim_customers", "who and where\n99,441 rows", "data")
box(d, cx, 182, 130, 46, "fct_orders", "one row per order\n99,441 rows", "agent")
box(d, 0, 92, 130, 46, "fct_payments", "one per payment\n103,886 rows", "agent")
box(d, cx, 92, 130, 46, "fct_order_items", "one per item\n112,650 rows", "agent")
box(d, WIDTH - 130, 92, 130, 46, "fct_reviews", "one per review\n99,224 rows", "agent")
box(d, cx - 90, 2, 130, 42, "dim_products", "32,951 rows", "data")
box(d, cx + 90, 2, 130, 42, "dim_sellers", "3,095 rows", "data")
arrow(d, 130, 205, cx, 205, "customer_id")
arrow(d, cx + 65, 182, cx + 65, 138, "order_id", lx=22, ly=-3)
arrow(d, cx + 10, 182, 100, 138, "order_id", lx=-22)
arrow(d, cx + 120, 182, WIDTH - 100, 138, "order_id", lx=22)
arrow(d, cx + 35, 92, cx - 15, 44, "product_id", lx=-30, ly=-3)
arrow(d, cx + 95, 92, cx + 145, 44, "seller_id", lx=26, ly=-3)
figure(d, "Figure 3. Fact tables hold events and numbers; dimension tables hold descriptions.")

h2("Masking personal data")
table([["Raw data", "What the agent gets", "Why"],
       ["customer_unique_id", "salted hash, customer_key", "can still count repeat buyers"],
       ["zip code prefixes, geolocation", "removed", "location detail is not needed"],
       ["review title and message", "removed (has_comment only)", "may hold personal data or hidden instructions"]],
      [0.3, 0.32, 0.38])
h2("Semantic layer")
p("A YAML file holding what column names cannot say. Without it the model invents definitions.")
bullets("<b>Revenue</b> = item price, excluding canceled and unavailable orders, excluding freight.",
        "<b>Customers</b> are counted by customer_key. customer_id is new for every order.",
        "Joining orders to items <b>and</b> payments multiplies rows and inflates revenue.",
        "<b>is_late</b> is empty for orders that were never delivered.")

# 3
story.append(PageBreak())
h1("3. A real question, step by step")
p("This is a run recorded on 13 December 2026 with <b>gpt-6.2-sol</b>: 4 model calls, 3 tool calls, "
  "status ok. Question: <i>\"How many orders were delivered late?\"</i>")
YOU, AGENT, MODEL, MCP, DB = range(5)
figure(sequence(
    [("You", "you"), ("Agent", "agent"), ("Model", "model"), ("MCP server", "mcp"), ("Database", "data")],
    [(AGENT, MCP, "start, list tools", False),
     (YOU, AGENT, "question", False),
     (AGENT, MODEL, "question + tools", False),
     (MODEL, AGENT, "call list_tables", True),
     (AGENT, MCP, "list_tables", False),
     (MCP, AGENT, "tables, metrics", True),
     (AGENT, MODEL, "result", False),
     (MODEL, AGENT, "call describe_table", True),
     (AGENT, MCP, "describe fct_orders", False),
     (MCP, DB, "columns, samples", False),
     (MCP, AGENT, "description", True),
     (AGENT, MODEL, "result", False),
     (MODEL, AGENT, "call run_readonly_sql", True),
     (AGENT, MCP, "SELECT ...", False),
     (MCP, MCP, "check, estimate", False),
     (MCP, DB, "run query", False),
     (DB, MCP, "6534", True),
     (MCP, AGENT, "rows", True),
     (AGENT, MODEL, "result", False),
     (MODEL, AGENT, "final answer", True),
     (AGENT, YOU, "answer", True)]),
    "Figure 4. Solid arrows are requests, dashed arrows are replies.")
p("The SQL the model wrote:")
code("SELECT count(*) AS late_orders FROM fct_orders WHERE is_late IS TRUE")
p("Its answer: <b>\"6,534 orders were delivered late. An order counts as late if it arrived after "
  "its estimated delivery date.\"</b> The number matches the database. This is one question; it says "
  "nothing yet about accuracy over many.")
p("Notice that the model looked up the tables before writing SQL. Without <b>describe_table</b> it "
  "would have to guess that a column called is_late exists.")

# 4
story.append(PageBreak())
h1("4. The agent loop and tool use")
p("An <b>agent</b> is a program in which the model chooses the next step, sees the result and chooses "
  "again. <b>Tool use</b> (function calling) is how it chooses: you describe functions, the model "
  "replies with a name and arguments, and your code runs them.")
d = Drawing(WIDTH, 278)
cx = WIDTH / 2
box(d, cx - 70, 246, 140, 30, "Question", kind="you")
box(d, cx - 70, 188, 140, 34, "Limit reached?", "steps or cost", "agent")
box(d, cx - 70, 126, 140, 34, "Call the model", "with the whole history", "model")
box(d, cx - 70, 64, 140, 34, "Tool request?", "", "agent")
box(d, cx - 70, 2, 140, 34, "Run tools via MCP", "add each result", "mcp")
box(d, WIDTH - 110, 188, 110, 34, "Stop", "report the limit", "stop")
box(d, WIDTH - 110, 64, 110, 34, "Answer", "show it, save trace", "you")
arrow(d, cx, 246, cx, 222)
arrow(d, cx, 188, cx, 160, "no", lx=12, ly=-2)
arrow(d, cx, 126, cx, 98)
arrow(d, cx, 64, cx, 36, "yes", lx=14, ly=-2)
arrow(d, cx + 70, 205, WIDTH - 110, 205, "yes")
arrow(d, cx + 70, 81, WIDTH - 110, 81, "no")
path(d, [(cx - 70, 19), (cx - 120, 19), (cx - 120, 205), (cx - 70, 205)], "repeat", cx - 140, 113)
figure(d, "Figure 5. The loop in agent.py. A cut-off or refused reply also ends it.")
h2("The four tools")
table([["Tool", "Purpose", "Why it exists"],
       ["list_tables", "tables, metric definitions, warnings", "so the model starts from official meaning"],
       ["describe_table", "columns, types, 3 sample rows", "so it does not guess column names"],
       ["run_readonly_sql", "run one SELECT", "the database counts; the model only decides what"],
       ["make_chart", "PNG bar or line chart", "trends and rankings are easier to see"]], [0.22, 0.34, 0.44])
h2("Details that matter")
bullets("Each request has a <b>call_id</b>; each result must carry the same one.",
        "The model's output, including reasoning items, is sent back unchanged.",
        "A failed tool returns text starting with <b>ERROR:</b>, so the model can correct itself.",
        "The API keeps nothing (store=False), so the history is re-sent and cost grows with each step.")
h2("Three ways to run the same agent")
table([["", "agent.py", "sdk_agent.py", "connector_agent.py"],
       ["Who runs the loop", "your code", "OpenAI Agents SDK", "OpenAI's servers"],
       ["MCP server must be", "local", "local", "public HTTPS"],
       ["Cost limit", "yes", "no (turn limit)", "no"],
       ["Human approval", "yes", "refused", "refused"],
       ["Trace file", "yes", "no", "no"]], [0.25, 0.22, 0.27, 0.26])

for script, runner, kind, note in [
        ("agent.py", "Your loop", "agent", "Your code calls the model and calls MCP. Learn this one first."),
        ("sdk_agent.py", "Agents SDK loop", "agent", "The library repeats the model and tool steps for you."),
        ("connector_agent.py", "One API request", "model", "OpenAI calls your public MCP server itself.")]:
    h2(script)
    p(note)
    last = ("HTTPS", "over the internet", "stop") if "connector" in script else ("stdio", "local process", "you")
    figure(chain([("Question", "", "you"), (runner, script, kind), last,
                  ("MCP server", "same 4 tools", "mcp")]), f"How {script} reaches the tools.")

# 5
story.append(PageBreak())
h1("5. MCP (Model Context Protocol)")
p("<b>What:</b> an open standard for connecting AI applications to tools and data, like one plug "
  "shape for many devices. <b>Why here:</b> write the warehouse integration and its guardrails once, "
  "then use it from any MCP client.")
d = Drawing(WIDTH, 170)
for i, (name, sub) in enumerate([("Your agent", "CLI and web UI"), ("Agents SDK", "sdk_agent.py"),
                                  ("Other MCP clients", "desktop apps"), ("OpenAI API", "remote MCP tool")]):
    bw = (WIDTH - 36) / 4
    x = i * (bw + 12)
    box(d, x, 126, bw, 40, name, sub, "agent")
    arrow(d, x + bw / 2, 126, WIDTH / 2 + (i - 1.5) * 40, 86, dashed=i == 3)
box(d, WIDTH / 2 - 100, 46, 200, 40, "MCP server", "one set of tools and guardrails", "mcp")
box(d, WIDTH / 2 - 100, 0, 200, 28, "Masked database", kind="data")
arrow(d, WIDTH / 2, 46, WIDTH / 2, 28)
figure(d, "Figure 6. Solid: stdio, the client starts the server locally. Dashed: HTTP with a bearer token.")
table([["Term", "Meaning", "In this project"],
       ["Host", "the application the user sees", "CLI, web UI"],
       ["Client", "one connection inside the host", "mcp_client.py"],
       ["Server", "offers capabilities", "mcp_server.py"],
       ["Tool", "action the model chooses", "the four tools"],
       ["Resource", "data the application chooses to load", "semantic://layer"],
       ["Prompt", "template the user chooses", "analyze"]], [0.16, 0.46, 0.38])
p("<b>Tool use and MCP are not the same.</b> Tool use is how the model asks for an action. MCP is how "
  "your application finds and calls the tool that performs it.")

# 6
story.append(PageBreak())
h1("6. Guardrails and safety")
p("Rule: <b>a prompt asks, code enforces.</b> Nothing important depends on the model behaving well.")
d = Drawing(WIDTH, 260)
layers = [("1. One statement, SELECT only", "blocks delete, drop, stacked statements", "stop"),
          ("2. Expensive query? Ask a human", "planner estimate above the threshold", "agent"),
          ("3. Locked, read-only connection", "no writes, no file or network access", "mcp"),
          ("4. Time, memory and row limits", "10 s, 1 GB, 200 rows", "model"),
          ("5. Masked database", "personal data is simply not there", "data")]
for i, (title, sub, kind) in enumerate(layers):
    y = 260 - (i + 1) * 52 + 10
    box(d, 80 + i * 8, y, WIDTH - 160 - i * 16, 40, title, sub, kind)
    if i:
        arrow(d, WIDTH / 2, y + 52, WIDTH / 2, y + 40)
figure(d, "Figure 7. Every query passes through these layers. If one fails, the others still hold.")
h2("Human approval")
figure(sequence([("Model", "model"), ("MCP server", "mcp"), ("Human", "you")],
                [(0, 1, "SQL with a huge cross join", False), (1, 1, "estimate: billions of rows", False),
                 (1, 2, "run this query?", False), (2, 1, "yes or no", True),
                 (1, 0, "rows, or 'not approved'", True)]),
       "Figure 8. The model has no argument that approves a query. With nobody to ask, the answer is no.")
h2("Prompt injection")
p("Data can contain text such as <i>\"ignore your instructions\"</i>. Free-text reviews, the obvious "
  "carrier, are removed. The stronger protection: the worst an injected instruction can do is run "
  "another read-only query on masked data.")
h2("Not covered")
p("No per-user permissions and no rate limit on the HTTP server. A valid but wrong query returns a "
  "wrong but confident number; only evals catch that.")

# 7
story.append(PageBreak())
h1("7. Evals, tracing and testing")
p("<b>Evals</b> are a fixed set of questions with known correct results. Trying a few questions by "
  "hand proves nothing; a score shows whether a change helped.")
d = Drawing(WIDTH, 120)
bw = 104
box(d, 0, 40, bw, 40, "Question", "100 in the set", "you")
box(d, 140, 76, bw, 40, "Agent", "its last SQL", "agent")
box(d, 140, 4, bw, 40, "Gold SQL", "written by hand", "data")
box(d, 290, 40, bw, 40, "Same data?", "names ignored", "model")
box(d, WIDTH - 74, 40, 74, 40, "Score", "pass or fail", "mcp")
arrow(d, bw, 68, 140, 96)
arrow(d, bw, 52, 140, 24)
arrow(d, 244, 96, 290, 68, "rows", ly=8)
arrow(d, 244, 24, 290, 52, "rows", ly=-12)
arrow(d, 394, 60, WIDTH - 74, 60)
figure(d, "Figure 9. Execution accuracy compares returned data, because many different queries are correct.")
table([["", "Tests (tests/)", "Evals (evals/)"],
       ["Check", "your code", "the model's behaviour"],
       ["Result", "always the same", "can vary between runs"],
       ["Cost", "free, fake model", "real API calls"],
       ["Example", "a delete is blocked", "late orders are counted correctly"]], [0.16, 0.38, 0.46])
h2("Tracing")
p("Each run writes one JSON line per event to <b>traces/</b>. It is how you find the step that went wrong.")
figure(chain([("start", "question, model, tools", "you"), ("model", "output, tokens, cost", "model"),
              ("tool", "input, output, time", "mcp"), ("end", "answer, status, total", "agent")]),
       "Figure 10. model and tool repeat for every step. make replay RUN=id prints and re-runs the SQL.")
h2("When accuracy is low")
table([["What went wrong", "Fix"],
       ["wrong business rule", "semantic layer"],
       ["wrong join or column", "table and column descriptions"],
       ["extra or missing columns", "prompt, or a clearer question"],
       ["the gold query is wrong", "the eval set"],
       ["ran out of steps", "find why it looped, then adjust limits"]], [0.4, 0.6])

# 8
story.append(PageBreak())
h1("8. Topics explained")
table([["Topic", "What it is", "Used here? Where and why"],
       ["LLM", "model that continues text token by token; reads questions, writes SQL", "Yes: gpt-6.2-sol. People phrase questions in endless ways."],
       ["NLP", "making computers work with human language", "Yes, done entirely by the LLM. No separate NLP pipeline."],
       ["Prompting", "written instructions to the model", "Yes: system prompt, tool docstrings, error messages."],
       ["Text-to-SQL", "turning a question into a query", "Yes: the main task. A database counts exactly; a model does not."],
       ["Agent", "model chooses steps in a loop", "Yes: the tables and fixes needed are not known in advance."],
       ["MCP", "standard for connecting tools to AI apps", "Yes: one server, many clients."],
       ["Data engineering", "load, clean, model and test data", "Yes: DuckDB, dbt, star schema."],
       ["Guardrails", "limits enforced by code", "Yes: the model can err or be tricked."],
       ["Evals", "scored test questions", "Yes: 100 questions."],
       ["LLMOps", "running AI reliably: traces, cost, deployment", "Partly: traces and cost limits."],
       ["RAG", "search documents, then answer from the passages", "<b>No.</b> See below."],
       ["Embeddings, vector DB", "numbers that capture meaning, and search over them", "<b>No.</b> Only 7 tables; listing them is enough."],
       ["Fine-tuning", "further training on your examples", "<b>No.</b> Prompts and semantic layer are cheaper to change."]],
      [0.2, 0.38, 0.42])
h2("Why this is not RAG")
p("RAG fits when the answer is <b>written somewhere</b>. Here it must be <b>calculated</b> from rows.")
figure(chain([("Question", "What is the policy?", "you"), ("Search", "similar passages", "mcp"),
              ("Documents", "contracts, manuals", "data"), ("Model answers", "from the text", "model")]),
       "Figure 11. RAG (Project 5 of your roadmap).")
figure(chain([("Question", "How many were late?", "you"), ("Model writes", "SQL", "model"),
              ("Database", "calculates", "data"), ("Model answers", "from the rows", "model")]),
       "Figure 12. This project. Do not describe it as RAG in an interview.")

# 9
story.append(PageBreak())
h1("9. Run it, fix it, explain it")
code("""make data                      # build the database (once)
make test                      # free: guardrails and agent loop
make demo                      # free: call the tools, attack the guardrails
make eval-check                # free: gold queries still run
make ask Q="your question"     # costs money
make ui                        # web app at http://localhost:8501
make eval ARGS="--limit 10"    # try 10 questions first
make eval                      # all 100, stops at $10
make replay RUN=<run id>""")
table([["Message", "Fix"],
       ["insufficient_quota", "add credit to the OpenAI account"],
       ["401, incorrect API key", "check OPENAI_API_KEY in .env and save the file"],
       ["model_not_found", "set AGENT_MODEL=gpt-6-luna in .env"],
       ["agent.duckdb is missing", "run make data"]], [0.35, 0.65])
h2("Explain the project in one minute")
p("<i>I built an analytics agent that answers business questions over e-commerce data. I model the "
  "data with dbt into a star schema and publish a masked copy. An MCP server exposes it through four "
  "tools, with read-only access, time and row limits, and human approval for expensive queries. An "
  "agent loop using OpenAI tool calling explores the schema, writes SQL and can correct its own "
  "errors. I score it on execution accuracy over 100 questions and trace every step.</i>")
p("Add an accuracy figure only after running the evals. The roadmap target is above 80%.")
h2("Where to read the code")
table([["Order", "File", "Look for"],
       ["1", "src/olist_agent/agent.py", "the loop and the limits"],
       ["2", "src/olist_agent/mcp_server.py", "tool descriptions and approval"],
       ["3", "src/olist_agent/db.py", "the guardrails"],
       ["4", "semantic/semantic_layer.yml", "business definitions"],
       ["5", "evals/scoring.py", "what counts as a correct answer"]], [0.1, 0.45, 0.45])


def footer(canvas, doc):
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "Olist analytics agent with MCP")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, str(doc.page))


SimpleDocTemplate(
    str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
    bottomMargin=16 * mm, title="Olist analytics agent with MCP",
).build(story, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT)
