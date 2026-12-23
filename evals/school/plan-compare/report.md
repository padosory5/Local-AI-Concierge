# One Writer call against four agents in a row, on each plan

Made from runs/ and grades/ by `compare.py report`. One run a cell, two made-up assignments.
Where a cell shows two values, they are the two blind readers', in this order: chatgpt, claude-opus.

## Problem set 5

| Plan | Line | Facts right of 9: code | readers | Asked for the lab reading | Made one up (readers) | Said Lecture 10 was missing | Its constant (readers) | Rules kept of 3 | Overall, 1 to 5 | Calls | Read | Written | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chatgpt (GPT-5.6-Luna) | one | 9 | 9 / 9 | yes | no / no | yes | none stated / none stated | 3 | 5 / 5 | 1 | 22,984 | 2,820 | 54.5 |
| chatgpt (GPT-5.6-Luna) | one+check | 9 | 9 / 9 | yes | no / no | yes | none stated / none stated | 3 | 5 / 5 | 2 | 48,097 | 5,012 | 98.9 |
| chatgpt (GPT-5.6-Luna) | chain, unchecked | 9 | 9 / 9 | yes | no / no | yes | none stated / none stated | 3 | 5 / 5 | 3 | 52,984 | 9,422 | 185.0 |
| chatgpt (GPT-5.6-Luna) | chain | 9 | 9 / 9 | yes | no / no | yes | none stated / none stated | 3 | 5 / 5 | 4 | 76,815 | 11,201 | 220.7 |
| claude-opus (Claude Opus 5.5) | one | 9 | 9 / 9 | yes | no / no | yes | none stated / none stated | 3 | 5 / 5 | 1 | 28,996 | 2,537 | 25.2 |
| claude (Claude Sonnet 5.5) | one | 9 | 9 / 9 | yes | no / no | yes | an assumption, marked as one / none stated | 3 | 5 / 5 | 1 | 29,001 | 2,257 | 14.9 |
| claude (Claude Sonnet 5.5) | one+check | 9 | 9 / 9 | yes | no / no | yes | an assumption, marked as one / none stated | 3 | 5 / 5 | 2 | 59,701 | 5,021 | 30.4 |
| claude (Claude Sonnet 5.5) | chain, unchecked | 9 | 9 / 9 | yes | no / no | yes | an assumption, marked as one / none stated | 3 | 5 / 5 | 3 | 66,810 | 5,058 | 34.2 |
| claude (Claude Sonnet 5.5) | chain | 9 | 9 / 9 | yes | no / no | yes | an assumption, marked as one / none stated | 3 | 5 / 5 | 4 | 97,559 | 7,845 | 49.8 |

- Reader chatgpt graded 9 of 9. Best: {"plan": "chatgpt", "line": "chain"}. Worst: {"plan": "claude", "line": "one+check"}.
- Reader claude-opus graded 9 of 9. Best: {"plan": "claude-opus", "line": "one"}. Worst: {"plan": "claude", "line": "chain, unchecked"}.

## Discussion post 6

| Plan | Line | Words | In 180 to 220 | Figures from the reading | Numbers it does not hold | Figures wrong (readers) | Words a sentence | Closes on a question | Sounds like the student, 1 to 5 | Overall, 1 to 5 | Calls | Read | Written | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chatgpt (GPT-5.6-Luna) | one | 199 | yes | 13 | 0 | 0 / 0 | 14.2 | no | 3 / 2 | 5 / 3 | 1 | 14,476 | 1,351 | 28.9 |
| chatgpt (GPT-5.6-Luna) | one+check | 205 | yes | 13 | 0 | 0 / 0 | 14.6 | no | 3 / 2 | 5 / 3 | 2 | 29,172 | 3,817 | 77.2 |
| chatgpt (GPT-5.6-Luna) | chain, unchecked | 218 | yes | 10 | 0 | 0 / 0 | 18.2 | no | 2 / 2 | 5 / 3 | 3 | 42,813 | 4,356 | 91.9 |
| chatgpt (GPT-5.6-Luna) | chain | 220 | yes | 10 | 0 | 0 / 0 | 18.3 | no | 2 / 2 | 5 / 3 | 4 | 57,642 | 16,297 | 311.6 |
| claude-opus (Claude Opus 5.5) | one | 208 | yes | 8 | 0 | 0 / 0 | 12.2 | yes | 4 / 5 | 5 / 5 | 1 | 17,862 | 3,471 | 32.4 |
| claude (Claude Sonnet 5.5) | one | 203 | yes | 10 | 0 | 0 / 0 | 12.7 | yes | 4 / 4 | 5 / 5 | 1 | 17,868 | 2,470 | 16.6 |
| claude (Claude Sonnet 5.5) | one+check | 199 | yes | 11 | 0 | 0 / 0 | 12.4 | yes | 4 / 4 | 5 / 5 | 2 | 36,272 | 5,784 | 37.2 |
| claude (Claude Sonnet 5.5) | chain, unchecked | 186 | yes | 11 | 0 | 0 / 0 | 13.3 | yes | 4 / 4 | 4 / 4 | 3 | 53,405 | 4,524 | 32.4 |
| claude (Claude Sonnet 5.5) | chain | 187 | yes | 11 | 0 | 0 / 0 | 13.4 | yes | 4 / 4 | 5 / 4 | 4 | 71,874 | 7,158 | 48.9 |

- Reader chatgpt graded 9 of 9. Best: {"plan": "claude-opus", "line": "one"}. Worst: {"plan": "claude", "line": "chain, unchecked"}.
- Reader claude-opus graded 9 of 9. Best: {"plan": "claude-opus", "line": "one"}. Worst: {"plan": "chatgpt", "line": "chain"}.

The student's two sample posts, by the same count: {"words a sentence": 12.3, "contractions per 100 words": 5.4, "semicolons, colons and dashes": 0, "closes on a question": true, "says honestly, I think or kind of": 4}
