# NSE and BSE Scatter

A web page that plots the percentage change in volume against the percentage change in closing price for every active share on India's two stock exchanges, over the last k trading days. Open `index.html` in a current Chrome, Edge, Firefox or Safari. Nothing needs to be installed.

## What it does

- Type any k from 1 to 126 trading days and choose the latest day t. The change is `(Y_t − Y_t−k) / Y_t−k × 100`.
- Two scatter plots, NSE and BSE, with four colours for the four combinations of price and volume moving up or down.
- Ticker symbols label the points where they fit. Zoom in to see more, or put them on every point.
- Choose one of 22 market sectors from the drop-down to see only its shares.
- A list of the shares whose change is an outlier (more than 1.5 interquartile ranges outside the quartiles) or an extreme value (more than 3), as in a box plot. It follows the chosen sector, k and attributes, can ring those points in the plot, and exports to Excel. Volume, turnover and trades are measured on the log scale while that scale is on.
- Touch or click a point for its details: opening, high, low, closing, last traded and average price, volume, turnover and number of trades on both days, the change in each, and small charts of the days between.
- Put any of these attributes on either axis, filter by turnover or SME platform, search for a share, add a regression line, save the plot as a picture.
- Median changes, Pearson and Spearman correlation and the regression equation for each exchange.
- Export the changes, or all daily values from day t−k to day t, to Excel.

## Share it with GitHub Pages

1. Create a new public repository on GitHub.
2. Choose **Add file > Upload files**, drag in `index.html` and this README, and choose **Commit changes**.
3. Open **Settings > Pages**, set the source to **Deploy from a branch**, choose `main` and `/ (root)`, and save.
4. After a minute or two the page is live at `https://YOUR-NAME.github.io/YOUR-REPOSITORY/`.

## Data

The page holds 127 trading days, 24 June to 24 December 2026, taken from the exchanges' official end-of-day files (UDiFF Common Bhavcopy).

| Days | Shares | Through |
|---|---|---|
| From 1 December 2026 | All NSE and BSE shares, SME platforms included | [bse-bhavcopy-sync](https://github.com/gokuln-oss/bse-bhavcopy-sync) |
| Before that | NSE series EQ, BE, BZ and BSE groups A, B, T | [TejHQ](https://github.com/tejhq/tej-bazaar) |

- **Automatic update.** The page collects newer days by itself when it opens, every 30 minutes while it stays open, and when you return to it. New prices appear in bse-bhavcopy-sync on the evening of each trading day, usually at about 20:30 Indian time. The visitor needs an internet connection. If that copy ever stops, download the Bhavcopy CSV files from the exchanges and add them with the button on the page, or rebuild the page as below.
- Funds, bonds and government securities are left out.
- A share that did not trade on a day takes its previous available value.
- Splits, bonus issues and demergers are rescaled. Up to 30 October 2026 they come from the exchanges' lists; later ones are read from the opening price, so a small bonus issue can be missed.
- The exchanges own the data and set the terms for passing it on. Check the terms of NSE and BSE before using the page beyond teaching and research.

## Market sectors

The 22 sectors follow the author's list, which matches the exchanges' own industry classification. Of 8,117 NSE and BSE listings, 7,657 take their sector from published lists, 70 are estimated and marked so in their details, and 390, mostly small companies, are "Not classified". In a check against shares with a known sector, 85% of the estimates were right.

| List | Through |
|---|---|
| NSE industry classification | [nse-relative-strength](https://github.com/dopawire/nse-relative-strength), MIT |
| Screener's lists by industry | [sector-rotation-support](https://github.com/ketul-kothari/sector-rotation-support), [SMA_Screener](https://github.com/narendragd999/SMA_Screener) |
| Industry names for estimates | [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase), MIT |

The author's list differs from NSE's in a few places, and the page follows the author: coal is in Metals, Mining & Minerals; commercial vehicles are in Automobile; roads, ports and airports are in Construction & Infrastructure; IRCTC is in Services. To correct a share, add its ISIN and sector number (1 to 22, in the order of the drop-down) to `src/manual.csv` and rebuild. Shares listed after the page was built are "Not classified" until it is rebuilt.

## Rebuild with fresh data

    python src/fetch_history.py days 2026-06-15 2026-11-30 cache     (needs pandas and pyarrow; "days" and "cache" are existing folders)
    python src/build_data.py days data.txt 127                       (put any Bhavcopy CSV files in "days")
    python src/build_sectors.py data.txt sources src/sectors.json    (the script names the files that "sources" needs)
    python src/build.py data.txt src/sectors.json index.html

To change only the design or the texts, `data.txt` can be made again with the first two commands; `src/sectors.json` is included. `src/author.json` holds the author details. `tests/` holds the checks of the data, the formula and the page.

For teaching and research. Not investment advice.
