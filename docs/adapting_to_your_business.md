# Adapting to Your Business

The sample data is built for a 3-location food/retail business with daily POS data. The structure works for most owner-operator businesses doing $500K to $20M. You just need to remap the slots.

This doc walks through what each slot represents and what to put there if you're not a restaurant.

---

## The mental model

A daily flash answers four questions in 30 seconds:

1. **How are we doing today?** (hero number with comparison)
2. **Where is that coming from?** (segment breakdown)
3. **Are we on pace?** (MTD + projection)
4. **Is anything off?** (variance indicators)

Page 2 zooms into the biggest segment for detail.

Every slot in `sample_data.json` maps to one of those four questions. If you can answer those four for your business, you can build the flash.

---

## Slot-by-slot remapping

### Hero number: "How are we doing today?"

| Industry | Hero metric | Submeta |
|---|---|---|
| Restaurant / retail | Net sales | Tickets · avg ticket |
| Home services | Revenue collected | Jobs completed · avg ticket |
| Agency / consulting | Hours billed × bill rate | Active engagements · realization rate |
| Construction | Jobs in WIP × % complete revenue | Active jobs · avg job size |
| SaaS / subscription | MRR change | New · churned · expansions |
| E-commerce | Net sales after refunds | Orders · AOV |

The same-day-of-week comparison is what makes this useful. Whatever your hero is, find the same-DOW value from last year. If your business is too young for last year, use last month same-DOW until you have a year of data.

### Segments: "Where is it coming from?"

| Business shape | Segment options |
|---|---|
| Multi-location | Location |
| Multi-product | Product line or SKU category |
| Multi-team | Salesperson or pod |
| Project-based | Active job or client |
| Multi-channel | Channel (direct, paid, organic, partner) |

Pick the dimension that drives the most variance. If revenue swings 3x by location and only 1.2x by product line, segment by location. If it's the opposite, segment by product.

3-5 segments is the sweet spot. More than that and the eye glazes.

### MTD + projection: "Are we on pace?"

This works the same for every business. The metric is whatever your hero is, summed for the month.

The only real choice is the projection method. The default in `render.py` is straight-line run rate:

```
projected = MTD * (days_in_month / days_elapsed)
```

For businesses with strong intra-month seasonality (mid-month payroll cycles, end-of-month closings, holiday traffic), you'll want a smarter projection. Two upgrades:

- **Day-of-week weighting:** weight each remaining day by its average share of monthly revenue based on last 12 months
- **Year-over-year carry:** project using LY same-period growth rate, not just current run rate

Both are 50 lines of code. Add them when straight-line stops being good enough.

### Variance indicators: "Is anything off?"

This is where most operators get stuck. They want too many indicators.

**Rule:** 4-6 indicators. If you have more than 6 you can't read the report in 30 seconds, which means you won't read it.

Pick metrics that are (a) leading indicators of problems, (b) controllable by someone in your business, and (c) outside their normal band more than 2 times a month. Otherwise the flag is useless because it's always green.

Examples by industry:

**Restaurant / retail**
- Discount % of gross
- Void rate
- Total sales adjustments % of gross
- Labor cost % of net sales
- Inventory variance (if tracked daily)

**Home services**
- Booked jobs vs target
- Crew utilization %
- Average ticket vs target
- Estimate-to-close rate
- Tech callbacks per 100 jobs

**Agency / consulting**
- Utilization % (billable / total hours)
- Realization % (billed / billable rate)
- Active pipeline value vs target
- DSO (days sales outstanding)
- Effective hourly rate by client

**Construction**
- WIP variance vs estimate
- Gross margin on closed jobs MTD
- Backlog months
- Change orders % of contract value
- Crew utilization

**SaaS / subscription**
- Net new MRR vs target
- Churn rate
- Trial-to-paid conversion
- Support ticket volume vs baseline
- CAC payback period

Set yellow and red thresholds by looking at your own last 12 months. Yellow is "drifted outside normal." Red is "stop what you're doing and look at this."

### Page 2 composition: "Where in the biggest segment?"

This is the optional zoom. Pick your biggest segment (highest-revenue location, biggest client, top-volume product line) and break it down by two dimensions you care about.

Restaurant example in the sample: channel mix (dine-in/pickup/delivery) and labor breakdown (FOH/BOH/manager).

Agency example: revenue by service line, and hours by senior/junior split.

If page 1 already tells you everything, skip page 2 entirely. The template supports a flag to omit it. Set `page_2: null` in your data file.

### Last 7 days trend

Universal. Whatever your hero metric is, the last 7 days as bars. Don't overthink this.

---

## When to fork the template vs leave it alone

The Jinja template in `templates/daily_flash.html` is designed to be edited. Don't be precious about it.

**Leave alone:**
- Variance indicator table structure (it's already general)
- MTD card layout
- Last 7 days bar chart

**Edit freely:**
- Brand bar colors and company name styling
- Hero eyebrow text
- Section labels ("By Location" → "By Salesperson", "Channel Mix" → "Service Line Mix")
- Page 2 detail sections (the `composition` block supports any 2 columns of key/val rows)

**Add new sections:**
- Cash position / AR aging if you want to show liquidity
- Lead pipeline funnel if you're sales-driven
- Customer acquisition cost / payback if you're growth-stage

The CSS is built so a new section can slot in between any existing ones. Copy the pattern of an existing `.section` block.

---

## When weekly is better than daily

Daily flash only works if (a) you have data that moves daily, and (b) you'd act on something you saw daily.

For project-based businesses (agencies, construction, consulting), nothing on the daily flash is going to be actionable. The decision cycle is weeks, not days. A daily flash for a 30-person agency would be 95% noise.

For those businesses, run a **weekly flash on Monday morning** instead. Same structure, just:
- Hero: this week vs same week last year
- Segments: by client or project
- MTD becomes QTD (quarter-to-date)
- Projection becomes quarter-end vs target
- Variance indicators measured weekly

The `date_iso` field in `sample_data.json` is just a label. Rename `mtd` to `qtd` in the template, change the window logic in `render.py`, and it works.
