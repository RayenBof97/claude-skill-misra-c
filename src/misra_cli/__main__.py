"""misra — deterministic MISRA C rule lookup and compliance checking.

Exit codes:  0 clean / found     1 violations in the selected categories
             2 tool error (cppcheck missing, unknown rule, bad path)
"""
from __future__ import annotations

import argparse
import json
import sys

from . import check, report, rules

__version__ = "0.1.0"


def _add_edition(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "-e",
        "--edition",
        choices=rules.EDITIONS,
        default=rules.DEFAULT_EDITION,
        help="MISRA C edition (default: %(default)s)",
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="misra",
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Rule text is paraphrased from public tool-vendor tables, not the MISRA\n"
        "documents. This tool never certifies compliance.",
    )
    p.add_argument("--version", action="version", version=f"misra {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    rule = sub.add_parser("rule", help="print one rule or directive")
    rule.add_argument("id", help="e.g. 10.3, 'Rule 10.3', 'Dir 4.12', misra-c2012-10.3")
    _add_edition(rule)
    rule.add_argument("--json", action="store_true", help="machine-readable output")

    lst = sub.add_parser("rules", help="list and filter rules")
    _add_edition(lst)
    lst.add_argument("--category", choices=[c.lower() for c in rules.CATEGORIES])
    lst.add_argument("--grep", metavar="TEXT", help="substring of the rule text")
    lst.add_argument(
        "--kind", choices=("all", "rules", "directives"), default="rules"
    )
    lst.add_argument("--json", action="store_true")

    chk = sub.add_parser("check", help="find violations in C source (needs cppcheck)")
    chk.add_argument("paths", nargs="+", help="files or directories")
    _add_edition(chk)
    chk.add_argument(
        "--categories",
        default="mandatory,required,advisory",
        help="comma-separated categories to report (default: %(default)s)",
    )
    chk.add_argument("--format", choices=("text", "json"), default="text")
    chk.add_argument("--cppcheck", metavar="PATH", help="cppcheck executable to use")
    chk.add_argument(
        "--cppcheck-arg",
        action="append",
        default=[],
        metavar="ARG",
        dest="extra_args",
        help="extra argument passed through to cppcheck (repeatable)",
    )
    chk.add_argument(
        "--addon-script",
        metavar="PATH",
        help="path to cppcheck's misra.py, for packages that ship without addons/",
    )

    gep = sub.add_parser("gep", help="emit a guideline enforcement plan skeleton")
    _add_edition(gep)
    gep.add_argument("--format", choices=("md", "csv"), default="md")
    gep.add_argument("-o", "--output", metavar="FILE", help="write here instead of stdout")

    mat = sub.add_parser("matrix", help="emit a guideline compliance summary skeleton")
    _add_edition(mat)
    mat.add_argument("--format", choices=("md", "csv"), default="md")
    mat.add_argument("-o", "--output", metavar="FILE", help="write here instead of stdout")

    txt = sub.add_parser("rule-texts", help="emit the rule-texts file for cppcheck")
    _add_edition(txt)
    txt.add_argument("-o", "--output", metavar="FILE")

    doc = sub.add_parser("doctor", help="report what is installed")
    doc.add_argument("--cppcheck", metavar="PATH")

    web = sub.add_parser("ui", help="open the local web UI in a browser")
    web.add_argument("--port", type=int, default=0, help="default: a free port")
    web.add_argument("--no-browser", action="store_true", help="just print the URL")

    return p


def _write(text: str, path: str | None) -> None:
    if path:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"wrote {path}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        if args.command == "rule":
            entry = rules.get(args.id, args.edition)
            if args.json:
                print(json.dumps(entry, ensure_ascii=False))
            else:
                print(f"{rules.label(entry)}  [MISRA C:{entry['edition']}]")
                print(entry["text"])
                if entry.get("renumbered_from"):
                    print(f"(was Rule {entry['renumbered_from']} in C:2023)")
            return 0

        if args.command == "rules":
            found = rules.find(args.edition, args.category, args.grep, args.kind)
            if args.json:
                print(json.dumps(found, ensure_ascii=False))
            else:
                for e in found:
                    print(f"{rules.label(e)}  {e['text']}")
                print(f"\n{len(found)} guideline(s)", file=sys.stderr)
            return 0

        if args.command == "check":
            categories = [c.strip() for c in args.categories.split(",") if c.strip()]
            findings, notes = check.run(
                args.paths,
                args.edition,
                categories,
                args.cppcheck,
                args.extra_args,
                args.addon_script,
            )
            if args.format == "json":
                print(
                    json.dumps(
                        {
                            "edition": args.edition,
                            "categories": categories,
                            "findings": findings,
                            "notes": notes,
                            "compliance_claim": False,
                        },
                        ensure_ascii=False,
                    )
                )
            else:
                print(check.format_text(findings, args.edition))
                for note in notes:
                    print(f"cppcheck: {note}", file=sys.stderr)
            return 1 if findings else 0

        if args.command == "gep":
            _write(report.enforcement_plan(args.edition, args.format), args.output)
            return 0

        if args.command == "matrix":
            _write(report.matrix(args.edition, args.format), args.output)
            return 0

        if args.command == "rule-texts":
            _write(report.rule_texts(args.edition), args.output)
            return 0

        if args.command == "doctor":
            return check.doctor(args.cppcheck)

        if args.command == "ui":
            from . import ui  # imported late: starts a server, not needed otherwise

            return ui.serve(args.port, not args.no_browser)

    except rules.MisraError as exc:
        print(f"misra: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:  # `misra rules | head`
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
