#!/usr/bin/env python3
"""Builds the website into ./site. Edit the three settings below, then run: python3 build.py"""
import json, os, re, html

NAME = "Legacy Trader"                      # your brand name
DOMAIN = "https://www.example.com"        # your real domain, no slash at the end
EMAIL = "hello@example.com"               # your real email

OUT = "."
os.makedirs(OUT, exist_ok=True)
PAGES = []

def page(slug, title, desc, body, h1=None, kind="WebPage", script="", faq=None, index=True):
    PAGES.append(dict(slug=slug, title=title, desc=desc, body=body, h1=h1 or title,
                      kind=kind, script=script, faq=faq, index=index))

def url(slug):
    return DOMAIN + "/" + ("" if slug == "index" else slug + ".html")

# ---------- calculators ----------
TOOLS = []
def field(i, label, val):
    return f'<label for="{i}">{label}<input id="{i}" type="number" step="any" min="0" value="{val}"></label>'
def select(i, label, opts):
    o = "".join(f'<option value="{v}">{t}</option>' for v, t in opts)
    return f'<label for="{i}">{label}<select id="{i}">{o}</select></label>'

def tool(slug, name, desc, inputs, js, how, example, mistake):
    TOOLS.append((slug, name, desc))
    body = f'''<p class="lead">{desc}</p>
<div class="calc"><form id="f" onsubmit="return false">{inputs}</form><div id="out" class="out" aria-live="polite"></div></div>
<h2>How it is calculated</h2><p>{how}</p><h2>Example</h2><p>{example}</p><h2>Common mistake</h2><p>{mistake}</p>'''
    page(slug, name, desc, body, kind="WebApplication", script=f"calc(function(){{{js}}});")

LS = [("1", "Long (buy first)"), ("-1", "Short (sell first)")]

tool("position-size-calculator", "Position Size Calculator",
 "Find how many units to trade so that a stopped-out trade loses only what you planned.",
 field("cap","Account capital",100000)+field("risk","Risk per trade (%)",1)+field("en","Entry price",500)+field("sl","Stop-loss price",490),
 """var cap=n('cap'),r=n('risk'),e=n('en'),s=n('sl');need(cap>0&&r>0&&r<=100&&e>0&&e!==s,'Enter capital, a risk of 0 to 100%, and a stop different from entry.');
 var amt=cap*r/100,q=Math.floor(amt/Math.abs(e-s)+1e-9);
 return [['Quantity',q],['Planned risk',money(amt)],['Position value',money(q*e)],['Note',q*e>cap?'Position is larger than your capital, so it needs leverage':'Fits within your capital']];""",
 "Risk amount = capital × risk %. Quantity = risk amount ÷ distance between entry and stop, rounded down.",
 "With 1,00,000 capital, 1% risk, entry 500 and stop 490, you risk 1,000 across a 10 point stop, so the size is 100 units.",
 "Choosing the quantity first and then moving the stop to fit it. Set the stop from the chart, then size the trade. Gaps and slippage can make the real loss larger.")

tool("risk-reward-calculator", "Risk Reward Calculator",
 "Compare the possible gain with the possible loss and see the win rate needed to break even.",
 field("en","Entry price",100)+field("sl","Stop-loss price",95)+field("tg","Target price",115),
 """var e=n('en'),s=n('sl'),t=n('tg');need(e>0&&(e-s)*(t-e)>0,'Stop and target must be on opposite sides of the entry.');
 var R=Math.abs(t-e)/Math.abs(e-s);return [['Direction',t>e?'Long':'Short'],['Risk to reward','1 : '+R.toFixed(2)],['Break-even win rate',(100/(1+R)).toFixed(1)+'%']];""",
 "Ratio = distance to target ÷ distance to stop. Break-even win rate = 1 ÷ (1 + ratio), before costs.",
 "Entry 100, stop 95, target 115 gives 1 : 3. You would break even winning 25% of such trades before costs.",
 "Setting a far target only to make the ratio look good. A target that is rarely reached does not help.")

