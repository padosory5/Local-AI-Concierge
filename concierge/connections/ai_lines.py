"""The lines of a course's syllabus, or of one assignment, that say what a student may use AI for (25 December 2026).

Code finds them and no model is asked: in a trial on 44 made-up syllabuses it found something in every one that had a rule
(evals/school/ai-rules). What they mean is concierge/ai_rules.py's to suggest and the student's to say."""
import re
from hashlib import sha256

from . import markup

MAX_LINES = 14        # of a course's rule, shown and read
MAX_LINE = 700        # characters of one of them
AFTER = 4             # sentences taken after the last one that names AI, in the same paragraph
NEAR = 2              # and one of those must say what may be done
MOST_NAMED = 3        # sentences shown of a syllabus that names AI and has no rule code can tell
UNDER = 6             # paragraphs taken under a heading that names it
HEADING = 70          # a line of its own this short with no full stop is a heading

# What a rule on AI is written about. The two letters alone count only as capitals standing by themselves, and not as somebody's initials.
ABOUT = re.compile(r"\b(?:generative(?!\s+grammar)|gen[- ]?ai|openai|google bard|(?-i:Perplexity)|chat\s?gpt|gpt-?\d*|(?-i:Claude|CLAUDE)(?!\s+(?-i:[A-Z])[a-z])|gemini|copilot|deepseek|chatbots?|llms?|language models?|machine[- ](?:written|generated)|ai[- ](?:generated|written|assisted|tools?|use|policy|assistants?)|"
                   r"artificial intelligence|(?:text|content)[- ]generat\w+|automated writing)\b|인공지능|생성형|챗\s?GPT|챗봇|(?<![A-Za-z0-9.])(?-i:A\.?\s?I\.?)(?![A-Za-z0-9])", re.I)
INITIALS = re.compile(r"A\.\s?I\.\s+(?!(?:The|This|These|Those|That|If|You|Your|It|In|For|Any|All|Ask|Do|Use|Uses|Using|We|My|Our|Students?|Please|When|Where|However|But|And|Or|No|Not|Only|Policy|Policies|Tools?|Text|Work|Generated|Assistants?|Some|Each|Every|Instead|Also|As|At|On|To|There|Cite)\b)[A-Z][a-z]+")  # A. I. Marlowe
ANOTHER_AI = re.compile(r"\b(?!Artificial)A[a-z]+ I[a-z]+s? \(AIs?\)|\bAIs?\b[^.]{0,40}\b(?:stands for|means|is short for)\b(?!.{0,20}[Aa]rtificial)|\bAIs?,? who\b|\bAI \d")  # "Associate Instructor (AI)": there the letters are a person
RULE = re.compile(r"\b(?:use|uses|used|using|submit\w*|allow\w*|permit\w*|permission|prohibit\w*|forbid\w*|banned?|may|must|not|never|cannot|can't|don't|own work|your own|cite|credit|acknowledge|disclos\w*|plagiari\w*|misconduct|violation|welcome|"
                  r"encourag\w*|free to|without|unless|except|expect\w*|assume|policy|okay|fine|provided|copied|cheating|dishonest\w*|no (?:use of )?(?:generative )?(?:ai|chatbots?|chatgpt))\b|금지|허용|사용|제출|표절|인용|밝혀|허락|수 없|부정행위", re.I)
# The line a list hangs from, and what it hangs from says what the list is: "You may NOT:", "The following are violations".
FOLLOWING = re.compile(r"\bfollowing\b(?!\s+(?:day|week|month|class|lecture|session|morning|term|quarter|semester|mon|tue|wed|thu|fri|sat|sun))", re.I)
SAYS_WHICH = re.compile(r"\b(?:not|no|never|don't|prohibited|forbidden|banned|unacceptable|violations?|misconduct|dishonest\w*|cheating|allowed|permitted|acceptable|okay)\b|금지|허용", re.I)
# A heading that says what what stands under it is; and a sentence that says so itself, and needs no heading's word for it.
HEADS_A_LIST = re.compile(r"\b(?:not (?:allowed|permitted|okay|ok|acceptable)|don'?ts|prohibited|forbidden|banned|unacceptable|violations?|misconduct|dishonest\w*|cheating|allowed|permitted|acceptable|okay)\b|금지|허용", re.I)
SAYS_ITSELF = re.compile(r"^\s*(?:you|students?|we|i|anyone|everyone|nobody|no one)\s+(?:\w+\s+)?(?:may|must|can|cannot|can't|should|are|have)\b|\b(?:is|are)\s+(?:not\s+|never\s+)?(?:allowed|permitted|fine|okay|ok|welcome|prohibited|forbidden|banned)\b", re.I)
# Tools that help one write are AI to a rule that says what may be done with them, and a spelling checker to any other line.
HELPERS = re.compile(r"\b(?:grammarly|quillbot)\b", re.I)
# A later paragraph of the same syllabus that speaks of them without naming them, and the sentence before a rule that says whose the work is.
THOSE = re.compile(r"\b(?:the|these|those|such|this|any of the) (?:same |kinds? of )?(?:tools?|assistants?|technolog\w+|bots?|programs?) (?:mentioned|described|named|listed|above|earlier|may|must|can|are|is|to|in|for)\b", re.I)
WHOSE = re.compile(r"\b(?:written by you|by yourself|your own (?:work|words|writing|code)|own work|individually|work alone)\b|본인이 직접", re.I)
# In one assignment's own words "use" is no sign of a rule: an essay may be about how AI is used.
TOLD = re.compile(r"\b(?:allow\w*|permit\w*|permission|prohibit\w*|forbid\w*|banned?|(?:may|must|can|should|do|are|is) not|never|cannot|can't|don't|you may|you can|own work|your own (?:work|words)|cite|acknowledge|disclos\w*|plagiari\w*|misconduct|"
                  r"without (?:the use of |using |any )?(?:generative |the help of )?(?:ai\b|chatgpt)|free to)\b|금지|허용|표절|인용|밝혀|허락", re.I)


