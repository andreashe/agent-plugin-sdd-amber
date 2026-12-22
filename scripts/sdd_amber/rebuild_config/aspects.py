"""The aspects of a project that a rebuild may change: language, framework, other technology and the filled layers.

Detection only reads project files in the project root. What it cannot recognise stays ``None``; the rules of the
technology layer are listed next to it, so the user still sees what the project uses.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.init import detect as detect_mod
from sdd_amber.platform.fsio import read_text_lf

LANGUAGE, FRAMEWORK, TECH = "language", "framework", "tech"
TITLES = {LANGUAGE: "Programming language", FRAMEWORK: "Framework", TECH: "Other technology (structure, storage, tools)",
          "design": "Design", "copy": "Texts and tone", "operations": "Operations", "docs": "Documentation",
          "linting": "Linting and formatting"}

# package name -> framework name, per ecosystem
NPM = {"next": "Next.js", "nuxt": "Nuxt", "react": "React", "vue": "Vue", "@angular/core": "Angular",
       "svelte": "Svelte", "@nestjs/core": "NestJS", "express": "Express", "fastify": "Fastify", "koa": "Koa",
       "ws": "ws (WebSocket)", "socket.io": "Socket.IO", "electron": "Electron"}
PYTHON = {"django": "Django", "flask": "Flask", "fastapi": "FastAPI", "starlette": "Starlette", "tornado": "Tornado"}
GO = {"github.com/gin-gonic/gin": "Gin", "github.com/labstack/echo": "Echo", "github.com/gofiber/fiber": "Fiber",
      "github.com/go-chi/chi": "chi", "github.com/gorilla/mux": "Gorilla Mux",
      "github.com/gorilla/websocket": "Gorilla WebSocket"}
RUST = {"actix-web": "Actix Web", "axum": "Axum", "rocket": "Rocket", "tauri": "Tauri"}
JVM = {"spring-boot": "Spring Boot", "quarkus": "Quarkus", "micronaut": "Micronaut"}


def _text(root: Path, *names: str) -> str:
    parts = []
    for name in names:
        try:
            parts.append(read_text_lf(root / name))
        except (OSError, ValueError):
            continue
    return "\n".join(parts)


def _npm_packages(root: Path) -> List[str]:
    try:
        package = json.loads(_text(root, "package.json") or "{}")
    except ValueError:
        return []
    found = []  # type: List[str]
    for key in ("dependencies", "devDependencies"):
        section = package.get(key) if isinstance(package, dict) else None
        found += list(section) if isinstance(section, dict) else []
    return found


def frameworks(root: Path) -> List[str]:
    """Known frameworks named in the dependency files of the project root."""
    root = Path(root)
    packages = _npm_packages(root)
    found = [name for package, name in NPM.items() if package in packages]
    text = _text(root, "go.mod")
    found += [name for module, name in GO.items() if re.search(r"(?m)(^|\s)%s(/v\d+)?\s" % re.escape(module), text)]
    text = _text(root, "requirements.txt", "pyproject.toml", "setup.cfg", "setup.py")
    found += [name for package, name in PYTHON.items()
              if re.search(r"(?mi)(^|[\s\"'\[,])%s(?![\w.-])" % re.escape(package), text)]
    text = _text(root, "Cargo.toml")
    found += [name for crate, name in RUST.items() if re.search(r"(?m)^%s\s*[=.]" % re.escape(crate), text)]
    text = _text(root, "pom.xml", "build.gradle", "build.gradle.kts")
    found += [name for part, name in JVM.items() if part in text]
    return found


def _aspect(ident: str, layer: str, current: Optional[str], rules: List[Dict[str, str]]) -> Dict[str, Any]:
    return {"id": ident, "title": TITLES.get(ident, ident.replace("-", " ").capitalize()), "layer": layer,
            "current": current, "rules": rules}


def detect(bp: Blueprint) -> List[Dict[str, Any]]:
    """The aspects in the order in which they are shown. Every layer besides ``tech`` appears only with content."""
    def rules_of(layer: str) -> List[Dict[str, str]]:
        spec = bp.specs.get(layer)
        return [{"id": e.id, "text": e.text} for e in (spec.entries if spec else [])
                if e.status != "removed" and not e.struck]

    found = [_aspect(LANGUAGE, TECH, ", ".join(detect_mod.detect(bp.root)["languages"]) or None, []),
             _aspect(FRAMEWORK, TECH, ", ".join(frameworks(bp.root)) or None, []),
             _aspect(TECH, TECH, None, rules_of(TECH))]
    with_decisions = {d.owner for d in bp.decisions}
    for layer in bp.layer_folders:
        rules = rules_of(layer)
        if layer != TECH and (rules or layer in with_decisions):
            found.append(_aspect(layer, layer, None, rules))
    return found


def layer_choices(layers: List[str], aspects: List[Dict[str, Any]], change: Dict[str, Optional[str]]
                  ) -> Dict[str, str]:
    """``{layer: keep|free}``: a layer is free when one of its aspects changes (rebuild-config-30)."""
    free = {item["layer"] for item in aspects if item["id"] in change}
    return {name: "free" if name in free else "keep" for name in layers}


def choices_text(name: str, aspects: List[Dict[str, Any]], change: Dict[str, Optional[str]]) -> str:
    """``choices.md``: what changes and what stays, for the user to edit and for the architect to follow."""
    lines = ["# Choices for this rebuild", "",
             "Written by `/sdd-amber:rebuild-import` from the export of `%s`. You may edit the wishes before you start "
             "`/sdd-amber:rebuild`." % name,
             "To set another layer free, run `/sdd-amber:rebuild-import` again.", ""]
    tech_changes = any(item["layer"] == TECH and item["id"] in change for item in aspects)
    for item in aspects:
        before = "(was: %s)" % item["current"] if item["current"] else "(see the rules of `layers/%s`)" % item["layer"]
        if item["id"] in change:
            wish = change[item["id"]] or "no wish, the architect decides"
            lines.append("- Change: %s %s \u2192 %s" % (item["title"], before, wish))
        elif item["layer"] == TECH and tech_changes and item["id"] == TECH:
            lines.append("- Adapt: %s %s, as far as the changes above need it" % (item["title"], before))
        else:
            lines.append("- Keep: %s %s" % (item["title"], before))
    if LANGUAGE in change:
        lines += ["", "Tools that belong to the old language (tests, linting, formatting) are replaced by the usual "
                  "ones of the new language."]
    return "\n".join(lines) + "\n"
