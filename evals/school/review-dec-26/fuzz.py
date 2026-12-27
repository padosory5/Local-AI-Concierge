"""Random pieces of the words these readers look for, put together badly: nothing may raise, and nothing may take long."""
import random, sys, time, traceback
from datetime import datetime, timezone, date
sys.path.insert(0, sys.argv[1])
from concierge.connections import markup, questions, dated, grading, ai_lines, finding, sorts, websites
from concierge import drafting, hand_in
rnd = random.Random(int(sys.argv[2])); NOW = datetime(2027,1,10,tzinfo=timezone.utc)
W = """Homework HW Quiz Midterm Final exam due Due: by Jan 19 | 1/19 | 24/7 | 2027 Winter 2027 Fall 2025 Past offerings: best 8 of 10 labs lowest dropped higher of two 40% 60% 100% ( ) , ; : . - – — “ ” ( [ { $ $5 $x^2$ \\( \\frac{1}{2} \\) ** *** `x**2` ``` ~~ # ## 1. 2) a) (b) Q1 Question 2 Part III Problem IV Before you hand it in You may NOT: The following: AI ChatGPT generative allowed never may use Scheme 1 Option B extended to moved cancelled week of Mondays Tue kips ksi 12.5 m³ × 8/24 = 5,000 ≈ then ∴ 3 ft + 4 ft = 8 ft C:\\Users\\name \\nabla \\n\\n | a | b | --- 한국 과제 1 마감""".split(" ")
T = ["p","li","ol","ul","td","tr","table","h2","span","div","s","strong","embed","iframe","font","pre","code","br","a","img","sub","sup"]
S = ["color:#fff","color: white; background:#7a0019","font-size:0","display:none","background: rgb(255 255 255 / 50%) none repeat","color:rgba(0,0,0,0)","text-decoration: line-through","font-weight:700","opacity:.01","background:url(x) red","left:-9999px","height:0;overflow:hidden",":;:;","color:"]
def text(n): return " ".join(rnd.choice(W) for _ in range(n))
def html(n):
    out=[]
    for _ in range(n):
        t=rnd.choice(T); k=rnd.random()
        out.append(f'<{t} style="{rnd.choice(S)}">' if k<.3 else f"<{t}>" if k<.6 else f"</{t}>" if k<.8 else "")
        out.append(text(rnd.randint(0,9)))
    return "".join(out)
runs = 0; worst = {}; bad = 0; end = time.time()+float(sys.argv[3])
def do(name, run):
    global bad
    at=time.perf_counter()
    try: got=run()
    except Exception:
        bad+=1
        if bad<6: print("RAISED", name); traceback.print_exc(limit=-3)
        return None
    took=time.perf_counter()-at
    if took>worst.get(name,0): worst[name]=took
    return got
while time.time()<end:
    runs+=1; h=html(rnd.randint(1,60)); t=text(rnd.randint(1,120)); lines="\n".join(text(rnd.randint(0,9)) for _ in range(rnd.randint(1,30)))
    b=do("blocks_of",lambda: markup.blocks_of(h,"https://a.example/x")) or []
    do("hidden",lambda:(markup.hidden_in(b),markup.without_hidden(b),markup.text_of(b))); do("split",lambda:questions.split(b)); do("split text",lambda:questions.split(markup.from_text(lines)))
    do("dated",lambda:dated.read([{"url":"https://a.example/x","title":text(4),"blocks":b}],NOW,rnd.choice([None,(date(2027,1,4),date(2027,3,26))])))
    do("named_on",lambda:dated.named_on([{"url":"","title":"","blocks":b}],"Homework 5"))
    do("weights",lambda:(grading.weights_in(b),grading.weights_in_text(lines),grading.schemes_in(b),grading.schemes_in_text(lines)))
    do("ai",lambda:(ai_lines.found(ai_lines.pieces(b)),ai_lines.found(ai_lines.lines_of(lines))))
    do("rules",lambda:websites.Rules(lines,"noiragents").allows("https://a.example/x/y?z"))
    n=text(rnd.randint(1,5)); m=text(rnd.randint(1,5))
    do("names",lambda:(sorts.sort_of(n,"",m),sorts.bare(n,"MATH 240"),finding.fit({"name":"BIO 201 A","full":n,"term":"Winter 2027","start":""},{"name":"BIO 201 "+m}),dated.same(n,m,True),questions.label_of(n,[m]),questions.is_under(n,m)))
    parts=[{"part":text(rnd.randint(0,2)),"answer":text(rnd.randint(0,60)).replace("| ","\n"),"rests_on":"","needs_from_you":"","unsure":False,"why_unsure":""} for _ in range(rnd.randint(1,4))]
    p=do("parts_of",lambda:drafting.parts_of({"parts":parts})) or []
    do("check",lambda:drafting.check(p,[("a",t)],[("b",lines)],[],[text(1) for _ in range(3)]))
    do("hand in",lambda:(lambda q:(hand_in.as_html(q),hand_in.as_text(q),hand_in.has_formulas(q)))(hand_in.pieces_of([{"text":x["answer"],"heading":x["part"]} for x in parts])))
print(runs,"rounds;",bad,"raised; slowest (s):",{k:round(v,3) for k,v in sorted(worst.items(),key=lambda x:-x[1])[:6]})
