"""Validate the Muse package, Markdown links and common privacy leaks."""

import argparse
import re
import string
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

import yaml
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")
TEXT_SUFFIXES = {".md", ".py", ".txt", ".yaml", ".yml"}
LOCAL_ONLY = {".git", ".venv", "__pycache__", ".pytest_cache", "dist"}
PUBLIC_SOURCES = {
    "masonmosen/muse-video-prompt-skill": "e184502501b0c2599117d5b6d1540797922c9792",
    "LuoJiangYong/muse-video-skill": "5eca3a098a2bd25d989cdd3ffe614380c724b999",
    "nanbada/muse-creative-skills": "5560927b10713f28deca96ec86a4f2095177331d",
}
PUBLIC_URLS = {
    url
    for repo, commit in PUBLIC_SOURCES.items()
    for url in (
        f"https://github.com/{repo}/tree/{commit}",
        f"https://raw.githubusercontent.com/{repo}/{commit}/LICENSE",
    )
} | {
    "https://ai-labs.ilrdf.org.tw/",
    "https://ai-labs.ilrdf.org.tw/hnang-kari-ai-asi-sluhay/",
}
PRIVATE_LABEL = re.compile(
    r"\u5c0f\u9752|\b\x62\x6f\x62\b|\u8001\u5e2b\u5f71\u7247", re.I
)
PRIVACY_PATTERNS = {
    "private reference label": PRIVATE_LABEL,
    "absolute local path": re.compile(
        r"(?i)(?<![\w/:+])(?:[a-z]:[/\\]|[/\\]{2}[\w.-]+[/\\]|"
        r"/(?:users|home|mnt|media|private|tmp|var|etc|root|opt|volumes)/|~[/])"
    ),
    "email address": re.compile(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", re.I),
    "identity number": re.compile(r"\b[A-Z][12]\d{8}\b"),
    "credential": re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
        r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|"
        r"\b(?:gh[pousr]_|github_pat_|xox[baprs]-|sk-(?:proj-)?)[\w-]{15,}|"
        r"\b(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)\b"
        r"""\s*[:=]\s*["']?[\w/+.-]{8,}""",
        re.I,
    ),
}


def candidate_files(root, tracked):
    if tracked:
        result = subprocess.run(
            ["git", "ls-files", "-z", "--", "."], cwd=root,
            capture_output=True, check=True,
        )
        return sorted(root / name for name in
                      result.stdout.decode("utf-8").split("\0") if name)
    return sorted(
        path for path in root.rglob("*")
        if (path.is_file() or path.is_symlink())
        and not (set(path.relative_to(root).parts) & LOCAL_ONLY)
    )


def read_public_files(root, files):
    documents = {}
    errors = []
    for path in files:
        relative = path.relative_to(root)
        if not path.is_symlink() and not path.exists():
            errors.append("a tracked file is missing from the working tree")
            continue
        allowed = path.suffix in TEXT_SUFFIXES or path.name in {"LICENSE", ".gitignore"}
        if (not allowed or path.is_symlink() or not path.resolve().is_relative_to(root)
                or path.name.casefold() == "characters.md"
                or any(pattern.search(relative.as_posix())
                       for pattern in PRIVACY_PATTERNS.values())
                or any(part.casefold() in {"private", "scratch"} for part in relative.parts)):
            errors.append("a private, linked, or unsupported file is present")
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError):
            errors.append("a project file could not be read as UTF-8")
            continue
        if "\0" in content:
            errors.append("a project file contains binary data")
            continue
        documents[path] = content
        for number, line in enumerate(content.splitlines(), start=1):
            for label, pattern in PRIVACY_PATTERNS.items():
                if pattern.search(line):
                    errors.append(f"{relative}:{number}: possible {label}")
    return documents, errors


def heading_ids(content):
    ids = set()
    tokens = MARKDOWN.parse(content)
    punctuation = str.maketrans("", "", string.punctuation.replace("-", "").replace("_", ""))
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            heading = "".join(
                child.content for child in tokens[index + 1].children
                if child.type in {"text", "code_inline"}
            )
            slug = heading.lower().translate(punctuation).replace(" ", "-")
            original = slug
            duplicate = 1
            while slug in ids:
                slug = f"{original}-{duplicate}"
                duplicate += 1
            ids.add(slug)
    return ids


