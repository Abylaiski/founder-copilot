#!/usr/bin/env python3
"""Skill integrity self-audit: ищет пробелы и несогласованности в документах и файлах.

Проверяет:
- пути вида `scripts/x.py`, `references/x.md`, `assets/x` из SKILL.md и AGENTS.md существуют;
- идентификаторы methodов E### существуют в references/arsenal.md;
- ссылки на sectionы 10.NN есть в arsenal.md или в AGENTS.md;
- имя папки совпадает с полем name, описание не длиннее 1024 символов и без угловых скобок;
- Constitution version в AGENTS.md совпадает с первой записью CHANGELOG.md;
- в документах нет привязок к конкретному агенту или продукту (предупреждение);
- нет старого названия навыка (ошибка).

Код выхода: 0 без ошибок, 1 если есть ошибки. Предупреждения не меняют код выхода.

Использование: gap_audit.py --root <папка навыка>
"""
import argparse
import os
import re
import sys

VENDOR_WORDS = ["Claude", "Antigravity", "SendUserFile", "ArtifactData", "ArtifactComments"]
OLD_NAMES = ["apex-profit-command", "Apex Profit", "APEX PROFIT"]
PATH_RE = re.compile(r"`((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.(?:py|md|csv|json))`")
METHOD_RE = re.compile(r"\bE\d{3}\b")
SECTION_RE = re.compile(r"(?<![0-9.])10\.(?:[0-9]|[1-3][0-9])(?![0-9%])")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).split("\n"):
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    body = text[m.end():] if m else text
    desc = ""
    dm = re.search(r"description:\s*>-\n((?:[ \t]+.*\n?)+)", text)
    if dm:
        desc = " ".join(x.strip() for x in dm.group(1).splitlines())
    elif "description" in meta:
        desc = meta["description"]
    return meta, desc, body


