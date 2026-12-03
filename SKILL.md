---
name: getquin-wrapped
description: Creates a Spotify-Wrapped-style animated story (vertical, tappable slides) from any getquin portfolio, reading the numbers from the getquin dashboard in the user's browser. Use it when the user asks for a wrapped, an animated recap, "stories", or a year-in-review of their getquin portfolio.
---

# getquin Wrapped

Reads a portfolio on app.getquin.com and produces an animated HTML page in the style of
Spotify Wrapped: 9–11 vertical slides that play on their own, with counting numbers and
growing bars. It works with any getquin account, any portfolio and any currency.

## Requirements

- A browser the agent can read, with the user **already logged in** to getquin
  (for example Claude in Chrome).
- Python 3 (standard library only) to run `scripts/build_wrapped.py`.
- Optional, only for the Instagram video: Playwright (Chromium) and ffmpeg.

## Privacy and safety

- The skill is **read-only**: never click "Add transaction", "Import", "Sell" or
  anything that changes the account, and never type credentials. If the login page
  appears, stop and ask the user to log in.
- The portfolio data stays on the user's machine: `data.json` and the generated HTML
  are local files. Do not send them anywhere, and do not publish the full version
  unless the user asks.
- When the user wants to share the result, offer the `--privacy` or `--social` version
  (see below), never the full one.

## Step 0 — What to ask (one question at most, only if needed)

- **Which portfolio**, if the account has more than one and the user did not say.
  The portfolio tabs are at the top of the dashboard (radio buttons with the portfolio name).
- **Who it is for**, if the user says they want to share it. Three modes:
  - *full* (default): every number, for the user only.
  - *privacy* (`--privacy`): no money amounts, only percentages and counts. Good for the getquin feed.
  - *social* (`--social`): for Instagram and similar. No portfolio value, no amounts or
    percentages, holding names half-masked ("Am•••n"). The only figure is the overall
    gain rounded to thousands ("+9k").
  If the user says nothing, build the full version and offer the other two in one line.

## Step 1 — Read the data from getquin

1. Open `https://app.getquin.com/en/dashboard` (or use the tab already open). Using the
   `/en/` path keeps the labels below in English whatever the account language.
2. Select the portfolio tab. Use `find` to get the ref of the radio button with the exact
   name: coordinate clicks are fragile because the page changes height. Wait ~5 seconds.
3. Click **Max** in the period selector of the top chart (the "Max" radio in the
   `timeseries-periods-dashboard` group). Without Max the totals only cover the last day.
4. In the **Positions** table click **Show more** until it reads "Show less".
5. Extract the text. `get_page_text` sometimes skips the Positions table: in that case run
   this JavaScript, which returns the whole table separated by `|`:

   ```js
   const h=[...document.querySelectorAll('div,h2,h3')].find(e=>e.innerText==='Positions');
   let c=h; for(let i=0;i<8;i++){c=c.parentElement; if(c.innerText.includes('Show less'))break;}
   c.innerText.replace(/\n/g,'|')
   ```

   Each row is: `Name | TICKER | xQuantity | total cost | unit cost | value | price | P/L | P/L %`.
   The "Cash" row has no ticker or quantity. If the result is truncated, read it in
   pieces with `.slice(a,b)`.

6. From the page text (`get_page_text`) also collect:
   - **Performance breakdown**: Invested capital, Price gain, Dividends, Realized gain,
     Transaction costs, Ongoing costs, Total return, Internal rate of return,
     True time-weighted rate of return, Total Net Worth.
   - **Sold**: table with name, ticker, holding period ("46 Days"), price gain, %.
     Careful: getquin shows the % **without a sign**; take the sign from the amount.
   - **Dividends**: the list of payments (name, payment date, amount).

7. **Mandatory check**: the sum of the position values plus cash must match Total Net
   Worth within ±1%. If it does not, positions are missing: open "Show more" again and
   re-read. If it still does not match, tell the user instead of building a wrong Wrapped.

## Step 2 — Write data.json

Follow `references/schema.md`. A complete, made-up example is in
`examples/example_data.json`.

Give every holding a short, readable `group` (e.g. "Tech", "World ETF", "Gold", "Banks",
"Energy", or a country): the Wrapped shows the composition by group. Use common sense, no
external data is needed. Pick one criterion (sector/theme or country) and use it for every
holding. At most 6–7 groups.

Set `currency` to the portfolio currency symbol shown by getquin ("€", "$", "£", "CHF "...).

Do not invent anything: if a field cannot be found, leave it out (the script skips that slide).

## Step 3 — Build the Wrapped

```
python3 scripts/build_wrapped.py data.json wrapped.html            # full
python3 scripts/build_wrapped.py data.json wrapped_privacy.html --privacy
python3 scripts/build_wrapped.py data.json wrapped_social.html --social
```

The slides are in English. If the user writes in another language, translate the text
of the generated HTML into that language and keep every number as it is.

The script computes on its own: return on invested capital, return breakdown, investor
"style" (Buy-and-hold / Swing trader / Tactical / Patient, based on the median holding
period), best trade and costliest lesson among the sales, winners and laggards, composition
by group, richest dividend month, and a final summary card. Slides without data are skipped.

## Step 3b — Instagram video (only if asked)

If the user wants to post on Instagram, record the `--social` version as a vertical
1080×1920 MP4 with Playwright: viewport 540×960 with `device_scale_factor=2` (at 1080 CSS
pixels the text becomes tiny), `record_video_size` 1080×1920. First shorten each slide
(`DUR=6500` → `DUR=4500`) and remove the `hint` div, so the video stays under 60 seconds.
Convert the webm to H.264 with
`ffmpeg -i in.webm -ss 0.6 -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -r 30 -movflags +faststart out.mp4`.
Check a few frames before handing it over.

## Step 4 — Deliver

- If you can publish a page (artifact), publish the HTML so the user gets a link to open on
  their phone. Otherwise send the HTML file: it opens in any browser.
- In chat write 3–5 lines with the headline number, the best trade and the costliest lesson.
  Do not repeat every slide.

## Rules

- **Position P/L** only covers the lot currently held: if the user sold and bought back,
  the earlier rounds are in "Realized gain". Draw no conclusions about market timing
  from the cost basis.
- **Fees** on getquin only count if the user records them: treat them as a minimum.
- TWR measures the choices; IRR also measures the timing of deposits. Do not mix them up.
- With less than 2–3 years of history, beating the market cannot be told apart from luck:
  the script already says so on the final card, do not remove it.
- Give no investment advice. This is a reading of the numbers.
- If getquin changes its layout and the data cannot be read, stop and say so.
