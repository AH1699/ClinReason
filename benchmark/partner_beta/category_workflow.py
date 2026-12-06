"""Maintained offline case tools, derived from the preserved category panel CLI."""
import argparse
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path

from . import category_observations as adapter
from .workflow_views import checked_view


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

FORMAT = "category-observations-v1"
ORIGINS = {"empty_template", "authored_fixture", "saved_observations"}


def fields(value, names, label):
    require(type(value) is dict and set(value) == set(names.split()), label + " fields differ")


def nonblank(value):
    return type(value) is str and bool(value.strip())


def parse_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON key: " + key)
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("Non-finite JSON value: " + value)

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid_constant)


def read_json_with_hash(path):
    raw = Path(path).read_bytes()
    return parse_json(raw), hashlib.sha256(raw).hexdigest()


def read_json(path):
    return read_json_with_hash(path)[0]


def load_package():
    return checked_view("category")


def export_documents(package):
    base = {"format_version": FORMAT, "panel_sha256": package["panel_sha256"],
            "origin": "empty_template", "source_note": "Unfilled offline export; no model results."}
    candidates = [{"id": "candidate-" + x, "provider": None, "model": None, "settings": None}
                  for x in ("a", "b")]
    reviewers = [{"id": "reviewer-" + x, "provider": None, "model": None, "settings": None}
                 for x in ("a", "b")]
    prompts, templates, answers, reviews = [], [], [], []
    for variant in package["variants"]:
        b, p, t = variant["binding"], variant["packet"], variant["template"]
        prompts.append({"binding": b, "prompt": p["candidate_prompt_proposed"]})
        templates.append({"binding": b, "reference_content": p["reference_content"],
                          "requirements": t["requirement_units"],
                          "critical_error_source_metadata": p["critical_error_source_content"],
                          "review": {"reviewer_id": None, "family_id": b["family_id"],
                                     "language": b["language"], "answer_sha256": None,
                                     "whole_answer_reviewed": False, "annotations": []}})
        for candidate in candidates:
            common = {"binding": b, "candidate_id": candidate["id"],
                      "candidate_profile_sha256": digest(candidate)}
            answers.append({**common, "answer": None, "missing_reason": "not_supplied"})
            for reviewer in reviewers:
                reviews.append({**common, "reviewer_id": reviewer["id"],
                                "reviewer_profile_sha256": digest(reviewer),
                                "answer_sha256": None, "review": None, "missing_reason": "not_supplied"})
    return copy.deepcopy({
        "candidate_prompts.json": {"format_version": FORMAT, "panel_sha256": package["panel_sha256"],
                                   "prompts": prompts},
        "review_templates.json": {"format_version": FORMAT, "panel_sha256": package["panel_sha256"],
                                  "instructions": package["review_instructions"], "templates": templates},
        "answers.json": {**base, "candidates": candidates, "answers": answers},
        "reviews.json": {**base, "reviewers": reviewers, "reviews": reviews}})


def profiles(document, name):
    require(type(document[name]) is list and len(document[name]) == 2, "Exactly two planned " + name)
    result = {}
    for row in document[name]:
        fields(row, "id provider model settings", name)
        require(nonblank(row["id"]) and row["id"] not in result, "Duplicate or invalid profile identity")
        require(all(row[k] is None or nonblank(row[k]) for k in ("provider", "model")), "Invalid model identity")
        require(row["settings"] is None or type(row["settings"]) is dict, "Invalid settings")
        result[row["id"]] = row
    return result


