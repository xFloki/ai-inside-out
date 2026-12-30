"""Runs the learner's code and reports what happened, for the exercises in web/src/build/.

It runs inside Pyodide, in a worker. Each step of an exercise is one piece of code with its own
file name ("step 2"), and all pieces run in one namespace, so a later step can call what an
earlier one defined. While the last piece runs, every line is recorded with the values it used:
that record is what "Watch it run" shows. Everything comes back as one JSON string.
"""

import ast
import builtins
import contextlib
import copy
import difflib
import io
import json
import math
import sys
import traceback

MAX_LINES = 200_000  # a learner's loop that runs longer than this never ends
MAX_FRAMES = 400  # lines kept for "Watch it run"
MAX_PRINT = 4_000


class TooLong(BaseException):
    """Not an Exception, so that a learner's own `except Exception` does not swallow it."""


def name_of(step):
    return f"step {step}"


def plain(value, depth=0):
    """A value JSON can carry. Infinity and NaN become text, which the page prints as it is."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value if abs(value) < 2**53 else repr(value)[:40]
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (list, tuple)) and depth < 3:
        return [plain(v, depth + 1) for v in value[:200]]
    return {"type": type(value).__name__}


def short(value):
    """How a value is written in an explanation: 1.6666666666666667 is 1.667."""
    if isinstance(value, bool) or value is None:
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return str(value)
        if value == int(value) and abs(value) < 1e6:
            return str(int(value))
        return f"{value:.4g}"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, (list, tuple)):
        if len(value) > 4:
            return f"{len(value)} values"
        inside = ", ".join(short(v) for v in value)
        return f"[{inside}]" if isinstance(value, list) else f"({inside})"
    if callable(value):
        return getattr(value, "__name__", "a function")
    text = repr(value)
    return text if len(text) < 40 else text[:37] + "..."


class Fill(ast.NodeTransformer):
    """Replaces the names in an expression by the numbers they hold right now."""

    def __init__(self, names):
        self.names = names

    def visit_Call(self, node):
        node.args = [self.visit(a) for a in node.args]
        return node  # the name of the function stays

    def visit_ListComp(self, node):
        return node  # its names change on every turn

    visit_GeneratorExp = visit_SetComp = visit_DictComp = visit_Lambda = visit_ListComp

    def visit_Name(self, node):
        value = self.names.get(node.id)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            # A Name can hold any text, so the number is written exactly as `short` writes it.
            text = short(value)
            return ast.Name(id=f"({text})" if text.startswith("-") else text, ctx=ast.Load())
        return node


def filled(node, names):
    return ast.unparse(Fill(names).visit(copy.deepcopy(node)))


def target_names(node):
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        return [n for e in node.elts for n in target_names(e)]
    return []


def place_of(node):
    """`seen[word]` in `seen[word] = 1`: the target, when it is one place in a list or a dict."""
    targets = getattr(node, "targets", None) or [getattr(node, "target", None)]
    if len(targets) == 1 and isinstance(targets[0], ast.Subscript):
        place = targets[0]
        if isinstance(place.value, ast.Name) and isinstance(place.slice, (ast.Name, ast.Constant)):
            return place
    return None


def look(place, names):
    """What is in that place now, or None if nothing is there yet."""
    try:
        at = place.slice.value if isinstance(place.slice, ast.Constant) else names[place.slice.id]
        return names[place.value.id][at]
    except (KeyError, IndexError, TypeError):
        return None


def statements(tree):
    """The statement that starts on each line."""
    return {node.lineno: node for node in ast.walk(tree) if isinstance(node, ast.stmt)}


class Recorder:
    """Follows the code line by line. A line's result is only known once the next event arrives."""

    def __init__(self, filename, tree, record, limit=MAX_LINES):
        self.limit = limit
        self.filename = filename
        self.lines = statements(tree) if tree else {}
        self.record = record
        self.frames = []
        self.cut = False
        self.count = 0
        self.open = {}  # frame -> the entry whose result is still unknown
        self.last = None  # (filename, line, names) of the last line, for an endless loop

    def trace(self, frame, event, arg):
        if not frame.f_code.co_filename.startswith("step "):
            return None
        if event == "line":
            self.count += 1
            self.last = (frame.f_code.co_filename, frame.f_lineno, frame.f_locals)
            if self.count > self.limit:
                raise TooLong
        if self.record and self.tells_something(frame, event):
            self.close(frame, event, arg)
            if event == "line":
                self.begin(frame)
        return self.trace

    def tells_something(self, frame, event):
        """Skips other steps, and a statement that is still running: Python reports its line again
        for each turn of a comprehension and for each line of a long one."""
        name = frame.f_code.co_name
        if frame.f_code.co_filename != self.filename or (name[0] == "<" and name != "<module>"):
            return False
        if event != "line":
            return True
        node, open_entry = self.lines.get(frame.f_lineno), self.open.get(frame)
        again = open_entry and open_entry["line"] == frame.f_lineno
        return node is not None and not (again and not hasattr(node, "body"))

    def begin(self, frame):
        node = self.lines.get(frame.f_lineno)
        if node is None or isinstance(
            node, (ast.FunctionDef, ast.Import, ast.ImportFrom, ast.Pass)
        ):
            return
        if len(self.frames) >= MAX_FRAMES:
            self.cut = True
            return
        names = {**frame.f_globals, **frame.f_locals}
        entry = {"line": frame.f_lineno, "kind": type(node).__name__, "names": [], "filled": ""}
        if isinstance(node, ast.Assign):
            entry["names"] = [n for t in node.targets for n in target_names(t)]
            entry["filled"] = filled(node.value, names)
        elif isinstance(node, ast.AugAssign):
            entry["names"] = target_names(node.target)
            entry["filled"] = filled(node.value, names)
            entry["op"] = type(node.op).__name__
            entry["before"] = short(names.get(entry["names"][0])) if entry["names"] else ""
        elif isinstance(node, ast.For):
            entry["names"] = target_names(node.target)
        elif isinstance(node, ast.Return):
            entry["filled"] = filled(node.value, names) if node.value else ""
        elif isinstance(node, (ast.If, ast.While)):
            entry["filled"] = filled(node.test, names)
        elif isinstance(node, ast.Expr):
            entry["filled"] = filled(node.value, names)
        place = place_of(node) if isinstance(node, (ast.Assign, ast.AugAssign)) else None
        if place:
            entry["names"] = [place.value.id]
            entry["place"] = ast.unparse(place)
            if isinstance(node, ast.AugAssign):
                entry["before"] = short(look(place, names))
        entry["where"] = frame.f_code.co_name.replace("<module>", "")
        self.frames.append(entry)
        self.open[frame] = entry

    def close(self, frame, event, arg):
        entry = self.open.pop(frame, None)
        if entry is None or event == "exception":
            return
        here = frame.f_locals
        if entry["kind"] == "Return":
            entry["result"] = short(arg)
        elif entry["kind"] == "For":
            # The loop line runs once more after the last turn, and then it changes nothing.
            entry["done"] = event != "line" or not self.inside(entry["line"], frame)
            entry["result"] = short(here.get(entry["names"][0])) if entry["names"] else ""
        elif entry["kind"] in ("If", "While"):
            body = self.lines[entry["line"]].body
            if event == "line" and body[0].lineno > entry["line"]:
                entry["result"] = "yes" if self.inside(entry["line"], frame) else "no"
        elif "place" in entry:
            # The key is read now: `d[k] = v` cannot change `k` itself.
            place = place_of(self.lines[entry["line"]])
            entry["result"] = short(look(place, {**frame.f_globals, **here}))
        elif entry["names"]:
            entry["result"] = ", ".join(short(here.get(n)) for n in entry["names"])
        entry["locals"] = (
            {
                k: plain(v)
                for k, v in here.items()
                if not k.startswith("_") and isinstance(v, (int, float)) and not isinstance(v, bool)
            }
            if entry["where"]
            else {}
        )
        entry["shown"] = {
            k: short(v)
            for k, v in here.items()
            if entry["where"] and k[0] != "_" and isinstance(v, (int, float, str, list, dict))
        }

    def inside(self, line, frame):
        node = self.lines[line]
        return node.body[0].lineno <= frame.f_lineno <= node.body[-1].end_lineno