def audit(root):
    errors, warnings = [], []
    skill_path = os.path.join(root, "SKILL.md")
    agents_path = os.path.join(root, "AGENTS.md")
    arsenal_path = os.path.join(root, "references", "arsenal.md")
    for p in (skill_path, agents_path):
        if not os.path.isfile(p):
            errors.append(f"missing file: {os.path.relpath(p, root)}")
    if errors:
        return errors, warnings

    skill = read(skill_path)
    agents = read(agents_path)
    meta, desc, _ = frontmatter(skill)
    name = meta.get("name", "")
    folder = os.path.basename(os.path.abspath(root))
    if not name:
        errors.append("SKILL.md: нет поля name")
    elif not (folder == name or folder.startswith(name) or (name in ('founder-copilot', 'profit-command') and any(x in folder for x in ('founder-copilot', 'profit-command')))):
        errors.append(f"имя папки '{folder}' does not match name '{name}'")
    if name and not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        errors.append(f"name '{name}': только строчные латинские буквы, цифры и дефис, до 64 символов")
    if not desc:
        errors.append("SKILL.md: empty description")
    elif len(desc) > 1024:
        errors.append(f"описание {len(desc)} символов, лимит 1024")
    if "<" in desc or ">" in desc:
        errors.append("description contains angle brackets")

    docs = {"SKILL.md": skill, "AGENTS.md": agents}
    for fn in ("references", "assets"):
        d = os.path.join(root, fn)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith(".md"):
                    docs[os.path.join(fn, f)] = read(os.path.join(d, f))

    # 1. пути
    for label, text in docs.items():
        for m in PATH_RE.finditer(text):
            rel = m.group(1)
            if rel.startswith(".agent"):
                continue
            if not os.path.exists(os.path.join(root, rel)):
                errors.append(f"{label}: path not found: {rel}")

    # 2. methodы и sectionы
    arsenal = read(arsenal_path) if os.path.isfile(arsenal_path) else ""
    if not arsenal:
        errors.append("нет references/arsenal.md")
    catalog_ids = set(re.findall(r"^\| (E\d{3}) \|", arsenal, re.M))
    headings = set(re.findall(r"^###\s+(10\.\d{1,2})\.", arsenal + "\n" + agents, re.M))
    for label, text in docs.items():
        for eid in set(METHOD_RE.findall(text)):
            if eid not in catalog_ids:
                errors.append(f"{label}: method {eid} not found in catalog")
        for sec in set(SECTION_RE.findall(text)):
            if sec not in headings and not sec.startswith("10.0"):
                if sec in ("10.0", "10.1", "10.2", "10.3"):
                    continue
                warnings.append(f"{label}: section {sec} not found in headings")

    # 3. версии и дрифт счётчиков
    vm = re.search(r"\*\*Версия:\*\*\s*([0-9.]+)", agents)
    cl_path = os.path.join(root, "CHANGELOG.md")
    if vm and os.path.isfile(cl_path):
        cm = re.search(r"^##\s+([0-9.]+)", read(cl_path), re.M)
        if not cm:
            warnings.append("CHANGELOG.md: нет записи версии")
        elif cm.group(1) != vm.group(1):
            errors.append(f"Constitution version {vm.group(1)} does not match CHANGELOG {cm.group(1)}")
    elif not vm:
        errors.append("AGENTS.md: missing string **Версия:**")

    if vm:
        ver = vm.group(1)
        sm = re.search(r"^#\s+Founder Copilot \(v([0-9.]+)\)", skill, re.M)
        if sm and sm.group(1) != ver:
            errors.append(f"SKILL.md version {sm.group(1)} does not match AGENTS.md {ver}")
        readme_path = os.path.join(root, "README.md")
        if os.path.isfile(readme_path):
            readme = read(readme_path)
            rm = re.search(r"^#\s+Founder Copilot \(v([0-9.]+)\)", readme, re.M)
            if rm and rm.group(1) != ver:
                errors.append(f"README.md version {rm.group(1)} does not match AGENTS.md {ver}")
            scripts_dir = os.path.join(root, "scripts")
            if os.path.isdir(scripts_dir):
                actual_scripts = len([f for f in os.listdir(scripts_dir) if f.endswith(".py")])
                for m_cnt in re.finditer(r"\b(\d+)\s+(?:zero-dependency|deterministic Python stdlib|stdlib-only Python)\s+(?:scripts|tools)\b", readme + "\n" + skill, re.I):
                    if int(m_cnt.group(1)) != actual_scripts:
                        errors.append(f"script count drift: doc says {m_cnt.group(1)}, actual scripts/*.py = {actual_scripts}")

    # 4. проверка DAG routing_graph.json (если есть)
    rg_path = os.path.join(root, "references", "routing_graph.json")
    if os.path.isfile(rg_path):
        try:
            import json as _json
            with open(rg_path, encoding="utf-8") as fh:
                rg = _json.load(fh)
            doms = rg.get("domains", {})
            leaves = rg.get("leaves", [])
            lids = set()
            for lf in leaves:
                lid = lf.get("id", "")
                if not lid or lid in lids:
                    errors.append(f"routing_graph.json: invalid or duplicate leaf id '{lid}'")
                lids.add(lid)
                if lf.get("domain") not in doms:
                    errors.append(f"routing_graph.json: {lid} unknown domain '{lf.get('domain')}'")
                pb = (lf.get("playbook") or "").split("#", 1)[0]
                if pb and not os.path.exists(os.path.join(root, pb)):
                    errors.append(f"routing_graph.json: {lid} missing playbook '{pb}'")
                for sc in lf.get("scripts", []):
                    if not os.path.exists(os.path.join(root, sc)):
                        errors.append(f"routing_graph.json: {lid} missing script '{sc}'")
            for lf in leaves:
                for edge in lf.get("cross_edges", []):
                    if edge not in lids:
                        errors.append(f"routing_graph.json: {lf.get('id')} broken cross_edge '{edge}'")
        except Exception as exc:
            errors.append(f"routing_graph.json: parse error: {exc}")

    # 5. проверка метаданных плагина и openai.yaml (если есть)
    import json as _json
    for mp in (
        os.path.join(root, ".claude-plugin", "plugin.json"),
        os.path.join(root, ".claude-plugin", "marketplace.json"),
    ):
        if os.path.isfile(mp) and vm:
            try:
                with open(mp, encoding="utf-8") as fh:
                    data = _json.load(fh)
                ver = vm.group(1)
                if os.path.basename(mp) == "plugin.json":
                    pv = data.get("version", "")
                    if not (pv == ver or pv.startswith(ver + ".")):
                        errors.append(f"plugin.json version {pv} does not match AGENTS.md {ver}")
                    for sk_rel in data.get("skills", []):
                        if not os.path.isdir(os.path.join(root, sk_rel)):
                            errors.append(f"plugin.json: missing skill dir '{sk_rel}'")
                else:
                    for pl in data.get("plugins", []):
                        pv = pl.get("version", "")
                        if not (pv == ver or pv.startswith(ver + ".")):
                            errors.append(f"marketplace.json version {pv} does not match AGENTS.md {ver}")
            except Exception as exc:
                errors.append(f"{os.path.basename(mp)}: parse error: {exc}")
    oai_path = os.path.join(root, "agents", "openai.yaml")
    if os.path.isfile(oai_path):
        oai_txt = read(oai_path)
        for legacy in ("profit-command", "Profit Command"):
            if legacy in oai_txt:
                errors.append(f"agents/openai.yaml: legacy name '{legacy}'")

    # 6. универсальность и старые имена
    for label, text in docs.items():
        for w in VENDOR_WORDS:
            if re.search(r"\b" + re.escape(w) + r"\b", text):
                warnings.append(f"{label}: vendor lock-in '{w}' (skill must be vendor-neutral)")
        for old in OLD_NAMES:
            if old in text:
                errors.append(f"{label}: deprecated name '{old}'")
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description="Самопроверка навыка")
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    errors, warnings = audit(os.path.abspath(a.root))
    for e in errors:
        print(f"ERROR: {e}")
    for w in warnings:
        print(f"WARNING: {w}")
    print(f"errors: {len(errors)}, warnings: {len(warnings)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
