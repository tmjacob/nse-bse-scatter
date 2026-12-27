# EquityLens

One web page for studying how the percentage change in volume and the percentage change in closing price go together, for every active share on India's two stock exchanges, NSE and BSE, over the last k trading days. It joins two earlier pages, the scatter plot and the bivariate histogram with its density function. Open `index.html` in a current Chrome, Edge, Firefox or Safari. Nothing needs to be installed.

## Three views

| View | Shows | Address |
|---|---|---|
| Scatter plot | Every share as a point | `index.html#scatter` |
| Histogram and density | A solid bivariate histogram with a transparent density surface, and both seen from above | `index.html#histogram` |
| All plots | Both, one below the other | `index.html#all` |

All views follow the same choices, so a period, sector or share chosen in one is also chosen in the others.

## Choices for all views

- Type any k from 1 to 126 trading days and choose the latest day t. The change is `(Y_t − Y_t−k) / Y_t−k × 100`.
- NSE, BSE or both side by side. Four colours mark the four combinations of price and volume moving up or down.
- Choose one of 22 market sectors, any of nine attributes on either axis, a turnover floor, the main board or the SME platform, or search for a share.
- Touch or click a share for its details: opening, high, low, closing, last traded and average price, volume, turnover and number of trades on both days, the change in each, and small charts of the days between.

## Scatter plot

- Ticker symbols label the points where they fit, or every point. Putting the mouse over a point rings it and shows its ticker, company, sector and changes.
- Drag to move and zoom in to see more tickers. The size of a dot can show turnover.
- Add a regression line, or ring the outliers.

## Histogram and density

- Show the histogram only, the density only, or both together. With the density only, the view from above draws every share as a point, and its ticker appears when the mouse is over it.
- The density is a kernel estimate or a fitted bivariate normal. Sliders set its transparency, the smoothing and the bin width.
- The view from above adds both marginal distributions and lines around the regions that hold 50%, 75% and 90% of the shares.
- Drag to turn the plot, or let it turn slowly. Touch or click a bar to list its shares.

## Statistics, lists and downloads

- Medians, Pearson and Spearman correlation, the regression equation, the peak of the density, and Mardia's skewness and kurtosis.
- A list of outliers (more than 1.5 interquartile ranges outside the quartiles) and extreme values (more than 3), as in a box plot.
- Export the changes, the outliers, the bars or all daily values to Excel, and save any plot as a picture.

## Method

- Bin width: Scott's rule for two dimensions, `3.5 s n^(−1/4)`, with `s` the smaller of the standard deviation and IQR / 1.349. Zero is always a border between bins.
- Kernel density: product of two normal kernels with bandwidth `s n^(−1/6)`, and not less than 1/90 of the range shown.
- Volume, turnover and trades are placed on the log scale `ln(1 + change / 100)` unless it is switched off.
- The surface is drawn at `n × bin area × density`, the scale of the bars.
- Shares outside the range shown are not drawn but are counted in the density and the tables.

## Share it with GitHub Pages

1. Create a new public repository on GitHub.
2. Choose **Add file > Upload files**, drag in `index.html` and this README, and choose **Commit changes**.
3. Open **Settings > Pages**, set the source to **Deploy from a branch**, choose `main` and `/ (root)`, and save.
4. After a minute or two the page is live at `https://YOUR-NAME.github.io/YOUR-REPOSITORY/`.

The page is one file, so it can also replace an older `index.html` in a repository that already has GitHub Pages. The address stays the same.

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

To change only the design or the texts, `data.txt` can be made again with the first two commands; `src/sectors.json` is included. `src/author.json` holds the author details. `src/scatter.js` holds the scatter plots, `src/hist.js` the histogram and the densities, `src/scene.js` the 3D drawing, and `src/app.js` the rest. `tests/` holds the checks of the data, the histogram and each view.

For teaching and research. Not investment advice.