def explain(error, source_of, recorder=None):
    """What the page's teacher needs to know about an error."""
    if isinstance(error, TooLong):
        file, line, names = recorder.last
        kept = {k: short(v) for k, v in names.items() if isinstance(v, (int, float))}
        return {"type": "TooLong", "message": "", "step": file[5:], "line": line, "names": kept}
    info = {"type": type(error).__name__, "message": str(error), "step": None, "line": None}
    if isinstance(error, SyntaxError):
        info["message"] = error.msg or ""
        if (error.filename or "").startswith("step "):
            info["step"], info["line"] = error.filename[5:], error.lineno
    else:
        for frame, line in traceback.walk_tb(error.__traceback__):
            if frame.f_code.co_filename.startswith("step "):
                info["step"], info["line"] = frame.f_code.co_filename[5:], line
                info["where"] = frame.f_code.co_name.replace("<module>", "")
                seen = {**frame.f_globals, **frame.f_locals}
                if isinstance(error, NameError) and getattr(error, "name", None):
                    info["name"] = error.name
                    known = [n for n in [*seen, *dir(builtins)] if not n.startswith("_")]
                    same = [n for n in known if n.lower() == error.name.lower()]
                    near = same or difflib.get_close_matches(error.name, known, n=1, cutoff=0.6)
                    info["near"] = near[0] if near else None
    info.setdefault("name", getattr(error, "name", None))
    source = source_of.get(info["step"], "").split("\n")
    if info["line"] and info["line"] <= len(source):
        info["text"] = source[info["line"] - 1].strip()
    return info