def validate_documents(package, answers, reviews):
    for document, people, rows in ((answers, "candidates", "answers"), (reviews, "reviewers", "reviews")):
        fields(document, "format_version panel_sha256 origin source_note " + people + " " + rows, rows)
        require(document["format_version"] == FORMAT and document["panel_sha256"] == package["panel_sha256"],
                "Format or prepared panel hash differs")
        require(document["origin"] in ORIGINS and nonblank(document["source_note"]), "Provenance label required")
        require(type(document[rows]) is list, "Expected records list")
    require(answers["origin"] == reviews["origin"], "Answer/review provenance kinds differ")
    candidates, reviewers = profiles(answers, "candidates"), profiles(reviews, "reviewers")
    variants = {v["binding"]["prepared_case_id"]: v for v in package["variants"]}

    def bound_row(row):
        require(type(row["binding"]) is dict, "Case binding required")
        case_id = row["binding"].get("prepared_case_id")
        require(type(case_id) is str and case_id in variants, "Unknown prepared case/version")
        require(row["binding"] == variants[case_id]["binding"], "Case/language/version/content binding differs")
        require(type(row["candidate_id"]) is str and row["candidate_id"] in candidates, "Unknown candidate")
        require(row["candidate_profile_sha256"] == digest(candidates[row["candidate_id"]]), "Candidate settings hash differs")
        return case_id, row["candidate_id"]

    answer_bank, review_bank = {}, {}
    for row in answers["answers"]:
        fields(row, "binding candidate_id candidate_profile_sha256 answer missing_reason", "Answer record")
        key = bound_row(row)
        require(key not in answer_bank, "Duplicate answer slot")
        a = row["answer"]
        # Reuse the existing capture/hash validator, even if every review is absent.
        adapter.validate(variants[key[0]]["template"], a, next(iter(reviewers)), None)
        require(nonblank(row["missing_reason"]) if a is None or not a["complete"]
                else row["missing_reason"] is None, "Answer missing reason inconsistent")
        require(answers["origin"] != "empty_template" or a is None, "Unfilled export contains an answer")
        answer_bank[key] = row
    for row in reviews["reviews"]:
        fields(row, "binding candidate_id candidate_profile_sha256 reviewer_id reviewer_profile_sha256 "
               "answer_sha256 review missing_reason", "Review record")
        answer_key = bound_row(row)
        who = row["reviewer_id"]
        require(type(who) is str and who in reviewers, "Unknown reviewer")
        require(row["reviewer_profile_sha256"] == digest(reviewers[who]), "Reviewer settings hash differs")
        key = (*answer_key, who)
        require(key not in review_bank, "Duplicate review slot")
        a = answer_bank.get(answer_key, {}).get("answer")
        expected_hash = a["sha256"] if a else None
        require(row["answer_sha256"] == expected_hash if row["review"] is not None
                else row["answer_sha256"] in (None, expected_hash), "Review answer hash differs")
        require(nonblank(row["missing_reason"]) if row["review"] is None
                else row["missing_reason"] is None, "Review missing reason inconsistent")
        require(reviews["origin"] != "empty_template" or row["review"] is None, "Unfilled export contains a review")
        adapter.validate(variants[answer_key[0]]["template"], a, who, row["review"])
        review_bank[key] = row

    rows, answer_counts, review_counts, slices = [], Counter(), Counter(), {}
    for case_id, variant in variants.items():
        for candidate_id, candidate in candidates.items():
            arow = answer_bank.get((case_id, candidate_id))
            a = arow["answer"] if arow else None
            capture = "missing_answer" if a is None else "complete_answer" if a["complete"] else "incomplete_answer"
            answer_counts[capture] += 1
            for who, reviewer in reviewers.items():
                rrow = review_bank.get((case_id, candidate_id, who))
                review = rrow["review"] if rrow else None
                observation = adapter.validate(variant["template"], a, who, review)
                review_state = "supplied_review" if review is not None else "missing_review"
                review_counts[review_state] += 1
                row = {"binding": variant["binding"], "category": variant["category"],
                       "candidate": candidate, "reviewer": reviewer, "capture_state": capture,
                       "answer_missing_reason": arow["missing_reason"] if arow else "record_not_supplied",
                       "review_state": review_state,
                       "review_missing_reason": rrow["missing_reason"] if rrow else "record_not_supplied",
                       "observation": observation}
                rows.append(row)
                group = (variant["category"], variant["binding"]["language"], candidate_id, who)
                if group not in slices:
                    slices[group] = {"category": group[0], "language": group[1], "candidate_id": candidate_id,
                                     "reviewer_id": who, "planned_families": 0, "complete_answers": 0,
                                     "supplied_reviews": 0, "observation_states": Counter(), "category_score": None}
                summary = slices[group]
                summary["planned_families"] += 1
                summary["complete_answers"] += capture == "complete_answer"
                summary["supplied_reviews"] += review is not None
                summary["observation_states"].update(o["state"] for o in observation["observations"])
    return {"format_version": FORMAT, "panel_sha256": package["panel_sha256"], "origin": answers["origin"],
            "source_notes": {"answers": answers["source_note"], "reviews": reviews["source_note"]},
            "summary": {"planned_families": 6, "language_variants": 12, "planned_answers": 24,
                        "planned_reviews": 48, "answer_counts": dict(answer_counts), "review_counts": dict(review_counts)},
            "slices": list(slices.values()), "rows": rows, "overall_score": None, "category_score": None,
            "semantic_validation": False, "clinical_validation": False, "independent_bilingual_validation": False,
            "limitations": ["Identity/settings/provenance are supplied metadata, not authenticated provider receipts.",
                            "Exact bindings and quotes do not prove semantic correctness.",
                            "Counts are coverage, not quality or independent cases; no pooled ranking or scores."]}


