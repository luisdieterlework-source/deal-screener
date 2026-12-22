"""Command line entry point: `python -m deal_screener https://example.com`."""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

from deal_screener.agent import AgentRunError, ProgressEvent, screen
from deal_screener.config import ConfigError, Settings
from deal_screener.documents import DocumentError, read_document
from deal_screener.envfile import load_dotenv
from deal_screener.guardrails import BudgetExceededError
from deal_screener.models import Memo
from deal_screener.parsing import audit_citations
from deal_screener.render_md import render_markdown
from deal_screener.render_pdf import render_pdf
from deal_screener.tools import FetchError
from deal_screener.uploads import expand_uploads

ICONS = {"search": "🔎", "fetch": "📄", "blocked": "■", "parse": "🛠", "done": "✔", "start": "▶", "note": "•"}


def slugify(text: str) -> str:
    """Filesystem-safe slug, e.g. 'https://www.Stripe.com/' -> 'stripe-com'."""
    text = re.sub(r"^https?://(www\.)?", "", text.strip().lower())
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "memo"


def write_outputs(memo: Memo, markdown: str, out_dir: Path, pdf: bool) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / slugify(memo.company_name or memo.website)
    paths = [stem.with_suffix(".md"), stem.with_suffix(".json")]
    paths[0].write_text(markdown, encoding="utf-8")
    paths[1].write_text(memo.model_dump_json(indent=2), encoding="utf-8")
    if pdf:
        paths.append(stem.with_suffix(".pdf"))
        paths[-1].write_bytes(render_pdf(memo))
    return paths


def _print_event(event: ProgressEvent) -> None:
    print(f"{ICONS.get(event.kind, '•')} {event.message}", file=sys.stderr, flush=True)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="deal_screener", description="Screen a company and write a sourced investment memo.")
    p.add_argument("url", nargs="?", help="company website, e.g. https://stripe.com")
    p.add_argument("--name", help="company name (optional, helps disambiguate)")
    p.add_argument("--out", default="memos", type=Path, help="output directory (default: memos/)")
    p.add_argument("--doc", action="append", type=Path, default=[], metavar="FILE",
                   help="extra document (PDF/DOCX/PPTX/XLSX/TXT/MD), e.g. annual accounts; repeatable")
    p.add_argument("--no-pdf", action="store_true", help="skip PDF output")
    p.add_argument("--render", type=Path, metavar="MEMO_JSON", help="re-render an existing memo JSON, no API call")
    return p


def build_triage_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="deal_screener triage",
                                description="Judge many opportunities on their own merits and rank them.")
    p.add_argument("docs", nargs="+", type=Path, help="one document per opportunity (PDF/DOCX/PPTX/XLSX/TXT/MD/EML), or a ZIP with them")
    p.add_argument("--role", choices=["fo", "pe"], default="fo", help="point of view: fo (family office) or pe")
    p.add_argument("--criteria", type=Path, help="your criteria (Markdown/TXT); compared after the verdict, never decisive")
    p.add_argument("--hints", default="", help="free text: what to look at in this run")
    p.add_argument("--no-second-check", action="store_true", help="skip the second checker (cheaper, less reliable)")
    p.add_argument("--out", default="triage", type=Path, help="output directory (default: triage/)")
    p.add_argument("--model", help="override DEAL_SCREENER_MODEL")
    p.add_argument("--parallel", type=int, default=3, help="runs in parallel (default: 3)")
    return p


def triage_main(argv: list[str]) -> int:
    import dataclasses

    from deal_screener.roles import ROLES
    from deal_screener.triage import result_to_json, triage
    from deal_screener.triage_render import render_triage_markdown, render_triage_pdf, render_triage_xlsx

    args = build_triage_parser().parse_args(argv)
    try:
        load_dotenv()
        settings = Settings.from_env()
        if args.model:
            settings = dataclasses.replace(settings, model=args.model)
        docs = []
        files, unreadable = expand_uploads([(f.name, f.read_bytes()) for f in args.docs])
        for name, data in files:
            try:
                docs.append(read_document(name, data))
            except DocumentError as exc:      # one broken file must not stop the other opportunities
                unreadable.append(str(exc))
        if not docs:
            raise DocumentError("; ".join(unreadable))
        criteria = args.criteria.read_text(encoding="utf-8") if args.criteria else ""
        result = asyncio.run(triage(docs, settings, role=ROLES[args.role], criteria=criteria, hints=args.hints,
                                    second_check=not args.no_second_check,
                                    on_event=_print_event, parallel=args.parallel))
        result.notes = unreadable + result.notes
        for note in result.notes:
            print(f"Not rated: {note}", file=sys.stderr)
    except (ConfigError, DocumentError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    outputs = {
        "triage.md": render_triage_markdown(result).encode(),
        "triage.xlsx": render_triage_xlsx(result),
        "triage.pdf": render_triage_pdf(result),
        "triage.json": result_to_json(result).encode(),
    }
    for name, data in outputs.items():
        (args.out / name).write_bytes(data)
        print(args.out / name)
    return 0


def buyer_box_main(argv: list[str]) -> int:
    import dataclasses

    from deal_screener.buyer_box import generate_buyer_box
    from deal_screener.parsing import MemoParseError
    from deal_screener.roles import ROLES

    p = argparse.ArgumentParser(prog="deal_screener buyer-box",
                                description="Turn raw text about an investor into criteria for `triage --criteria`.")
    p.add_argument("text", type=Path, help="raw text (website, e-mail, notes) as TXT/MD")
    p.add_argument("--role", choices=["fo", "pe"], default="fo")
    p.add_argument("--out", type=Path, default=Path("buyer_box.md"))
    p.add_argument("--model", help="override DEAL_SCREENER_MODEL")
    args = p.parse_args(argv)
    try:
        load_dotenv()
        settings = Settings.from_env()
        if args.model:
            settings = dataclasses.replace(settings, model=args.model)
        role = ROLES[args.role]
        box = asyncio.run(generate_buyer_box(args.text.read_text(encoding="utf-8"), role, settings))
    except (ConfigError, AgentRunError, BudgetExceededError, MemoParseError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    args.out.write_text(box.to_markdown(role.label), encoding="utf-8")
    hints = [f"Nicht angegeben: {', '.join(box.missing)}"] if box.missing else []
    hints += [f"Bitte prüfen: {q}" for q in box.questions]
    hints += [f"Ohne Beleg, nicht übernommen: {e.field}: {e.value}" for e in box.rejected]
    print("\n".join(hints), file=sys.stderr)
    print(args.out)
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "triage":
        return triage_main(argv[1:])
    if argv and argv[0] == "buyer-box":
        return buyer_box_main(argv[1:])
    args = build_parser().parse_args(argv)
    try:
        if args.render:
            memo = Memo.model_validate_json(args.render.read_text(encoding="utf-8"))
            for w in audit_citations(memo).warnings:
                print(f"• {w}", file=sys.stderr)
            markdown = render_markdown(memo)
        elif args.url:
            load_dotenv()
            docs = [read_document(f.name, f.read_bytes()) for f in args.doc]
            result = asyncio.run(screen(args.url, args.name, Settings.from_env(),
                                        on_event=_print_event, documents=docs))
            memo, markdown = result.memo, result.markdown
        else:
            build_parser().print_usage(sys.stderr)
            return 2
    except (ConfigError, AgentRunError, BudgetExceededError, FetchError, DocumentError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    for path in write_outputs(memo, markdown, args.out, pdf=not args.no_pdf):
        print(path)
    return 0