def attempt(call):
    """The value of a call, or the error it raised."""
    try:
        return {"value": plain(call())}
    except (Exception, TooLong) as error:
        return {"error": type(error).__name__}


def run(request):
    """
    `pieces`: [[step, code], ...], the last one being the step on screen.
    `data`: names given to the code, such as xs and ys.
    `given`: ready-made functions the code may call. Their lines are neither shown nor counted.
    `limit`: how many lines a program may run, if the usual number is too few.
    `calls`: expressions to evaluate afterwards, such as "predict(1, 1, 0)".
    `watch`: an expression whose lines are recorded, for "Watch it run".
    `spy`: functions whose arguments are recorded while `watch` runs.
    """
    request = json.loads(request)
    pieces = request["pieces"] or [["", ""]]  # nothing written yet
    source_of = dict(pieces)
    names = {"__name__": "__main__", **request.get("data", {})}
    printed = io.StringIO()
    result = {"ok": False, "error": None, "calls": {}, "frames": [], "cut": False, "spied": []}
    last = pieces[-1][0]
    limit = request.get("limit", MAX_LINES)
    recorder = Recorder(name_of(last), None, False)
    try:
        with contextlib.redirect_stdout(printed):
            exec(compile(request.get("given", ""), "given", "exec"), names)
            for step, code in pieces:
                tree = ast.parse(code, name_of(step))
                recorder = Recorder(name_of(last), tree, step == last, limit)
                sys.settrace(recorder.trace)
                try:
                    exec(compile(tree, name_of(step), "exec"), names)
                finally:
                    sys.settrace(None)
            result["frames"], result["cut"] = recorder.frames, recorder.cut
            result["defined"] = [k for k, v in names.items() if callable(v) and k[0] != "_"]
            if request.get("watch"):
                watch(request, names, tree, last, result)
                recorder = result.pop("recorder", recorder)
        result["ok"] = result["error"] is None
    except (Exception, TooLong) as error:
        result["error"] = explain(error, source_of, recorder)
    if result["error"] is None:
        for call in request.get("calls", []):
            guard = Recorder("", None, False, limit)
            sys.settrace(guard.trace)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    result["calls"][call] = attempt(lambda c=call: eval(c, names))
            finally:
                sys.settrace(None)
    result["printed"] = printed.getvalue()[:MAX_PRINT]
    run.names = names if result["ok"] else getattr(run, "names", None)
    return json.dumps(result)


def watch(request, names, tree, last, result):
    """Calls the learner's function once, recording its lines and what it passes to `spy`."""
    spied, originals = result["spied"], {}

    def spy(name, function):
        def wrapper(*args, **kwargs):
            if len(spied) < 5_000:
                spied.append([name, *[plain(a) for a in args]])
            return function(*args, **kwargs)

        wrapper.__name__ = name
        return wrapper

    for name in request.get("spy", []):
        if callable(names.get(name)):
            originals[name] = names[name]
            names[name] = spy(name, names[name])
    recorder = Recorder(name_of(last), tree, True, request.get("limit", MAX_LINES))
    result["recorder"] = recorder
    sys.settrace(recorder.trace)
    try:
        result["watched"] = plain(eval(request["watch"], names))
    except (Exception, TooLong) as error:
        source_of = dict(request["pieces"])
        result["error"] = explain(error, source_of, recorder)
    finally:
        sys.settrace(None)
        names.update(originals)
    # The lines of the call itself come after those of the definitions, which say nothing.
    result["frames"], result["cut"] = recorder.frames or result["frames"], recorder.cut


