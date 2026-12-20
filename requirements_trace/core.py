"""Validated immutable requirement revisions, case links, and result history."""
from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MAX_BYTES = 1_000_000
ID = re.compile(r"(REQ|AC|TC)-[0-9]{3,8}\Z")
STATES = {"pass", "fail", "blocked"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS requirements(
    id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK(version>0),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    PRIMARY KEY(id,version)
);
CREATE TABLE IF NOT EXISTS criteria(
    req_id TEXT NOT NULL,
    req_version INTEGER NOT NULL,
    id TEXT NOT NULL,
    given_text TEXT NOT NULL,
    when_text TEXT NOT NULL,
    then_text TEXT NOT NULL,
    PRIMARY KEY(req_id,req_version,id),
    FOREIGN KEY(req_id,req_version) REFERENCES requirements(id,version)
);
CREATE TABLE IF NOT EXISTS cases(
    id TEXT PRIMARY KEY,
    req_id TEXT NOT NULL,
    req_version INTEGER NOT NULL,
    criterion_id TEXT NOT NULL,
    title TEXT NOT NULL,
    procedure_text TEXT NOT NULL,
    FOREIGN KEY(req_id,req_version,criterion_id) REFERENCES criteria(req_id,req_version,id)
);
CREATE TABLE IF NOT EXISTS results(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES cases(id),
    status TEXT NOT NULL CHECK(status IN ('pass','fail','blocked')),
    note TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS latest_result ON results(case_id,id);
"""


def exact_keys(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{label} requires fields: {', '.join(keys)}")


def safe_id(value, prefix):
    if not isinstance(value, str) or not ID.fullmatch(value) or not value.startswith(prefix + "-"):
        raise ValueError(f"Expected {prefix}- followed by 3..8 digits")
    return value


def text(value, label, limit=1000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"{label} must be printable text (1..{limit} characters)")
    return value.strip()


def version(value):
    if type(value) is not int or not 1 <= value <= 10000:
        raise ValueError("Version must be an integer from 1 to 10,000")
    return value


def no_duplicates(values, label):
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate {label} in input")


def bounded_array(value, label, low=0, high=1000):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ValueError(f"{label} requires {low}..{high} entries")
    return value


def read_spec(path: Path):
    with path.open("rb") as file:
        blob = file.read(MAX_BYTES+1)
    if len(blob) > MAX_BYTES:
        raise ValueError("Catalog exceeds 1 MB limit")
    # Rejeite chaves JSON duplicadas em vez de escolher silenciosamente a última.
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"Duplicate JSON field: {key}")
            obj[key] = value
        return obj
    raw = json.loads(blob.decode("utf-8"), object_pairs_hook=pairs)
    exact_keys(raw, ("requirements","test_cases"), "Catalog")
    requirements, cases = [], []
    for item in bounded_array(raw["requirements"], "Requirements"):
        exact_keys(item, ("id","version","title","description","criteria"), "Requirement")
        criteria = []
        for criterion in bounded_array(item["criteria"], "Acceptance criteria", low=1, high=100):
            exact_keys(criterion, ("id","given","when","then"), "Acceptance criterion")
            criteria.append({"id":safe_id(criterion["id"],"AC"),
                             "given":text(criterion["given"],"Given"),
                             "when":text(criterion["when"],"When"),
                             "then":text(criterion["then"],"Then")})
        no_duplicates([c["id"] for c in criteria], "criterion ID per requirement version")
        requirements.append({"id":safe_id(item["id"],"REQ"),"version":version(item["version"]),
                             "title":text(item["title"],"Requirement title",200),
                             "description":text(item["description"],"Requirement description"),
                             "criteria":sorted(criteria,key=lambda c:c["id"])})
    for case in bounded_array(raw["test_cases"], "Test cases"):
        exact_keys(case, ("id","req_id","req_version","criterion_id","title","procedure"), "Test case")
        cases.append({"id":safe_id(case["id"],"TC"),"req_id":safe_id(case["req_id"],"REQ"),
                      "req_version":version(case["req_version"]),
                      "criterion_id":safe_id(case["criterion_id"],"AC"),"title":text(case["title"],"Case title",200),
                      "procedure":text(case["procedure"],"Test procedure")})
    no_duplicates([(r["id"],r["version"]) for r in requirements],"requirement version ID")
    no_duplicates([c["id"] for c in cases],"test case ID")
    return requirements,cases


class Store:
    def __init__(self,path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.db.close()

    def _requirement(self,req_id,ver):
        row = self.db.execute("SELECT * FROM requirements WHERE id=? AND version=?",(req_id,ver)).fetchone()
        if row is None:
            return None
        criteria = self.db.execute("""
            SELECT id,given_text AS given,when_text AS "when",then_text AS "then" FROM criteria
            WHERE req_id=? AND req_version=? ORDER BY id
        """,(req_id,ver)).fetchall()
        return {**dict(row),"criteria":[dict(c) for c in criteria]}

    def import_spec(self,path):
        requirements,cases=read_spec(path)
        counts={"requirement_versions_added":0,"test_cases_added":0,"unchanged":0}
        # Vínculo inválido, conflito ou revisão ausente desfaz toda a importação.
        with self.db:
            for req in sorted(requirements,key=lambda r:(r["id"],r["version"])):
                previous=self._requirement(req["id"],req["version"])
                if previous is not None:
                    if previous != req:
                        raise ValueError(f"Requirement {req['id']} v{req['version']} exists with different content; create a new version")
                    counts["unchanged"]+=1
                    continue
                last=self.db.execute("SELECT COALESCE(MAX(version),0) FROM requirements WHERE id=?",(req["id"],)).fetchone()[0]
                if req["version"]!=last+1:
                    raise ValueError(f"{req['id']} must use sequential versions; expected {last+1}")
                self.db.execute("INSERT INTO requirements(id,version,title,description) VALUES(:id,:version,:title,:description)",req)
                for criterion in req["criteria"]:
                    self.db.execute("INSERT INTO criteria VALUES(?,?,?,?,?,?)",
                                    (req["id"],req["version"],criterion["id"],criterion["given"],criterion["when"],criterion["then"]))
                counts["requirement_versions_added"]+=1
            for case in cases:
                old=self.db.execute("SELECT id,req_id,req_version,criterion_id,title,procedure_text AS procedure FROM cases WHERE id=?",(case["id"],)).fetchone()
                if old is not None:
                    if dict(old)!=case:
                        raise ValueError(f"Test case {case['id']} already exists with different content; use a new case ID")
                    counts["unchanged"]+=1
                    continue
                present=self.db.execute("SELECT 1 FROM criteria WHERE req_id=? AND req_version=? AND id=?",
                                         (case["req_id"],case["req_version"],case["criterion_id"])).fetchone()
                if not present:
                    raise ValueError(f"{case['id']} links to a missing requirement version or criterion")
                self.db.execute("INSERT INTO cases VALUES(:id,:req_id,:req_version,:criterion_id,:title,:procedure)",case)
                counts["test_cases_added"]+=1
        return counts

    def record(self,case_id,status,note):
        safe_id(case_id,"TC")
        if not isinstance(status, str) or status not in STATES:
            raise ValueError("Status must be pass, fail, or blocked")
        note=text(note,"Result note")
        if not self.db.execute("SELECT 1 FROM cases WHERE id=?",(case_id,)).fetchone():
            raise ValueError("Test case not found")
        timestamp=datetime.now(timezone.utc).isoformat()
        with self.db:
            return self.db.execute("INSERT INTO results(case_id,status,note,recorded_at) VALUES(?,?,?,?)",
                                   (case_id,status,note,timestamp)).lastrowid

    def report(self,all_versions=False):
        if all_versions:
            query="SELECT id,version FROM requirements ORDER BY id,version"
        else:
            query="SELECT id,MAX(version) AS version FROM requirements GROUP BY id ORDER BY id"
        current=self.db.execute(query).fetchall()
        requirements=[]
        for selection in current:
            req=self._requirement(selection["id"],selection["version"])
            for ac in req["criteria"]:
                cases=self.db.execute("""
                    SELECT c.id,c.title,c.procedure_text AS procedure,r.status,r.note,r.recorded_at
                    FROM cases c LEFT JOIN results r ON r.id=(SELECT MAX(id) FROM results WHERE case_id=c.id)
                    WHERE c.req_id=? AND c.req_version=? AND c.criterion_id=? ORDER BY c.id
                """,(req["id"],req["version"],ac["id"])).fetchall()
                ac["cases"]=[{**dict(c),"status":c["status"] or "not_run"} for c in cases]
                statuses={c["status"] for c in ac["cases"]}
                ac["status"] = ("uncovered" if not statuses else "failed" if "fail" in statuses else
                                "pending" if statuses != {"pass"} else "passed")
            states={ac["status"] for ac in req["criteria"]}
            # Indicadores separados preservam cada lacuna, mesmo quando os problemas se sobrepõem.
            req["has_uncovered"]="uncovered" in states
            req["has_failed"]="failed" in states
            req["has_pending"]=any(case["status"] in ("blocked","not_run") for ac in req["criteria"] for case in ac["cases"])
            req["status"]=("failed" if req["has_failed"] else "uncovered" if req["has_uncovered"] else
                           "pending" if req["has_pending"] else "passed")
            requirements.append(req)
        criterion_count=sum(len(r["criteria"]) for r in requirements)
        covered=sum(c["status"]!="uncovered" for r in requirements for c in r["criteria"])
        summary={"requirements":len(requirements),"criteria":criterion_count,"covered_criteria":covered,
                 "link_coverage_percent":round(100*covered/criterion_count,2) if criterion_count else None,
                 "failed_requirements":sum(r["has_failed"] for r in requirements),
                 "requirements_with_gaps":sum(r["has_uncovered"] for r in requirements),
                 "requirements_pending":sum(r["has_pending"] for r in requirements),
                 "passed_requirements":sum(r["status"]=="passed" for r in requirements)}
        included={case["id"] for req in requirements for criterion in req["criteria"] for case in criterion["cases"]}
        return {"scope":"all_versions" if all_versions else "latest_versions","summary":summary,"requirements":requirements,
                "result_history":[dict(row) for row in self.db.execute("SELECT * FROM results ORDER BY id")
                                  if row["case_id"] in included]}

    def matrix_csv(self,all_versions=False):
        def safe_cell(value):
            if value is None:
                return ""
            value=str(value)
            # Proteja a exportação de planilha contra fórmulas presentes no texto importado.
            return "'"+value if value.lstrip().startswith(("=","+","-","@")) else value
        fields=("requirement","version","requirement_status","criterion","criterion_status","given","when","then","test_case","latest_result","result_note")
        output=io.StringIO()
        writer=csv.writer(output)
        writer.writerow(fields)
        for req in self.report(all_versions)["requirements"]:
            for ac in req["criteria"]:
                for case in ac["cases"] or [{}]:
                    row=(req["id"],req["version"],req["status"],ac["id"],ac["status"],ac["given"],ac["when"],
                         ac["then"],case.get("id"),case.get("status"),case.get("note"))
                    writer.writerow([safe_cell(v) for v in row])
        return output.getvalue()