def sentences(text: str) -> list[str]:
    held = INITIALS.sub(lambda name: name.group().replace(" ", "\u00a0"), str(text or ""))  # a name's full stops end no sentence
    return [one.replace("\u00a0", " ").strip() for one in re.split(r"(?<=[.!?])[ \t]+|\n+", held) if one.strip()]


def governs(line: str) -> bool:
    """Whether a list hangs from this line: it ends in a colon, speaks of the following, or says before a colon what is allowed or not."""
    return line.endswith(":") or bool(FOLLOWING.search(line)) or (":" in line and bool(SAYS_WHICH.search(line.split(":", 1)[0])))


def names_it(line: str, letters: bool = True) -> bool:
    """Whether a line speaks of AI, and not of a person with those letters. `letters` false: in this syllabus they stand for something else."""
    for hit in ABOUT.finditer(line):
        if re.sub(r"[.\s]", "", hit.group()) != "AI" or (letters and not INITIALS.match(line, hit.start())):  # the two letters by themselves
            return True
    return bool(HELPERS.search(line) and TOLD.search(line))


def pieces(blocks: list[dict]) -> list[tuple[bool, str]]:
    """A page's blocks as (whether it is a heading, its words). A short line of its own with no full stop is one, however it was set; and a
    list under a line that ends in a colon belongs to that line ("These are not okay:")."""
    out = []
    for block in blocks if isinstance(blocks, list) else []:
        line = markup.line_of(block)
        above = sentences(out[-1][1])[-1:] if out and not out[-1][0] else []
        if line and block.get("kind") == markup.ITEM and above and (above[0].endswith(":") or "\n" in out[-1][1] or FOLLOWING.search(above[0])):
            out[-1] = (False, f"{out[-1][1]}\n{line}")
        elif line:
            out.append((block.get("kind") == markup.HEAD or (block.get("kind") == markup.P and len(line) <= HEADING and not re.search(r"[.!?:,;]$", line)), line))
    return out


def lines_of(text: str) -> list[tuple[bool, str]]:
    """A file's words the same way. Its lines end where its page did, so they are joined until a sentence ends and something new begins."""
    out: list[tuple[bool, str]] = []
    held: list[str] = []

    def flush() -> None:
        if held:
            out.append((False, " ".join(held)))
            held.clear()

    rows = [" ".join(row.split()) for row in str(text or "").splitlines()]
    for at, row in enumerate(rows):
        if not row:
            flush()
            continue
        opens = not held or re.search(r"[.!?:]$", held[-1])
        after = next((one for one in rows[at + 1:] if one), "")
        if opens and len(row) <= HEADING and not re.search(r"[.!?:,;]$", row) and row[:1].isupper() and (not after or after[:1].isupper() or not after[:1].isalpha()):
            flush()
            out.append((True, row))
        else:
            held.append(row)
    flush()
    return out


def found(told: list[tuple[bool, str]], rule: re.Pattern = RULE, course: bool = True) -> list[str]:
    """The lines of a rule on AI, as they stand: in each paragraph that speaks of AI and of what may be done, the sentences from the
    first that names it to a few after the last; what stands under a heading that names it; and a later paragraph that says "these tools".
    `course`: the first line of all is the course's own name, which may be about AI and is no heading of a rule."""
    out: list[str] = []
    letters = not any(ANOTHER_AI.search(text) for _, text in told)
    under, over = 0, ""
    for at, (head, text) in enumerate(told):
        if head:
            under = UNDER if (at or not course) and names_it(text, letters) else 0
            over = text if HEADS_A_LIST.search(text) else ""  # "What is not allowed", over a list: without it the list says the opposite
            continue
        lines = sentences(text)
        named = [n for n, line in enumerate(lines) if names_it(line, letters) or (out and THOSE.search(line))]
        took: list[str] = []
        first = (named[0] - 1 if named[0] and WHOSE.search(lines[named[0] - 1]) else named[0]) if named else 0
        # What the list these lines are of hangs from goes with them: "Using ChatGPT to write your answers" alone reads as allowed, and
        # "ChatGPT" alone says nothing at all. A line that says itself what may be done needs no heading, which may be over other things.
        hangs = next((lines[n] for n in range(first - 1, -1, -1) if governs(lines[n])), "") if named else ""
        above = over if named and not SAYS_ITSELF.search(lines[named[0]]) else ""
        if named and any(rule.search(line) for line in [above, hangs, *lines[named[0]:named[-1] + 1 + NEAR]]):
            took = lines[first:] if "\n" in text else lines[first:named[-1] + 1 + AFTER]
            took = [*([above] if above else []), *([hangs] if hangs else []), *took]
        elif under and (under == UNDER or rule.search(text)):
            took = lines if "\n" in text else lines[:1 + AFTER]
        under = max(0, under - 1)
        out += [line[:MAX_LINE] for line in took if line[:MAX_LINE] not in out]
    return out[:MAX_LINES]


def named(told: list[tuple[bool, str]]) -> list[str]:
    """The first sentences that name AI at all, for a syllabus with no rule code can tell: a syllabus "doesn't say" only where it never does."""
    letters = not any(ANOTHER_AI.search(text) for _, text in told)
    return [line[:MAX_LINE] for _, text in told for line in sentences(text) if names_it(line, letters)][:MOST_NAMED]


def mark_of(lines: list[str]) -> str:
    return sha256("\n".join(" ".join(one.split()) for one in lines).encode("utf-8")).hexdigest()[:16] if lines else ""