def draw(request):
    """What the picture asks for: many calls of the learner's functions with no recording.

    `fast` also stops counting lines, which makes loops about four times faster. An endless loop is
    then only stopped by the page, after LIMIT_MS, so use it for functions that already ran once.
    """
    request = json.loads(request)
    names = getattr(run, "names", None)
    if names is None:
        return json.dumps({})
    names = {**names, **request.get("data", {})}
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for key, (function, rows) in request["ask"].items():
            if not callable(names.get(function)):
                continue
            if not request.get("fast"):
                guard = Recorder("", None, False, request.get("limit", MAX_LINES))
                sys.settrace(guard.trace)
            try:
                out[key] = [plain(names[function](*row)) for row in rows]
            except (Exception, TooLong):
                pass
            finally:
                sys.settrace(None)
    return json.dumps(out)


def same(a, b):
    """Whether two results agree. Lists and tuples count as equal, and so do 1 and 1.0."""
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        both_nan = math.isnan(a) and math.isnan(b)
        return both_nan or math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
    return type(a) is type(b) and a == b


def written(value):
    """A result as the page shows it: like Python prints it, with four decimals at most."""
    if isinstance(value, float) and math.isfinite(value):
        return str(round(value, 4) + 0.0)  # + 0.0 turns -0.0 into 0.0
    if isinstance(value, (list, tuple)):
        inside = ", ".join(map(written, value))
        if isinstance(value, list):
            return f"[{inside}]"
        return f"({inside},)" if len(value) == 1 else f"({inside})"
    text = repr(value)
    return text if len(text) <= 400 else text[:400] + "..."


def results(names, request):
    """What each call gives with the functions in `names`: a value, or the error it raised."""
    out = []
    for call in request["calls"]:
        # A fresh copy every time: code that changes its arguments cannot spoil the next call.
        guard = Recorder("", None, False)
        sys.settrace(guard.trace)
        try:
            scope = {**names, **copy.deepcopy(request.get("data", {}))}
            out.append((eval(call, scope), None, guard))
        except (Exception, TooLong) as error:
            out.append((None, error, guard))
        finally:
            sys.settrace(None)
    return out


def defined_by(code, filename, request):
    """The names that exist after running `given` and then `code`."""
    names = {"__name__": "__main__"}
    guard = Recorder("", None, False)
    try:
        exec(compile(request.get("given") or "", "given", "exec"), names)
        sys.settrace(guard.trace)
        exec(compile(code, filename, "exec"), names)
    except (Exception, TooLong) as error:
        return names, error, guard
    finally:
        sys.settrace(None)
    return names, None, guard


def grade(request):
    """
    Compares the learner's `code` with `solution` on every expression in `calls`.
    `given`: Python that runs first. `data`: names the calls may use.
    `mistakes`: wrong programs. The first one that gives the learner's results is reported.
    `after`: Python that uses the learner's function once it is right, for what it prints.
    """
    request = json.loads(request)
    code = request["code"]
    out = {"ok": False, "error": None, "cases": [], "mistake": None, "nothing": False}
    out |= {"printed": "", "after": None}
    printed = io.StringIO()
    source_of = {"1": code}
    with contextlib.redirect_stdout(printed):
        names, error, guard = defined_by(code, name_of("1"), request)
        got = [] if error else results(names, request)
    out["printed"] = printed.getvalue()[:MAX_PRINT]
    failed = next(((e, g) for _, e, g in got if e), None) or (error and (error, guard))
    if failed:
        out["error"] = explain(failed[0], source_of, failed[1])
        return json.dumps(out)
    with contextlib.redirect_stdout(io.StringIO()):
        want = results(defined_by(request["solution"], "solution", request)[0], request)
    for call, (mine, *_), (theirs, *_) in zip(request["calls"], got, want, strict=True):
        right = same(mine, theirs)
        case = {"call": call, "got": written(mine), "want": written(theirs), "right": right}
        out["cases"].append(case)
    out["ok"] = all(case["right"] for case in out["cases"])
    out["nothing"] = all(mine is None for mine, *_ in got)
    if not out["ok"]:
        for i, mistake in enumerate(request.get("mistakes", [])):
            with contextlib.redirect_stdout(io.StringIO()):
                wrong = results(defined_by(mistake, "mistake", request)[0], request)
            if all(
                e is None and same(v, mine)
                for (v, e, _), (mine, *_) in zip(wrong, got, strict=True)
            ):
                out["mistake"] = i
                break
    elif request.get("after"):
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            guard = Recorder("", None, False)
            scope = {**names, **copy.deepcopy(request.get("data", {}))}
            sys.settrace(guard.trace)
            try:
                exec(compile(request["after"], "after", "exec"), scope)
            except (Exception, TooLong):
                shown = io.StringIO()  # the learner's function is right: this part is a bonus
            finally:
                sys.settrace(None)
        out["after"] = shown.getvalue()[:MAX_PRINT].rstrip() or None
    return json.dumps(out)
