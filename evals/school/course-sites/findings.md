# Can Noir read a course's own website? (26 December 2026)

## Before it was designed

Tried before anything was designed. Public pages of courses at other schools, asked for once each with an honest name, after each site's robots.txt. None is a course of
the user's. Nothing was downloaded, and no page's words are kept here.

**Do they answer?** (`probe.py`, `probe.json`, 15 pages) 12 answered plainly with no sign-in. Three were one site that didn't answer in time. One of the 12 held no words
(it is drawn by a script), and of another the page reader Noir has made none, though the page has them: that has to be put right in the build.

**Can code read the dates?** (`dates.py`, `dates.json`, 10 pages) A strict rule: one table cell or one sentence names a piece of work, and there is one date alone for it.
- 44 dates were read, off five of the ten pages. Judged by eye against the lines they came from, all 44 are the right day.
- Two of the 44 have the wrong name: "Final presentations" and a "Final Project Poster Session" were each read as the final.
- 7 were passed over for having two dates or two pieces of work beside each other.
- Four of the other pages gave nothing by this rule, and one address was gone. So what is read is right far more often than it is complete.

What follows from it: Noir can say "the website lists these", with the page's own words beside each, and ask the user to look once. It can't say "that is all there is".
A page is split into questions only when an assignment leads to it: one schedule was split into four "questions" that are none.

Ten pages and one reader's eye. The rule was written before the pages were read, and not changed after.

## As built (the same day)

**The built reader on the ten pages** (`whole.py`, `whole.json`). It reads a page and the few it lists on its site that say when or how, and it knows the made-up term it was given.
39 dates came off six sites, every one right by eye against the line it came from. Fewer than the first try's 44, since what is no exam ("Final presentations") and what is another term's is now left out:
two sites were another term's and were told so. One site gave nothing, and one address is gone. `whole-first.json` is the same run before the last changes to the date reader: the same 39.

**The page the first reader made nothing of.** Its whole body has a class called "invisible", which a script takes off. A hiding class on the page itself now hides nothing of it; one on a part of it still does.

**What reading the code again found.** A listing with five busy sites took 1.8 seconds, and one is made at every look: names are now read once and rows gone through by course, 0.17 seconds. And a site's rules for
programs were not followed where it keeps them at another address, a longer pause it asks for was not kept, and an address with ".." in it reached a page those rules keep programs from.

**Planted faults** (`planted_faults.py`): 127 of 156 caught at first. Most of the 29 missed were safety rules that held with nothing to notice if they stopped. Each has a test now, but for two lines that did nothing and
were taken out. On the final code all 154 are caught: 153 in `planted_faults.log`, and the last in `planted_faults-again.log` once its test looked in the right place.

**What none of this shows**: which websites the user's own courses lead to, and whether their schedules are written in a way this rule reads.
