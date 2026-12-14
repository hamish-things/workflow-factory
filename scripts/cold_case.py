"""Prepare a fresh walkthrough using an explicit list of permitted files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory


def digest(path):
    with path.open('rb') as source:
        h = sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            h.update(chunk)
        return h.hexdigest()


def file(root, name):
    rel = Path(name)
    if not rel.parts or rel.is_absolute() or '..' in rel.parts or rel.parts[0] in ('runs', '.git'):
        raise ValueError(f'Choose a relative input outside prior runs and Git metadata: {name}')
    path = root / rel
    if path.resolve() != path or not path.is_file():
        raise ValueError(f'List regular files individually, without links: {name}')
    return path


def prepare(root, destination, names):
    root = root.resolve()
    if destination.exists() or destination.is_symlink():
        raise ValueError('Use a new destination')
    files = [file(root, name) for name in names]
    if len(files) != len(set(files)) or not files:
        raise ValueError('Select each required file once')
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as scratch:
        packet = Path(scratch) / 'packet'
        manifest = {}
        for source in files:
            name = str(source.relative_to(root))
            target = packet / name
            target.parent.mkdir(parents=True, exist_ok=True)
            manifest[name] = digest(source)
            copyfile(source, target)
            if digest(target) != manifest[name]:
                raise ValueError(f'Input changed while freezing: {name}')
        (Path(scratch) / 'freeze.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
        if destination.exists():
            raise ValueError('Use a new destination')
        Path(scratch).rename(destination)


def audit(destination):
    packet = (destination / 'packet').resolve()
    expected = json.loads((destination / 'freeze.json').read_text())
    if not isinstance(expected, dict) or not expected:
        raise ValueError('Missing frozen inputs')
    for name, value in expected.items():
        if digest(file(packet, name)) != value:
            raise ValueError(f'Changed input: {name}')
    for path in packet.rglob('*'):
        rel = path.relative_to(packet)
        if path.is_symlink() or (not path.is_dir() and rel.parts[0] != 'runs' and str(rel) not in expected):
            raise ValueError(f'Unexpected file or link: {rel}')
    return len(expected)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--from-directory', type=Path)
    parser.add_argument('--include', action='append', default=[])
    args = parser.parse_args()
    try:
        if args.from_directory:
            prepare(args.from_directory, args.destination, args.include)
        elif args.include:
            parser.error('Supply --from-directory when creating the packet')
        print(f'{audit(args.destination)} supplied files match the frozen list. Review outputs separately.')
    except (ValueError, OSError) as error:
        parser.exit(2, f'{error}\n')