def check_links(root, documents):
    errors = []
    external = set()
    for path, content in documents.items():
        if path.suffix != ".md":
            continue
        for token in MARKDOWN.parse(content):
            for child in token.children or []:
                if child.type not in {"link_open", "image"}:
                    continue
                destination = child.attrGet("href" if child.type == "link_open" else "src")
                link = urlsplit(destination)
                location = f"{path.relative_to(root)}:{token.map[0] + 1}"
                if link.scheme or link.netloc:
                    if destination in PUBLIC_URLS:
                        external.add(destination)
                    else:
                        errors.append(f"{location}: external link needs review")
                    continue
                target = (path.parent / unquote(link.path)).resolve() if link.path else path
                if not target.is_relative_to(root) or not (
                    target in documents or any(target in item.parents for item in documents)
                ):
                    errors.append(f"{location}: missing or out-of-tree local link")
                elif link.fragment and unquote(link.fragment) not in heading_ids(
                    documents.get(target, "")
                ):
                    errors.append(f"{location}: missing heading anchor")
    return errors, external


def check_skill(root, documents):
    skill = root / "video-generation"
    manifest = yaml.safe_load(documents[skill / "skill.yaml"])
    sections = re.match(r"\A---\n(.*?)\n---\n", documents[skill / "SKILL.md"], re.S)
    if not sections:
        return ["missing SKILL.md YAML frontmatter"]
    frontmatter = yaml.safe_load(sections[1])
    if not isinstance(manifest, dict) or set(manifest) != {
        "name", "title", "version", "description", "category", "include_in_prompt"
    }:
        return ["unexpected Muse manifest fields"]
    if not isinstance(frontmatter, dict) or set(frontmatter) != {"name", "description"}:
        return ["SKILL.md frontmatter must only contain name and description"]
    if not all(isinstance(mapping[key], str) and mapping[key].strip()
               for mapping, keys in (
                   (manifest, ("name", "title", "version", "description", "category")),
                   (frontmatter, ("name", "description")),
               ) for key in keys):
        return ["Muse metadata fields must contain nonempty strings"]
    if (frontmatter["name"] != skill.name or manifest["name"] != skill.name
            or manifest["include_in_prompt"] is not True or manifest["category"] != "Media"):
        return ["Muse name, category or include_in_prompt mismatch"]
    version = manifest["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        return ["invalid Skill version"]
    changelog = re.search(r"^## v(\S+) ", documents[skill / "CHANGELOG.md"], re.M)
    if (f"# Video Generation v{version}\n" not in documents[skill / "SKILL.md"]
            or f"v{version}\n" not in documents[skill / "README.md"]
            or changelog is None or changelog[1] != version):
        return ["Skill headings or changelog do not match skill.yaml"]
    return []


def check_external(urls):
    errors = []
    for url in sorted(urls):
        try:
            with urlopen(Request(url, headers={"User-Agent": "muse-video-generation-ci"}),
                         timeout=15) as response:
                if response.status != 200:
                    errors.append(f"public link returned HTTP {response.status}: {url}")
        except OSError as error:
            errors.append(f"public link check failed: {url} ({error})")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracked", action="store_true")
    parser.add_argument("--external", action="store_true")
    args = parser.parse_args()
    files = candidate_files(ROOT, args.tracked)
    documents, errors = read_public_files(ROOT, files)
    link_errors, external = check_links(ROOT, documents)
    errors.extend(link_errors)
    try:
        errors.extend(check_skill(ROOT, documents))
    except (KeyError, yaml.YAMLError):
        errors.append("invalid or missing Muse Skill metadata")
    if documents.get(ROOT / "LICENSE") != documents.get(ROOT / "video-generation/LICENSE"):
        errors.append("root LICENSE differs from the installation package LICENSE")
    if external != PUBLIC_URLS:
        errors.append("pinned upstream source links missing from project")
    if args.external and not errors:
        errors.extend(check_external(external))
    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"Checked {len(files)} project files and {len(external)} upstream URLs"
          f" ({'HTTP and scope' if args.external else 'scope only'}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
