#!/usr/bin/env python3
"""Build a standalone folder viewer from a proposed tree or a local directory."""
import argparse
import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "assets/folder-viewer/viewer.html"
SKIP = {"__pycache__", "node_modules", "venv", "vendor", "dist", "build"}


def inventory(directory, depth=4, output=None):
    """Collect names only, without reading files or following links."""
    directory = Path(directory).resolve()
    if not directory.is_dir() or depth < 1:
        raise ValueError("Provide a directory and a positive depth.")
    output = Path(output).resolve() if output else None
    rows = [{"id": "root", "name": directory.name or "Workspace", "kind": "Folder"}]

    def walk(folder, parent, remaining):
        for path in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
            if path.name.startswith(".") or path.name in SKIP or path.is_symlink() or path == output:
                continue
            is_dir = path.is_dir()
            if not is_dir and not path.is_file():
                continue
            key = str(len(rows))
            row = dict(id=key, parent=parent, kind="Folder" if is_dir else "File", name=path.name)
            rows.append(row)
            if is_dir and remaining > 1:
                walk(path, key, remaining - 1)
            elif is_dir:
                row["lead"] = "Depth limit reached. Increase --depth to see more."

    walk(directory, "root", depth)
    return dict(title=rows[0]["name"], label="Folder inventory", status="Snapshot",
                subtitle=f"Showing names up to {depth} levels deep. Hidden and generated items may be omitted.",
                nodes=rows)


def prepare(spec):
    """Check parentage and navigation before emitting any HTML."""
    if not isinstance(spec, dict) or not isinstance(spec.get("nodes"), list) or not spec["nodes"]:
        raise ValueError("Provide a non-empty nodes list.")
    nodes = {}
    paths = set()
    root = spec["nodes"][0].get("id") if isinstance(spec["nodes"][0], dict) else None
    for row in spec["nodes"]:
        if not isinstance(row, dict):
            raise ValueError("Each node must be an object.")
        node = dict(row, children=[])
        key, name, parent = node.get("id"), node.get("name"), node.get("parent")
        if not isinstance(key, str) or not key or key in nodes:
            raise ValueError(f"Invalid or duplicate id: {key}")
        if not isinstance(name, str) or name in ("", ".", "..") or "/" in name:
            raise ValueError(f"{key}: use one path component as the name.")
        if key == root:
            if parent is not None or node.get("kind") != "Folder":
                raise ValueError("The first node must be a root Folder.")
            node["path"] = ""
        else:
            if parent not in nodes or nodes[parent].get("kind") != "Folder":
                raise ValueError(f"{key}: list the parent folder first.")
            nodes[parent]["children"].append(key)
            prefix = nodes[parent]["path"]
            node["path"] = (prefix + "/" if prefix else "") + name
        if node["path"] in paths:
            raise ValueError(f"Duplicate path: {node['path']}")
        paths.add(node["path"])
        node.setdefault("kind", "File")
        nodes[key] = node

    def require(key):
        if key not in nodes:
            raise ValueError(f"Unknown node: {key}")

    require(spec.get("start", root))
    for key in spec.get("open", []):
        require(key)
    for node in nodes.values():
        if "next" in node:
            require(node["next"])
        for link in node.get("links", []):
            require(link.get("target"))
        for part in node.get("parts", []):
            if not isinstance(part, list) or len(part) != 2:
                raise ValueError("Each detail needs a heading and text.")
    for option in spec.get("routes", []):
        require(option.get("target"))
        for key in option.get("include", []):
            require(key)
    return dict(spec, nodes=list(nodes.values()), root=root)


def render(spec):
    data = json.dumps(prepare(spec), ensure_ascii=False, separators=(",", ":"))
    # Keep filenames and descriptions inert, even if they contain a closing script tag.
    return TEMPLATE.read_text(encoding="utf-8").replace("__FOLDER_DATA__", data.replace("<", "\\u003c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--spec", type=Path, help="Proposed folder structure as JSON")
    source.add_argument("--directory", type=Path, help="Take a names-only snapshot of this folder")
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".html" or args.output.is_symlink():
            raise ValueError("Use a dedicated .html output file.")
        if args.spec and args.spec.resolve() == args.output.resolve():
            raise ValueError("Keep the proposal separate from the output.")
        if args.spec:
            spec = json.loads(args.spec.read_text(encoding="utf-8"))
        else:
            spec = inventory(args.directory, args.depth, args.output)
        page = render(spec)
        args.output.write_text(page, encoding="utf-8")
    except (ValueError, OSError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    print(f"{len(spec['nodes'])} entries written to {args.output}")


if __name__ == "__main__":
    main()
