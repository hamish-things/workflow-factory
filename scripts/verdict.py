"""ICM verdicts. Integrity checks for local workflow files, not digital signatures."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def fingerprint(path):
    with Path(path).open("rb") as f:
        h = sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
        return h.hexdigest()


def write_check(directory, step, passed, reason, outputs, inputs=()):
    if not isinstance(step, str) or not step.strip() or len(step.splitlines()) != 1:
        raise ValueError("Use a single step name")
    if type(passed) is not bool or not str(reason).strip():
        raise ValueError("Give an explicit verdict and observation")
    outputs, inputs = list(outputs), list(inputs)
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "check.md"
    reason = " ".join(str(reason).split()) or "Check incomplete"
    def files(items):
        return {os.path.relpath(Path(p).parent.resolve() / Path(p).name, directory):fingerprint(p) for p in items}
    if passed and not outputs:
        raise ValueError("A pass needs an output file")
    record = dict(step=step, outputs=files(outputs) if passed else {},
                  inputs=files(inputs) if passed else {})
    if passed and ("check.md" in record["outputs"] or "check.md" in record["inputs"]):
        raise ValueError("A check cannot cite itself")
    if passed and any(Path(p).name == "check.md" and not verified((directory/p).parent)
                      for p in record["inputs"]):
        passed, reason = False, "Upstream check missing, stale or failed"
    body = ("pass" if passed else "fail: "+reason)+"\n\n# "+step+"\n\n"+reason+"\n\n"
    body += "```json\n"+json.dumps(record, indent=2, sort_keys=True)+"\n```\n"
    with NamedTemporaryFile("w", dir=directory, delete=False, encoding="utf-8") as f:
        f.write(body)
    Path(f.name).replace(path)
    return path


def verified(directory, step=None, *, outputs=(), _seen=()):
    """Reject edited evidence, invalid parents, malformed checks and cycles."""
    try:
        folder = Path(directory).resolve()
        path = folder / "check.md"
        if path in _seen or path.is_symlink():
            return False
        body = path.read_text(encoding="utf-8")
        head, data = body.split("\n```json\n")
        if not head.startswith("pass\n\n# ") or not data.endswith("\n```\n"):
            return False
        record = json.loads(data[:-5])
        if (not isinstance(record.get("step"), str) or not record["step"].strip()
                or not head.split("\n\n", 2)[-1].strip()
                or not all(isinstance(record[k], dict) for k in ("outputs", "inputs"))):
            return False
        if (step is not None and record["step"] != step) or not record["outputs"]:
            return False
        if not head.startswith("pass\n\n# "+record["step"]+"\n\n"):
            return False
        if not all(os.path.relpath(Path(p).parent.resolve() / Path(p).name, folder) in record["outputs"] for p in outputs):
            return False
        for kind in ("outputs", "inputs"):
            for name, expected in record[kind].items():
                if Path(name).is_absolute():
                    return False
                item = folder / name
                if item.is_symlink() or not item.is_file() or fingerprint(item) != expected:
                    return False
                if item.name == "check.md" and not verified(item.parent, _seen=(*_seen,path)):
                    return False
        return True
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RuntimeError):
        return False


def status(folder,step=None):
    path = Path(folder)/"check.md"
    if not path.is_file():
        return "missing"
    if verified(folder,step):
        return "pass"
    try:
        first = path.read_text(encoding="utf-8").splitlines()[0]
        if first.startswith("fail: "):
            return first
    except (OSError, ValueError, IndexError):
        pass
    return "stale or invalid"


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    cli.add_argument("--require", action="append", default=[], metavar="DIR",
                     help="Require a check in this run-relative folder. Repeat for every required step.")
    args = cli.parse_args()
    folder = args.run.resolve()
    required = []
    for name in args.require:
        directory = (folder/name).resolve()
        if not directory.is_relative_to(folder):
            cli.error("Choose a required directory inside the run")
        required.append(directory/"check.md")
    def sequence(p):
        rel = p.relative_to(folder)
        # Sort by the step number in the receipt, placing stage summaries last.
        try:
            text = p.read_text().splitlines()
            label = text[2].removeprefix("# ") if len(text)>2 else ""
        except (OSError,ValueError):
            label = ""
        return (len(rel.parts)==1, label.split("_")[0], -len(rel.parts), str(rel))
    files = sorted(set(folder.rglob("check.md")).union(required), key=sequence)
    if not files:
        cli.exit(2,"No checks recorded.\n")
    for path in files:
        print(path.relative_to(folder), status(path.parent))
    raise SystemExit(0 if all(verified(p.parent) for p in files) else 2)
