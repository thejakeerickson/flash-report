# Flash Report

A working template for the daily flash report I run for my CFO clients.

Fork it. Replace the sample data with yours. Render a PDF that shows you yesterday's revenue, how it compared to the same day last year, where you are month-to-date, and which numbers are running outside their normal range.

The version I built for one client pulls their POS data at 5am, parses it, renders the flash, and drafts the email before they wake up. They open it with their morning coffee and walk in already knowing what's working and what isn't.

This repo gives you the template, the math, and the structure. You bring the data.

---

## What's in here

```
flash-report/
├── README.md                          ← you're here
├── templates/
│   └── daily_flash.html               ← the visual template (Jinja2 + CSS)
├── src/
│   ├── render.py                      ← reads JSON, renders PDF
│   └── sample_data.json               ← fake company so it runs out of the box
├── examples/
│   └── sample_flash.pdf               ← what the rendered output looks like
├── docs/
│   ├── adapting_to_your_business.md   ← how to remap this for any industry
│   └── no_api_options.md              ← what to do if your system has no API yet
├── requirements.txt
└── LICENSE                            ← MIT, use it however
```

---

## Run it right now

```bash
git clone <this repo>
cd flash-report
pip install -r requirements.txt
python src/render.py
open examples/sample_flash.pdf
```

You need Python 3.8+ and Google Chrome installed locally. That's it.

The script reads `src/sample_data.json`, renders the template, and produces a 2-page PDF for "Northside Co." at `examples/sample_flash.pdf`. Open it. That's the artifact.

---

## The 7 numbers on the report

The flash shows seven things, in this order, on purpose:

1. **Yesterday's hero number** (revenue, or whatever your top-line metric is) with same-day-of-week last-year comparison
2. **Breakdown by segment** (location, project, salesperson, product line)
3. **Month-to-date actual** with year-over-year comparison
4. **Projected month-end** based on current run rate, vs last month and vs same month last year
5. **Variance indicators**: five operational ratios that should sit in a band, colored green/yellow/red against their target
6. **Composition detail** for the largest segment (channel mix, labor breakdown, whatever matters)
7. **Last 7 days trend** as a bar chart

Page 1 is what the owner reads with their coffee. Page 2 is what they look at when something on page 1 looks off.

---

## Why same-day-of-week, not same-date

The biggest mistake operators make with year-over-year comparisons is comparing May 11 this year to May 11 last year.

May 11, 2026 was a Monday. May 11, 2025 was a Sunday. Sunday revenue in most businesses is 1.5-2x Monday revenue. Comparing them tells you nothing about whether your business is growing or shrinking. It tells you a Sunday is bigger than a Monday.

The right comparison is May 11, 2026 (Monday) vs **Mon 5/12/25**. Same day of week, ±1 day on the calendar. That's apples to apples.

The sample data and `render.py` show you how this is constructed. The `value_same_dow_last_year` field is your same-DOW number. The `ly_label` is the actual date you used. Build your own ETL to find that date in your historical data.

---

## Why variance indicators are colored against a target

Raw numbers don't drive action. "Labor was 33.1% this month" only matters if you know what it should be.

Each variance indicator has three pieces:

- **MTD value**: what it actually is this month so far
- **Target**: the band you want to be in, set by you
- **Yesterday**: context only, never the trigger (single-day spikes are noise)

Severity is computed against MTD vs target:

```
green   = MTD value below yellow threshold
yellow  = MTD value at or above yellow threshold, below red
red     = MTD value at or above red threshold
```

For metrics where higher is worse (discount activity, void rate, sales adjustments), red means it's drifted too high. For metrics like "trailer days active" where you have a fixed monthly target, you can set `"fixed_severity"` manually based on pace.

The thresholds are yours to set. The defaults in `sample_data.json` are roughly what I use for a restaurant. Pick yours by looking at the last 12 months of your own data and asking: "What value would I want a flag on?"