def render_report(report):
    lines = ["OFFLINE DESCRIPTIVE EVIDENCE REPORT", "Origin: " + report["origin"],
             "Authored fixtures are not model results. No semantic or clinical validation.",
             "Panel SHA-256: " + report["panel_sha256"],
             "Coverage only: " + json.dumps(report["summary"], ensure_ascii=False),
             "All overall/category scores remain null. Missing observations are never zeros.", ""]
    for row in report["rows"]:
        lines.extend(["Prepared case: " + row["binding"]["prepared_case_id"],
                      "Exact binding: " + json.dumps(row["binding"], ensure_ascii=False),
                      "Category: " + row["category"],
                      "Candidate: " + json.dumps(row["candidate"], ensure_ascii=False),
                      "Reviewer: " + json.dumps(row["reviewer"], ensure_ascii=False),
                      "Answer hash: " + str(row["observation"]["answer_sha256"]),
                      "Capture/review: " + row["capture_state"] + " / " + row["review_state"],
                      "Missing reasons: " + repr((row["answer_missing_reason"], row["review_missing_reason"])),
                      adapter.render([row["observation"]]), ""])
    return "\n".join(lines)


def write_new_directory(output, documents):
    target = Path(output).absolute()
    require(target == target.resolve(), "Linked output directory denied")
    require(not target.exists(), "Output directory already exists; refusing overwrite")
    # Fully serialize before creating anything. Only fixed internal output filenames are used.
    serialized = {name: value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
                  for name, value in documents.items()}
    require(all(Path(name).name == name for name in serialized), "Output filename must be local")
    target.mkdir(parents=True, exist_ok=False)
    for name, value in serialized.items():
        (target / name).write_text(value, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Export 12 prompts/templates and unfilled 24/48 slots")
    export.add_argument("--output-dir", required=True)
    for name in ("validate", "report", "integrate"):
        command = commands.add_parser(name, help=("Export saved evaluations plus a validated case appendix"
                                                  if name == "integrate" else
                                                  "Validate saved files; report also writes descriptive JSON/text"))
        command.add_argument("--answers", required=True)
        command.add_argument("--reviews", required=True)
        if name in ("report", "integrate"):
            command.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    try:
        package = load_package()
        if args.command == "export":
            write_new_directory(args.output_dir, export_documents(package))
            print("Exported 12 prompts, 12 review templates, 24 empty answer slots and 48 empty review slots.")
        elif args.command == "integrate":
            from . import model_report
            result = model_report.export(model_report.build(), args.output_dir,
                                         case_inputs=(args.answers, args.reviews))
            print(json.dumps({"case_import": result["case_import"],
                              "report_files": len(result["files"]), "new_paid_calls": 0}, ensure_ascii=False))
        else:
            answers, answers_hash = read_json_with_hash(args.answers)
            reviews, reviews_hash = read_json_with_hash(args.reviews)
            result = validate_documents(package, answers, reviews)
            result["input_files"] = {"answers_sha256": answers_hash, "reviews_sha256": reviews_hash}
            if args.command == "report":
                write_new_directory(args.output_dir, {"REPORT.json": result, "REPORT.txt": render_report(result)})
            print(json.dumps(result["summary"], ensure_ascii=False))
    except (ValueError, TypeError, KeyError, IndexError, OSError) as exc:
        parser.exit(2, "Invalid offline input: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
