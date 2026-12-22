"""Tool registry. The factory attaches only the tools a brief needs."""
import ast, csv, datetime, operator
from pathlib import Path
import requests

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.USub: operator.neg}

def calculator(docs_dir, expression="", **_):
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp): return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp): return OPS[type(n.op)](ev(n.operand))
        raise ValueError("unsupported expression")
    return str(round(ev(ast.parse(expression.replace(",", ""), mode="eval").body), 2))

def csv_lookup(docs_dir, column="", op="contains", value="", **_):
    """op: contains | equals | less_than | greater_than. value may name another column."""
    found = []
    for p in Path(docs_dir).glob("*.csv"):
        with open(p, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                cell = row.get(column)
                if cell is None:
                    cell, hit = "", op == "contains" and value.lower() in " ".join(map(str, row.values())).lower()
                elif op in ("less_than", "greater_than"):
                    try:
                        a, b = float(cell), float(row.get(value, value))
                        hit = a < b if op == "less_than" else a > b
                    except ValueError:
                        hit = False
                elif op == "equals": hit = cell.lower() == value.lower()
                else: hit = value.lower() in cell.lower()
                if hit:
                    found.append("; ".join(f"{k}: {v}" for k, v in row.items()) + f" (file: {p.name})")
    return "\n".join(found[:30]) or "no matching rows"

def current_date(docs_dir, **_):
    return datetime.date.today().isoformat()

def weather(docs_dir, place="", **_):
    g = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": place, "count": 1}, timeout=20).json()
    if not g.get("results"): return "place not found"
    loc = g["results"][0]
    w = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": loc["latitude"], "longitude": loc["longitude"], "current_weather": True}, timeout=20).json()
    return str(w.get("current_weather"))

REGISTRY = {
    "csv_lookup": (csv_lookup, "search the CSV tables. args: column, op (contains/equals/less_than/greater_than), value"),
    "calculator": (calculator, "arithmetic. args: expression"),
    "current_date": (current_date, "today's date. no args"),
    "weather": (weather, "current weather. args: place"),
}

def csv_columns(docs_dir):
    out = []
    for p in Path(docs_dir).glob("*.csv"):
        with open(p, encoding="utf-8-sig") as f:
            out.append(f"{p.name}: {', '.join(next(csv.reader(f), []))}")
    return "; ".join(out)
