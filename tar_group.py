"""Report an npm tarball's size by file group and byte-identical duplicates."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import tarfile


def group(path):
    name = path.rsplit("/", 1)[-1].lower()
    if name.endswith(".map"):
        return "source_maps"
    if name in ("custom-elements.json", "custom-elements-manifest.json"):
        return "element_manifests"
    if name == "skill.md" or "skills" in path.lower().split("/")[:-1]:
        return "skills"
    if name.endswith((".js", ".mjs", ".cjs")):
        return "javascript"
    return "other"


def examine(path, limit):
    totals = defaultdict(lambda: {"files": 0, "bytes": 0})
    duplicate_candidates = defaultdict(list)
    paths = set()
    raw = 0
    with tarfile.open(path, "r|gz") as tar:
        for index, member in enumerate(tar, 1):
            if index > 100_000:
                raise ValueError("archive exceeds the 100,000 member limit")
            if not member.isfile():
                continue
            if member.name in paths:
                raise ValueError(f"repeated archive path: {member.name}")
            paths.add(member.name)
            raw += member.size
            if raw > limit:
                raise ValueError("archive exceeds the unpacked byte limit")
            category = totals[group(member.name)]
            category["files"] += 1
            category["bytes"] += member.size
            if not member.size:
                continue
            digest = hashlib.sha256()
            with tar.extractfile(member) as stream:
                while block := stream.read(1024 * 1024):
                    digest.update(block)
            duplicate_candidates[member.size, digest.digest()].append(member.name)
    if not paths:
        raise ValueError("archive contains no regular files")
    duplicates = [{"bytes_each": size, "paths": sorted(names)}
                  for (size, _), names in duplicate_candidates.items() if len(names) > 1]
    duplicates.sort(key=lambda result: (-result["bytes_each"], result["paths"]))
    return {
        "packed_bytes": path.stat().st_size, "unpacked_regular_file_bytes": raw,
        "groups": dict(totals), "exact_duplicates": duplicates,
        "duplicate_extra_raw_bytes": sum((len(d["paths"]) - 1) * d["bytes_each"] for d in duplicates),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tarball", type=Path)
    parser.add_argument("--max-unpacked-mib", type=int, default=512)
    args = parser.parse_args()
    if args.max_unpacked_mib < 1:
        parser.error("--max-unpacked-mib must be positive")
    try:
        report = examine(args.tarball, args.max_unpacked_mib * 1024 * 1024)
    except (OSError, ValueError, tarfile.TarError, EOFError) as exc:
        parser.exit(2, f"Cannot read tarball: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
