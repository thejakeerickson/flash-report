# No API? Here's What to Do.

A lot of small business systems don't expose an API. POS systems, project trackers, accounting tools. Half the time the official answer is "you need our Enterprise tier" or "we don't have one."

Don't let this stall you. You have three real paths and one fake one.

---

## Path 1: Use the data export your system already has

Almost every system has a CSV export. Most have it scheduled (daily/weekly email of yesterday's data). Some have an SFTP drop you can hook into.

For a daily flash, this is often the fastest path:

1. Schedule the export to land somewhere you can read (email inbox, Google Drive, S3, local folder)
2. Write a script that picks up the file each morning
3. Parse the CSV into the JSON shape this template expects
4. Render

**Pros:** zero auth complexity. No tokens to refresh, no rate limits, no permissions to chase.

**Cons:** brittle if the export format changes. Manual cleanup if columns shift.

This is what I did for one client's POS when their API didn't expose the granular fields we needed. Daily CSV email → Gmail filter → Apps Script writes to a Google Sheet → Python reads the sheet → flash renders.

---

## Path 2: Web scraping (last resort, but works)

If there's no API and no clean export, you can drive the browser yourself.

Stack I've used:
- **Playwright** with a persistent profile (logs in once, stays logged in for weeks)
- **A simple Python script** that opens the report page each morning, screenshots or scrapes the DOM, and writes the values to JSON

**Pros:** works on any system with a web UI.

**Cons:**
- Brittle. If the vendor changes their HTML, your script breaks.
- Auth tokens expire. You'll need a refresh mechanism.
- Sometimes the vendor's TOS prohibits scraping. Read it before you ship.
- Slower than an API. Each report run takes 30-60 seconds.

Worth it for systems where the alternative is no daily flash at all.

---

## Path 3: Pay for a connector

There are tools (Tray.io, Workato, Zapier, n8n, Make.com, Fivetran for the data-warehouse crowd) that maintain integrations against thousands of systems and expose a clean output to whatever destination you pick.

For most SMB cases, **Zapier or Make.com** are the right level. Pick the system you need, pick a destination (Google Sheets, webhook, database), and you have data flowing in 15 minutes.

**Pros:** zero maintenance from you. They handle the auth, the breaking changes, the rate limits.

**Cons:**
- Costs $20-100/month depending on volume.
- Limited to whatever fields the connector exposes. Sometimes the integration is shallow.

If you want to build the flash and not babysit infrastructure, this is the path.

---

## Path 4 (the fake one): "We'll just paste numbers manually each day"

This will work for about three weeks. Then someone misses a day, someone fat-fingers a number, and the report stops being trusted.

If manual entry is the only option, treat it as a **transitional state** while you set up Path 1 or 3. Not a permanent answer.

---

## Long-term: get an API set up

If your system doesn't have an API, the long-term play is to get one. Two ways:

### 1. Push your vendor

Most modern SaaS tools have an API. If yours doesn't, ask. Sometimes it's hidden behind a higher tier you can negotiate. Sometimes they're building one and you can get on the beta. Sometimes asking is what gets it prioritized.

### 2. Build your own data pipe

If the vendor is never going to ship an API, you can build the pipe yourself:

- **For systems with a database backend you control:** direct DB connection. Read-only user, daily extract.
- **For systems with a database you don't control:** an export tool like Fivetran or Airbyte can replicate it to your warehouse.
- **For systems with no DB access at all:** Path 2 (scraping) is your only option, and it should be a stopgap while you migrate to a vendor that does expose data.

**Claude Code can build any of these integrations in a weekend.** Show it the system's docs, describe what you need, and have it walk you through the auth flow, the script, and the error handling. The fact that you don't have an API today is no longer a permanent constraint.

---

## What about manual data entry for the first week?

If you want to ship a daily flash this Friday and you can't get any of the above set up by then, here's the bridge:

1. **Day 1-7:** paste yesterday's numbers into `sample_data.json` (rename to `your_data.json`) every morning. Run `python src/render.py --data src/your_data.json`. Email yourself the PDF.
2. **Day 8-14:** you've now lived with the report for a week. You know which fields you actually look at and which were noise. Trim `your_data.json` to the fields you care about.
3. **Day 15+:** wire up Path 1 (CSV export) or Path 3 (connector) so the JSON gets built automatically.

The manual phase is short on purpose. It forces you to feel the friction of writing the numbers yourself, which makes you ruthless about what stays on the report.
