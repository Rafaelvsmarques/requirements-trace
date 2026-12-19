import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .core import Store


def main(argv=None):
    parser=argparse.ArgumentParser(description="Requirements Trace: versioned acceptance traceability")
    parser.add_argument("--db",default="requirements.sqlite3",help="SQLite path")
    commands=parser.add_subparsers(dest="command",required=True)
    imp=commands.add_parser("import",help="Validate and import a UTF-8 JSON catalog")
    imp.add_argument("catalog",type=Path)
    record=commands.add_parser("record",help="Record a manually evaluated test result")
    record.add_argument("case")
    record.add_argument("--status",choices=["pass","fail","blocked"],required=True)
    record.add_argument("--note",required=True)
    matrix=commands.add_parser("matrix",help="Show traceability and coverage gaps")
    matrix.add_argument("--all-versions",action="store_true")
    export=commands.add_parser("export",help="Write a new JSON report and/or CSV matrix")
    export.add_argument("path",type=Path)
    export.add_argument("--format",choices=["json","csv"],default="json")
    export.add_argument("--all-versions",action="store_true")
    args=parser.parse_args(argv)
    try:
        with Store(args.db) as store:
            if args.command=="import":
                print(json.dumps(store.import_spec(args.catalog)))
            elif args.command=="record":
                print(json.dumps({"result_id":store.record(args.case,args.status,args.note)}))
            elif args.command=="matrix":
                report=store.report(args.all_versions)
                print("Requirement / revision  Status      Criterion   Status      Cases (latest result)")
                for req in report["requirements"]:
                    for ac in req["criteria"]:
                        cases=", ".join(f"{c['id']} ({c['status']})" for c in ac["cases"]) or "No linked test"
                        print(f"{req['id']+'/'+str(req['version']):23} {req['status']:11} {ac['id']:11} {ac['status']:11} {cases}")
                print(json.dumps(report["summary"],indent=2))
            elif args.command=="export":
                with args.path.open("x",encoding="utf-8",newline="") as file:
                    if args.format=="csv":
                        file.write(store.matrix_csv(args.all_versions))
                    else:
                        json.dump(store.report(args.all_versions),file,ensure_ascii=False,indent=2)
                print(f"Saved {args.format.upper()} to {args.path}")
        return 0
    except (ValueError,OSError,sqlite3.Error) as exc:
        print(f"Error: {exc}",file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
