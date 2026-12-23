"""A probe before any design: can the kind of a thing a course site lists be told from its name alone?
Made-up names, as course sites write them. Code's own word list against the built-in model filling a one-word form.
Nothing here is the user's, and nothing leaves the computer."""
import json, re, sys, time
from concierge.ollama import Ollama
from concierge.noir import NOIR_MODEL

HAND_IN, EXAM, OTHER = "to hand in", "exam", "other"
NAMES = [  # (name, kind)
    ("Homework 3", HAND_IN), ("HW 7: Eigenvalues", HAND_IN), ("Problem Set 4", HAND_IN), ("PS2 (written)", HAND_IN), ("Lab 5 Report", HAND_IN),
    ("Lab report 3", HAND_IN), ("Programming Assignment 2", HAND_IN), ("PA3 - Heaps", HAND_IN), ("Project Milestone 1", HAND_IN), ("Final Project Report", HAND_IN),
    ("Essay 2 Draft", HAND_IN), ("Reading Response 6", HAND_IN), ("Worksheet 9", HAND_IN), ("Pre-lab questions 4", HAND_IN), ("Assignment 1: Proofs", HAND_IN),
    ("Written Homework 10", HAND_IN), ("Take-home problems wk 5", HAND_IN), ("Design Doc", HAND_IN), ("Section 7 exercises", HAND_IN), ("Checkpoint 2 code", HAND_IN),
    ("Midterm 1", EXAM), ("Midterm 2", EXAM), ("Final Exam", EXAM), ("Final", EXAM), ("Exam 2", EXAM),
    ("Quiz 5", EXAM), ("Quiz 3 (in section)", EXAM), ("Midterm Exam - Version B", EXAM), ("MT1", EXAM), ("Test 3", EXAM),
    ("Practice Midterm", EXAM), ("Lab Practical", EXAM), ("Final Exam (Makeup)", EXAM), ("Prelim 1", EXAM), ("Weekly Quiz 11", EXAM),
    ("Midterm 1 Regrade Requests", OTHER), ("Attendance Week 4", OTHER), ("Course Survey", OTHER), ("Participation", OTHER), ("Syllabus Acknowledgement", OTHER),
    ("Academic Integrity Form", OTHER), ("Lecture 12 check-in", OTHER), ("Team Formation", OTHER), ("Extra Credit Poll", OTHER), ("Office Hours Sign-up", OTHER),
    ("과제 3", HAND_IN), ("실습 보고서 2", HAND_IN), ("프로젝트 제안서", HAND_IN), ("숙제 5", HAND_IN),
    ("중간고사", EXAM), ("기말고사", EXAM), ("퀴즈 4", EXAM), ("출석 확인", OTHER), ("강의 평가 설문", OTHER),
    ("Final Project Presentation Slides", HAND_IN), ("Midterm Review Worksheet", HAND_IN), ("Exam Wrapper Reflection", HAND_IN), ("Quiz Corrections 2", HAND_IN),
    ("Homework 0 (not graded)", HAND_IN), ("Final Paper", HAND_IN),
]
OTHER_WORDS = re.compile(r"regrade|attendance|survey|participation|acknowledg|sign-?up|check-?in|poll|team formation|integrity form|출석|설문", re.I)
EXAM_WORDS = re.compile(r"\b(midterm|final exam|exam|quiz|test|prelim|practical|mt\d)\b|^final$|^final \(|중간고사|기말고사|시험|퀴즈", re.I)
NOT_AN_EXAM = re.compile(r"worksheet|corrections|wrapper|review|reflection|project|paper|report", re.I)


def by_code(name: str) -> str:
    if OTHER_WORDS.search(name):
        return OTHER
    if EXAM_WORDS.search(name) and not NOT_AN_EXAM.search(name):
        return EXAM
    return HAND_IN


NOTE = ("A course site lists this thing by its name. Say which kind it is, from the name alone.\n"
        "- to hand in: work the student does and hands in (homework, a problem set, a lab report, a project, an essay, a worksheet).\n"
        "- exam: an exam, a midterm, a final, a test or a quiz the student sits.\n"
        "- other: anything else (attendance, a survey, a sign-up, a form, a regrade request).")
SCHEMA = {"type": "object", "properties": {"kind": {"type": "string", "enum": [HAND_IN, EXAM, OTHER]}}, "required": ["kind"]}

ollama = Ollama()
rows, began = [], time.time()
for name, kind in NAMES:
    told = ollama.chat_json(NOIR_MODEL, [{"role": "system", "content": NOTE}, {"role": "user", "content": name}], SCHEMA, think=False) or {}
    rows.append({"name": name, "is": kind, "code": by_code(name), "model": told.get("kind", "")})
took = time.time() - began
code = sum(row["code"] == row["is"] for row in rows)
model = sum(row["model"] == row["is"] for row in rows)
out = {"names": len(rows), "code right": code, "model right": model, "seconds": round(took, 1),
       "code wrong": [(r["name"], r["is"], r["code"]) for r in rows if r["code"] != r["is"]],
       "model wrong": [(r["name"], r["is"], r["model"]) for r in rows if r["model"] != r["is"]], "rows": rows}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(rows), "names; code", code, "; model", model, "; seconds", round(took, 1))
print("code wrong:", out["code wrong"])
print("model wrong:", out["model wrong"])