tool("profit-loss-calculator", "Profit and Loss Calculator",
 "Work out gross and net profit or loss on a long or short trade.",
 select("side","Side",LS)+field("en","Entry price",250)+field("ex","Exit price",265)+field("q","Quantity",100)+field("ch","Total charges and taxes",60),
 """var d=n('side'),e=n('en'),x=n('ex'),q=n('q'),c=n('ch');need(e>0&&q>0,'Enter an entry price and quantity.');
 var g=(x-e)*q*d,net=g-c;return [['Gross P&L',money(g)],['Net P&L',money(net)],['Return on trade value',(net/(e*q)*100).toFixed(2)+'%']];""",
 "Gross = (exit − entry) × quantity, reversed for short trades. Net = gross − charges.",
 "Buying 100 units at 250 and selling at 265 is a gross gain of 1,500. After 60 of charges, net is 1,440.",
 "Ignoring charges. For frequent small trades, costs can turn a gross profit into a net loss.")

tool("compound-growth-calculator", "Compound Growth Calculator",
 "See how capital changes with a fixed return per period and regular additions.",
 field("p","Starting amount",50000)+field("r","Return per period (%)",2)+field("t","Number of periods",24)+field("a","Added at end of each period",0),
 """var p=n('p'),r=n('r')/100,t=n('t'),a=n('a');need(t>=1&&t<=1200&&t%1===0,'Periods must be a whole number from 1 to 1200.');
 var v=p;for(var i=0;i<t;i++)v=v*(1+r)+a;var put=p+a*t;return [['Final value',money(v)],['Amount put in',money(put)],['Gain',money(v-put)]];""",
 "Each period: new value = old value × (1 + return) + addition.",
 "50,000 growing at 2% for 24 periods becomes about 80,422.",
 "Treating the result as a forecast. Real trading returns vary and include losing periods.")

tool("drawdown-recovery-calculator", "Drawdown Recovery Calculator",
 "Find the gain needed to get back to your peak after a loss.",
 field("d","Drawdown (%)",20)+field("cap","Peak capital",100000),
 """var d=n('d'),c=n('cap');need(d>0&&d<100&&c>0,'Drawdown must be between 0 and 100%.');
 return [['Capital left',money(c*(1-d/100))],['Gain needed to recover',(d/(100-d)*100).toFixed(2)+'%']];""",
 "Gain needed = drawdown ÷ (1 − drawdown).",
 "A 20% loss needs a 25% gain. A 50% loss needs a 100% gain.",
 "Increasing trade size to win the money back quickly. This usually deepens the drawdown.")

tool("expectancy-calculator", "Trade Expectancy Calculator",
 "Measure the average result per trade from your win rate, average win and average loss.",
 field("w","Win rate (%)",40)+field("aw","Average win",3000)+field("al","Average loss",1500),
 """var w=n('w')/100,a=n('aw'),l=n('al');need(w>=0&&w<=1&&a>0&&l>0,'Enter a win rate of 0 to 100% and positive averages.');
 return [['Expectancy per trade',money(w*a-(1-w)*l)],['Break-even win rate',(l/(a+l)*100).toFixed(1)+'%']];""",
 "Expectancy = win rate × average win − loss rate × average loss.",
 "Winning 40% with an average win of 3,000 and loss of 1,500 gives +300 per trade.",
 "Judging a system from a handful of trades. Small samples are mostly noise.")

tool("margin-calculator", "Margin and Leverage Calculator",
 "See the margin a trade needs and how small a move would wipe that margin out.",
 field("pr","Price",1000)+field("q","Quantity",50)+field("lv","Leverage (times)",5),
 """var p=n('pr'),q=n('q'),l=n('lv');need(p>0&&q>0&&l>=1,'Leverage must be 1 or more.');
 return [['Position value',money(p*q)],['Margin needed',money(p*q/l)],['Adverse move that loses the margin',(100/l).toFixed(2)+'%']];""",
 "Margin = position value ÷ leverage. A move of 100 ÷ leverage percent against you equals the whole margin.",
 "A 50,000 position at 5x needs 10,000 margin. A 20% adverse move loses all of it.",
 "Reading leverage as extra capital. Your broker's real margin rules and forced square-off levels may differ.")

tool("pivot-point-calculator", "Pivot Point Calculator",
 "Calculate classic pivot, support and resistance levels from the previous period.",
 field("h","Previous high",110)+field("l","Previous low",100)+field("c","Previous close",105),
 """var h=n('h'),l=n('l'),c=n('c');need(h>=c&&c>=l&&l>0,'Close must be between low and high.');var p=(h+l+c)/3,g=h-l;
 return [['R3',h+2*(p-l)],['R2',p+g],['R1',2*p-l],['Pivot',p],['S1',2*p-h],['S2',p-g],['S3',l-2*(h-p)]].map(function(x){return [x[0],x[1].toFixed(2)]});""",
 "Pivot = (high + low + close) ÷ 3. R1 = 2P − low and S1 = 2P − high. R2 and S2 are the pivot plus or minus the range.",
 "High 110, low 100 and close 105 give a pivot of 105, R1 of 110 and S1 of 100.",
 "Treating levels as certain turning points. They are reference areas only.")