---

## Why month-end projection matters

Mid-month, the question owners actually want answered is: "Are we going to hit the month or not?"

The projection in the flash uses straight-line run rate:

```
projected_month_end = MTD_revenue * (days_in_month / days_elapsed)
```

This is naive. It doesn't account for known events, seasonality within the month, or the fact that last week was Memorial Day. But it's directionally useful. If you're already 12% below last year's full-month total on a straight-line projection, you're not catching up with one good Friday.

Two comparisons on the projection card:
- vs last month actual (am I trending up or down month-over-month?)
- vs same month last year actual (am I growing year-over-year?)

You can swap straight-line for a smarter forecast (regression, weighted by day-of-week mix, whatever). The slot is there.

---

## The 4-step build path

If you want to wire this up to your own business, do these in order:

### 1. Pick your cadence

- **Daily** for any business with daily transactions (restaurants, retail, services with daily bookings, e-commerce)
- **Weekly** for project-based work or businesses with low daily volume (agencies, construction, B2B services)
- **Monthly** if you genuinely don't have data that moves more than that (rare, and worth questioning)

The template is built for daily. Adapting it to weekly is mostly relabeling and changing the windows. See `docs/adapting_to_your_business.md`.

### 2. Identify your data source

- **POS** for restaurants, retail, services with checkout
- **Accounting system** (QuickBooks, Xero, etc.) for project-based businesses
- **CRM/project tracker** (HubSpot, Pipedrive, Asana, Linear) for sales or operational metrics
- **Internal database** if you have one

If your system has an API, you're golden. If it doesn't, see `docs/no_api_options.md`. Spoiler: you have three real options and one fake one.

### 3. Define your 5-7 numbers

What would you want to know every day, if you only had 60 seconds to read it?

Most operators answer that question with a longer list than the report can hold. That's a feature. Force-rank to 5-7. The ones that don't make it get a weekly or monthly version, not a daily one.

For each number, write down:
- The exact metric (not "revenue", but "yesterday's net sales after refunds and discounts, all locations combined")
- The target or expected band
- What you'd do if it was out of range

If the answer to "what would I do" is "I don't know", that number probably doesn't belong on the daily flash. Move it to a weekly review.

### 4. Wire it up with Claude Code

Paste a prompt like this into Claude Code (or Codex, or your tool of choice) in the directory of this repo:

> I want to adapt this Flash Report template to my business. My business is [describe it in two sentences]. My data source is [POS/accounting system/etc.] and I [do/don't] have API access. The metrics I want on the flash are:
>
> 1. [Hero metric]
> 2. [Segment breakdown]
> 3-7. [Five variance indicators with target bands]
>
> Walk me through: (1) the ETL pipeline to pull my data each morning, (2) the JSON schema to feed into render.py, (3) any changes to the template I need. Don't write code yet. Outline the plan first and ask me anything that's unclear.

That's the prompt that turns a weekend of work into a working flash for your business. Iterate from there.

---

## If you don't want to build it yourself

The other path is working with someone who already lives in these tools.

That's what I do at [Margin Theory](https://margintheory.co/cfo). I run the fractional CFO seat for owner-operator businesses doing $500K to $20M. The daily flash is one of the artifacts. The analysis on top of it is the work.

If you want the done-for-you version, the page is [margintheory.co/cfo](https://margintheory.co/cfo).

If you want to build it yourself, you've got everything you need in this repo.

---

## About this newsletter

I write about operational finance for owner-operator businesses. What's working, what's not, the math underneath the calls you make every week. If you found this useful, you can subscribe at [margintheory.co/flash](https://margintheory.co/flash).

One issue per month right now. Going weekly soon.

---

## License

MIT. Use it, modify it, ship it. Attribution appreciated but not required.

Built by [Jake Erickson](https://www.linkedin.com/in/realjakeerickson) at [Margin Theory](https://margintheory.co).
