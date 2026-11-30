#!/usr/bin/env python3
"""Очистка временных файлов агента: удаляет промежуточные скрипты и данные после задачи.

Безопасность:
- Работает только внутри папок, путь которых содержит сегмент `scratchpad` или `.agent-tmp`.
  Любая другая папка отклоняется, даже с --apply.
- По умолчанию ничего не удаляет (--dry-run). Удаление только с --apply.
- Файлы, имена которых совпадают с --keep (glob), не трогаются. Файлы из `.agent/tools/` сюда не попадают.
- Корневая папка не удаляется, удаляются только файлы и пустые подпапки внутри неё.

Использование:
  scratch_cleanup.py --root <папка_scratchpad> [--older-than-hours 0] [--keep "*.final.*"] [--apply]
"""
import argparse
import fnmatch
import os
import sys
import time

ALLOWED_SEGMENTS = {"scratchpad", ".agent-tmp"}


def inside_allowed(root):
    norm = os.path.normpath(os.path.abspath(root))
    parts = norm.split(os.sep)
    # Target folder itself must be named scratchpad/.agent-tmp or be an immediate child of it
    if parts[-1] in ALLOWED_SEGMENTS:
        return True
    if len(parts) >= 2 and parts[-2] in ALLOWED_SEGMENTS:
        return True
    return False


def plan(root, older_than_hours, keep_patterns, now=None):
    now = now if now is not None else time.time()
    cutoff = now - older_than_hours * 3600
    to_delete, kept = [], []
    for dp, dn, fn in os.walk(root, topdown=False):
        for name in fn:
            path = os.path.join(dp, name)
            rel = os.path.relpath(path, root)
            if any(fnmatch.fnmatch(name, pat) for pat in keep_patterns):
                kept.append(rel)
                continue
            if os.path.getmtime(path) <= cutoff:
                to_delete.append(path)
            else:
                kept.append(rel)
    return to_delete, kept


def apply(paths, root):
    removed = []
    for p in paths:
        try:
            os.remove(p)
            removed.append(os.path.relpath(p, root))
        except OSError as e:
            print(f"Предупреждение: не удалось удалить {p}: {e}", file=sys.stderr)
    # пустые подпапки внутри корня (сам корень не трогаем)
    for dp, dn, fn in os.walk(root, topdown=False):
        if os.path.abspath(dp) != os.path.abspath(root) and not os.listdir(dp):
            try:
                os.rmdir(dp)
            except OSError:
                pass
    return removed


def main():
    ap = argparse.ArgumentParser(description="Очистка временных файлов агента")
    ap.add_argument("--root", required=True, help="папка временных файлов (scratchpad или .agent-tmp)")
    ap.add_argument("--older-than-hours", type=float, default=0.0)
    ap.add_argument("--keep", action="append", default=[], help="glob-шаблон файлов, которые нельзя трогать")
    ap.add_argument("--apply", action="store_true", help="реально удалить; без флага только показать план")
    a = ap.parse_args()
    if not os.path.isdir(a.root):
        print(f"Ошибка: папка не найдена: {a.root}", file=sys.stderr)
        return 2
    if not inside_allowed(a.root):
        print(f"Отказ: папка должна быть scratchpad или .agent-tmp, получено: {a.root}", file=sys.stderr)
        return 3
    to_delete, kept = plan(a.root, a.older_than_hours, a.keep)
    mode = "УДАЛЕНО" if a.apply else "ПЛАН (ничего не удалено, добавьте --apply)"
    print(f"{mode}: к удалению {len(to_delete)}, сохранено {len(kept)}")
    for p in to_delete:
        print(f"  - {os.path.relpath(p, a.root)}")
    if a.apply:
        apply(to_delete, a.root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