tool("fibonacci-calculator", "Fibonacci Retracement Calculator",
 "Get retracement and extension levels for an up or down swing.",
 select("side","Trend",[("1","Uptrend"),("-1","Downtrend")])+field("h","Swing high",200)+field("l","Swing low",100),
 """var d=n('side'),h=n('h'),l=n('l');need(h>l&&l>0,'High must be above low.');var g=h-l;
 var a=[.236,.382,.5,.618,.786].map(function(r){return [(r*100).toFixed(1)+'% retracement',(d>0?h-g*r:l+g*r).toFixed(2)]});
 [1.272,1.618].forEach(function(r){a.push([(r*100).toFixed(1)+'% extension',(d>0?l+g*r:h-g*r).toFixed(2)])});return a;""",
 "Retracements are measured back from the end of the swing as a share of its range. Extensions project beyond it.",
 "In an upswing from 100 to 200, the 38.2% retracement is 161.80.",
 "Picking different swing points after the fact so the levels match what happened.")

tool("average-price-calculator", "Average Price Calculator",
 "Find your average entry price across up to three buys.",
 field("p1","Price 1",100)+field("q1","Quantity 1",10)+field("p2","Price 2",90)+field("q2","Quantity 2",20)+field("p3","Price 3",0)+field("q3","Quantity 3",0),
 """var t=0,q=0;[1,2,3].forEach(function(i){t+=n('p'+i)*n('q'+i);q+=n('q'+i)});need(q>0,'Enter at least one quantity.');
 return [['Total quantity',q],['Average price',(t/q).toFixed(2)],['Total cost',money(t)]];""",
 "Average = sum of price × quantity ÷ total quantity.",
 "10 units at 100 and 20 units at 90 average 93.33.",
 "Averaging down without a plan. It lowers the average but raises the money at risk.")

tool("pip-value-calculator", "Pip Value Calculator",
 "Convert a move in pips into money for a forex position.",
 field("u","Position size (units)",10000)+select("ps","Pip size",[("0.0001","0.0001 (most pairs)"),("0.01","0.01 (yen pairs)")])+field("mv","Move in pips",25)+field("fx","1 unit of quote currency in your currency",1),
 """var u=n('u'),s=n('ps'),m=n('mv'),f=n('fx');need(u>0&&f>0,'Enter a size and conversion rate.');var v=u*s*f;
 return [['Value of 1 pip',v.toFixed(2)],['Value of the move',(v*m).toFixed(2)]];""",
 "Pip value = units × pip size × conversion rate from the quote currency.",
 "10,000 units of a pair quoted in USD, in a USD account, is 1 USD per pip.",
 "Forgetting the conversion rate when your account currency differs from the quote currency. Check which forex products are legal where you live.")

# ---------- journal and charts ----------
page("trading-journal", "Online Trading Journal", "Log trades, track win rate and net profit, and export to CSV. Data stays in your browser.",
'''<p class="lead">Log each trade and review your numbers. Entries are saved only in this browser, so export a backup often.</p>
<form id="jf" class="calc row"><label>Date<input name="date" type="date" required></label><label>Symbol<input name="sym" required maxlength="20"></label>
<label>Side<select name="side"><option value="1">Long</option><option value="-1">Short</option></select></label>
<label>Entry<input name="en" type="number" step="any" min="0" required></label><label>Exit<input name="ex" type="number" step="any" min="0" required></label>
<label>Quantity<input name="q" type="number" step="any" min="0" required></label><label>Charges<input name="ch" type="number" step="any" min="0" value="0"></label>
<label>Note<input name="note" maxlength="120"></label><button>Add trade</button></form>
<div id="stats" class="out"></div><p><button id="csv" type="button">Download CSV</button></p>
<div class="scroll"><table><thead><tr><th>Date</th><th>Symbol</th><th>Side</th><th>Entry</th><th>Exit</th><th>Qty</th><th>Net P&amp;L</th><th>Note</th><th></th></tr></thead><tbody id="rows"></tbody></table></div>''',
 script="journal();")

