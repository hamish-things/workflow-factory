# Interactive folder viewer

Use this shared viewer when discussing a proposed folder structure or inspecting a real workflow directory. The workflow canvas still handles execution and review. Both views can coexist.

Run from the extraction repository with Python 3.9 or later. No installation or network access is needed. Choose a dedicated output path because the command replaces its HTML file. Keep project data and generated pages with the project.

## Design a proposed structure

Copy [the example](../assets/folder-viewer/example.json) to the project and edit the copy. Use a plain-English opening for each contract. Keep alternative routes side by side and number sequential work in order.

```sh
python3 scripts/folder_viewer.py --spec assets/folder-viewer/example.json -o folder-viewer.html
```

Open the HTML in a sidebar browser. Select a route, expand folders with the chevrons, inspect a name and copy its relative path. On narrow screens use Tree to return. Overview resets the route. Rerender and reload after changing the specification.

- List nodes in display order, parent before child. Each has a unique string `id` and a single path component as `name`. The first node is the root with `kind` set to `Folder`. Every other node names a folder ID as `parent`.
- Use `kind: "Folder"` for directories. Other kinds label files. Add `title`, `plain`, `lead`, `scope`, `parts` (heading and body pairs), `noteTitle` and `note` as needed. Text is literal. Paths are relative to the root.
- Set `start` to the initial node ID and `open` to a list of folders. A node can specify `next` or a list of `links` with a target ID and optional label, number and summary.
- Optional `routes` name sibling alternatives by target ID and label. A route's `include` list keeps additional alternatives visible. A link with `useRoute` follows the active selection. A path component named `{route}` displays the selected route's folder name.
- The JSON describes the proposed structure. Rendering it creates no workflow folders, runs, or approvals.

## Inspect an existing project

```sh
python3 scripts/folder_viewer.py --directory /path/to/project --depth 3 -o inventory.html
```

This mode reads names only. It omits hidden entries, symlinks, the output itself and common generated directories listed in the script. It does not read contract bodies or infer review status. Check filenames for private information before sharing. The output is a standalone snapshot.