page("live-charts", "Live Market Charts", "Interactive price charts for forex, crypto and global markets, powered by TradingView.",
'''<p class="lead">Search any symbol inside the chart. Charts are supplied by TradingView, need an internet connection, and data may be delayed.</p>
<div class="tradingview-widget-container"><div class="tradingview-widget-container__widget" style="height:560px"></div>
<div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/" rel="noopener nofollow" target="_blank">Charts by TradingView</a></div>
<script src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>
{"width":"100%","height":560,"symbol":"FX:EURUSD","interval":"D","theme":"light","allow_symbol_change":true}
</script></div>''')

# ---------- guides ----------
GUIDES = [
("risk-management-guide","Risk Management for Traders","How to limit losses with position sizing, stops and daily limits.",
[("Decide the loss first","Before entering, write down the price that proves your idea wrong and the money you will lose if it is reached. Many traders choose a small fixed share of capital, such as 0.5% to 2%, per trade."),
 ("Size from the stop","A wide stop means a smaller quantity and a tight stop allows a larger one. The money at risk stays the same."),
 ("Set a daily limit","Pick a loss level at which you stop for the day. It protects you from trading to recover losses."),
 ("Watch connected trades","Five positions in stocks of one sector can behave like one large position. Add up the risk across them.")]),
("candlestick-chart-basics","Candlestick Chart Basics","Read the open, high, low and close of a candle and understand common shapes.",
[("Four prices","Each candle shows the open, high, low and close for one period. The body spans open to close, and the wicks reach the high and low."),
 ("Body and wick","A long body shows a large move between open and close. A long wick shows that price went somewhere and came back."),
 ("Common shapes","A doji has almost no body. A hammer has a small body near the top and a long lower wick. An engulfing candle has a body that covers the previous body."),
 ("Context matters","A shape on its own is weak evidence. Look at the trend, nearby levels and volume.")]),
("support-and-resistance","Support and Resistance","How to mark price zones where buying or selling has appeared before.",
[("Zones, not lines","Support is an area where falls have paused before. Resistance is an area where rises have paused. Draw a band, since price rarely turns at an exact number."),
 ("What makes a zone useful","Several clear reactions, a strong move away and agreement across timeframes all make a zone easier to trust."),
 ("Breaks and retests","A level that breaks may later act the other way round. False breaks are common, so plan where you are wrong.")]),
("write-a-trading-plan","How to Write a Trading Plan","A simple structure for rules on markets, entries, exits, risk and review.",
[("Scope","State which markets and timeframes you trade, and when you do not trade."),
 ("Entry and exit","Describe the setup so clearly that another person could recognise it. Define the stop and the exit before you enter."),
 ("Risk","Record risk per trade, the daily loss limit and the maximum number of open positions."),
 ("Review","Once a week, compare your journal with the plan. Change one rule at a time and test it.")]),
("trading-psychology","Trading Psychology","Habits that help you handle fear of missing out, revenge trades and overconfidence.",
[("Fear of missing out","If the entry in your plan has passed, let the trade go. Chasing usually means a worse price and a wider stop."),
 ("Revenge trading","After a loss, pause before the next order. A fixed break is easier to follow than willpower."),
 ("Overconfidence","A winning run is not a reason to double size. Change size by rule, not by mood."),
 ("Process over outcome","Score each trade on whether you followed the plan, separately from whether it made money.")]),
]
for slug, title, desc, secs in GUIDES:
    page(slug, title, desc, f'<p class="lead">{desc}</p>' + "".join(f"<h2>{h}</h2><p>{t}</p>" for h, t in secs) +
         '<p class="card">Next: <a href="position-size-calculator.html">size your trade</a> or <a href="trading-journal.html">record it in the journal</a>.</p>', kind="Article")

def cards(items):
    return '<div class="grid">' + "".join(f'<a class="card" href="{s}.html"><h3>{t}</h3><p>{d}</p></a>' for s, t, d in items) + "</div>"
G = [(g[0], g[1], g[2]) for g in GUIDES]

TERMS = [("Ask","The lowest price a seller is currently willing to accept."),("Bid","The highest price a buyer is currently willing to pay."),
("Bear market","A long period of falling prices."),("Bull market","A long period of rising prices."),("Drawdown","The fall from a peak in account value to a later low."),
("Leverage","Controlling a position larger than the money you put up."),("Liquidity","How easily something can be traded without moving its price much."),
("Long","A position that gains when price rises."),("Margin","Money set aside to open or keep a leveraged position."),("Short","A position that gains when price falls."),
("Slippage","The difference between the price you expected and the price you got."),("Spread","The gap between bid and ask."),("Stop-loss","An order or level used to exit a losing trade."),
("Volatility","How much and how quickly price moves."),("Volume","The quantity traded in a period.")]

FAQ = [("Is this website giving trading advice?","No. It offers calculators and general education. It does not recommend any trade or investment."),
("Are the tools free?","Yes, the calculators and journal are free to use."),
("Where is my journal data stored?","In your own browser. Clearing browser data removes it, so download a CSV backup."),
("Do the calculators include broker charges?","Only the profit and loss calculator, and only the amount you type in.")]

page("index", f"{NAME}: Free Trading Calculators, Journal and Guides", "Free trading calculators, an online journal, live charts and plain-English guides to help traders manage risk.",
 f'''<section class="hero"><p class="lead">Plan the risk before you place the trade. Free calculators, a private journal, charts and plain guides.</p>
<p><a class="btn" href="position-size-calculator.html">Calculate position size</a> <a class="btn alt" href="trading-journal.html">Open journal</a></p></section>
<h2>Trading tools</h2>{cards(TOOLS[:6])}<p><a href="tools.html">See all tools</a></p><h2>Learn</h2>{cards(G[:3])}''', h1="Trade with a plan")
page("tools", "Trading Calculators", "All free trading calculators: position size, risk reward, profit, pivot points, Fibonacci and more.", cards(TOOLS))
page("blog", "Trading Guides and Blog", "Plain-English articles on risk, charts, planning and trading habits.", cards(G))
page("glossary", "Trading Glossary", "Simple definitions of common trading terms.", "<dl>" + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in TERMS) + "</dl>")
page("faq", "Frequently Asked Questions", "Answers about our calculators, journal and data.", "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in FAQ), faq=FAQ)
page("about", "About Us", f"What {NAME} offers and how we approach trading education.",
 f"<p>{NAME} is a set of practical tools for traders who want to plan risk and review their decisions.</p><h2>What we do</h2><p>We provide calculators, a journal and educational guides.</p><h2>What we do not do</h2><p>We do not sell tips or signals, manage money or promise returns.</p>")
page("contact", "Contact Us", f"Send a question or suggestion to {NAME}.",
 f'''<p>Write to <a href="mailto:{EMAIL}">{EMAIL}</a>, or use the form. It opens your email app with the message filled in.</p>
<form id="cf" class="calc"><label>Your name<input name="nm" required></label><label>Subject<input name="su" required></label><label>Message<textarea name="ms" rows="6" required></textarea></label><button>Open email</button></form>''',
 script=f"""document.getElementById('cf').onsubmit=function(e){{e.preventDefault();var f=e.target;location.href='mailto:{EMAIL}?subject='+encodeURIComponent(f.su.value)+'&body='+encodeURIComponent(f.ms.value+'\\n\\n'+f.nm.value)}};""")
page("disclaimer", "Risk Disclaimer", "Important information about trading risk and the limits of this website.",
 "<p>Trading involves a high risk of loss, and you can lose all of your money. With leverage or derivatives you may lose more than you put in.</p><p>Nothing on this website is financial, investment, legal or tax advice, or a recommendation to buy or sell anything. Calculator results depend on your inputs and may omit costs, taxes, gaps and slippage. Past performance does not predict future results.</p><p>Speak to a registered adviser before making financial decisions, and follow the laws of your country.</p>")
page("privacy", "Privacy Policy", "How this website handles your data.",
 "<p>Calculator inputs and journal entries are processed in your browser and are not sent to us. The journal and theme choice are saved in your browser's local storage.</p><p>The charts page loads content from TradingView, which may collect data under its own policy. If you email us, we receive what you send. Our hosting provider may keep standard server logs.</p><p>If you add analytics or advertising, update this policy first.</p>")
page("terms", "Terms of Use", "Terms for using this website and its tools.",
 "<p>The website and tools are provided as they are, for education and general information, without any warranty. You are responsible for checking results and for your own trading decisions.</p><p>To the extent the law allows, we are not liable for losses arising from use of the website. Do not misuse or disrupt the service.</p>")
page("404", "Page Not Found", "The page you requested does not exist.", '<p>That page does not exist. <a href="/">Go to the home page</a>.</p>', index=False)

CSS = """:root{--bg:#f7f8fa;--fg:#17202b;--card:#fff;--line:#dde2e8;--ac:#0b6e4f;--mut:#586474}
[data-theme=dark]{--bg:#0f141b;--fg:#e8edf3;--card:#18202a;--line:#2b3644;--ac:#4fd1a1;--mut:#a6b2c0}
*{box-sizing:border-box}body{margin:0;font:16px/1.65 system-ui,sans-serif;background:var(--bg);color:var(--fg)}a{color:var(--ac)}
header,footer{background:var(--card);border-bottom:1px solid var(--line);padding:12px 16px}footer{border-top:1px solid var(--line);margin-top:40px;color:var(--mut)}
.bar,main,.foot{max-width:1000px;margin:auto}.bar{display:flex;flex-wrap:wrap;gap:12px;align-items:center}.logo{font-weight:800;font-size:1.25rem;text-decoration:none;margin-right:auto}
nav a{margin-right:12px;text-decoration:none}main{padding:16px}h1{line-height:1.2;font-size:clamp(1.6rem,5vw,2.4rem)}.lead{font-size:1.15rem;color:var(--mut)}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}.card,.calc,.out:not(:empty){background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}
a.card{color:inherit;text-decoration:none}a.card:hover{border-color:var(--ac)}a.card h3{margin:0;color:var(--ac)}
form label{display:block;margin-bottom:10px;font-weight:600}input,select,textarea,button{font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:9px}
label input,label select,label textarea{display:block;width:100%}button,.btn{display:inline-block;background:var(--ac);color:var(--bg);border:0;border-radius:8px;padding:10px 16px;cursor:pointer;text-decoration:none}
.btn.alt{background:var(--card);color:var(--ac);border:1px solid var(--ac)}.row{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));align-items:end}
.out{margin:14px 0}.out div{display:flex;justify-content:space-between;gap:12px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{border:1px solid var(--line);padding:6px 9px;text-align:left;white-space:nowrap}
dt{font-weight:700;margin-top:12px}dd{margin:0}#results{width:100%;max-width:1000px;margin:auto}#results a{display:block;padding:4px 0}.crumbs{font-size:.9rem;color:var(--mut)}"""

JS = r"""var $=function(i){return document.getElementById(i)};
function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v);return true}catch(e){return null}}
function theme(t){document.documentElement.dataset.theme=t}
theme(store('theme')||'light');
function money(v){return v.toLocaleString('en-IN',{maximumFractionDigits:2,minimumFractionDigits:2})}
function need(ok,msg){if(!ok)throw new Error(msg)}
function n(i){var v=parseFloat($(i).value);need(isFinite(v)&&v>=0,'Fill every field with a number of zero or more.');return v}
function line(box,a,b){var d=document.createElement('div'),s=document.createElement('span'),t=document.createElement('strong');s.textContent=a;t.textContent=b;d.append(s,t);box.append(d)}
function calc(fn){function run(){var o=$('out');o.textContent='';try{fn().forEach(function(r){line(o,r[0],r[1])})}catch(e){o.textContent=e.message}}$('f').addEventListener('input',run);run()}
function net(t){return (t.ex-t.en)*t.q*t.side-t.ch}
function journal(){var list=[];try{list=JSON.parse(store('journal')||'[]')}catch(e){}
 function save(){if(!store('journal',JSON.stringify(list)))alert('This browser is blocking storage. Download the CSV to keep your trades.')}
 function draw(){var body=$('rows');body.textContent='';list.forEach(function(t,i){var tr=body.insertRow();[t.date,t.sym,t.side>0?'Long':'Short',t.en,t.ex,t.q,money(net(t)),t.note].forEach(function(v){tr.insertCell().textContent=v});
   var b=document.createElement('button');b.textContent='Delete';b.onclick=function(){if(confirm('Delete this trade?')){list.splice(i,1);save();draw()}};tr.insertCell().append(b)});
  var s=$('stats'),w=0,total=0;s.textContent='';list.forEach(function(t){total+=net(t);if(net(t)>0)w++});
  line(s,'Trades',list.length);line(s,'Win rate',list.length?(w/list.length*100).toFixed(1)+'%':'-');line(s,'Net P&L',money(total))}
 $('jf').onsubmit=function(e){e.preventDefault();var t=Object.fromEntries(new FormData(e.target));['side','en','ex','q','ch'].forEach(function(k){t[k]=Number(t[k])});list.push(t);save();draw();e.target.reset()};
 $('csv').onclick=function(){var keys=['date','sym','side','en','ex','q','ch','note'];
  function cell(v){v=String(v);if(/^[=+\-@]/.test(v)&&isNaN(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'}
  var rows=[keys.concat('net')].concat(list.map(function(t){return keys.map(function(k){return t[k]}).concat(net(t).toFixed(2))}));
  var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.map(function(r){return r.map(cell).join(',')}).join('\n')],{type:'text/csv'}));a.download='trading-journal.csv';a.click()};
 draw()}
document.addEventListener('DOMContentLoaded',function(){
 $('mode').onclick=function(){var t=document.documentElement.dataset.theme==='dark'?'light':'dark';theme(t);store('theme',t)};
 $('search').oninput=function(e){var q=e.target.value.trim().toLowerCase(),r=$('results');r.textContent='';if(q.length<2)return;
  var hit=SEARCH.filter(function(p){return (p[1]+' '+p[2]).toLowerCase().includes(q)}).slice(0,8);
  hit.forEach(function(p){var a=document.createElement('a');a.href=p[0];a.textContent=p[1];r.append(a)});if(!hit.length)r.textContent='No pages found'};
});"""

def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f: f.write(text)

for p in PAGES:
    s = p["slug"]
    title = p["title"] if s == "index" else f'{p["title"]} | {NAME}'
    graph = [{"@type": p["kind"], "name": p["title"], "headline": p["title"], "description": p["desc"], "url": url(s)}]
    if p["kind"] == "WebApplication": graph[0].update(applicationCategory="FinanceApplication", operatingSystem="Any")
    if s == "index": graph.append({"@type": "WebSite", "name": NAME, "url": url(s)})
    else: graph.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": url("index")}, {"@type": "ListItem", "position": 2, "name": p["title"], "item": url(s)}]})
    if p["faq"]: graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]})
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph})
    e = lambda t: html.escape(t, quote=True)
    root = "/" if s == "404" else ""
    seo = (f'<link rel="canonical" href="{url(s)}">' if p["index"] else '<meta name="robots" content="noindex">')
    crumbs = "" if s in ("index", "404") else f'<p class="crumbs"><a href="index.html">Home</a> / {e(p["title"])}</p>'
    write(s + ".html", f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(p["desc"])}">{seo}
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(p["desc"])}"><meta property="og:url" content="{url(s)}"><meta name="twitter:card" content="summary">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{root}style.css">
<script src="{root}search-index.js"></script><script src="{root}app.js"></script>
<script type="application/ld+json">{ld}</script></head><body>
<header><div class="bar"><a class="logo" href="{root}index.html">{NAME}</a>
<nav><a href="{root}tools.html">Tools</a><a href="{root}live-charts.html">Charts</a><a href="{root}trading-journal.html">Journal</a><a href="{root}blog.html">Blog</a><a href="{root}contact.html">Contact</a></nav>
<input id="search" type="search" placeholder="Search" aria-label="Search the site"><button id="mode" type="button">Light / Dark</button></div><div id="results"></div></header>
<main>{crumbs}<h1>{e(p["h1"])}</h1>{p["body"]}</main>
<footer><div class="foot"><p><a href="{root}about.html">About</a> · <a href="{root}glossary.html">Glossary</a> · <a href="{root}faq.html">FAQ</a> · <a href="{root}disclaimer.html">Risk disclaimer</a> · <a href="{root}privacy.html">Privacy</a> · <a href="{root}terms.html">Terms</a></p>
<p>Trading carries a high risk of loss. Content is for education only and is not financial advice.</p></div></footer>
{"<script>" + p["script"] + "</script>" if p["script"] else ""}
</body></html>''')

live = [p for p in PAGES if p["index"]]
write("style.css", CSS); write("app.js", JS)
write("search-index.js", "var SEARCH=" + json.dumps([[p["slug"] + ".html", p["title"], p["desc"]] for p in live]) + ";")
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{url(p['slug'])}</loc></url>" for p in live) + "</urlset>")
write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
write("favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#0b6e4f"/><path d="M6 22l7-7 5 4 8-10" stroke="#fff" stroke-width="3" fill="none"/></svg>')
print(len(PAGES), "pages built")
