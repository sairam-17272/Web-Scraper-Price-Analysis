"""Collect permitted Books to Scrape catalogue data and visualize prices."""
import argparse
import time
from pathlib import Path

BASE_URL = "https://books.toscrape.com/catalogue/page-{}.html"
COLUMNS = ["Product", "Price (£)", "Availability"]


def parse_page(html):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for book in soup.select("article.product_pod"):
        try:
            title = book.select_one("h3 a")["title"]
            price = float(book.select_one(".price_color").get_text(strip=True)
                          .replace("£", "").replace("Â", ""))
            availability = book.select_one(".instock.availability").get_text(strip=True)
            rows.append(dict(zip(COLUMNS, [title, price, availability])))
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            print(f"Skipping malformed product: {exc}")
    return rows


def scrape(pages=3):
    import requests

    records = []
    with requests.Session() as session:
        session.headers.update({"User-Agent": "PriceAnalysisEducationalProject/1.0"})
        for page in range(1, pages + 1):
            try:
                response = session.get(BASE_URL.format(page), timeout=15)
                response.raise_for_status()
                response.encoding = "utf-8"
                rows = parse_page(response.text)
                records.extend(rows)
                print(f"Page {page}: {len(rows)} records")
            except requests.RequestException as exc:
                print(f"Page {page} failed: {exc}")
            if page < pages:
                time.sleep(1)
    return records


def analyze(records, output):
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not records:
        print("No product data collected. Check network and catalogue.")
        return False

    df = pd.DataFrame(records, columns=COLUMNS)
    prices = df["Price (£)"]
    print(df.to_string(index=False))
    print(f"Count: {len(df)} | Min: £{prices.min():.2f} | Max: £{prices.max():.2f} | Mean: £{prices.mean():.2f}")
    print("Cheapest:", df.loc[prices.idxmin(), "Product"])
    print("Most expensive:", df.loc[prices.idxmax(), "Product"])
    output.mkdir(parents=True, exist_ok=True)
    df.to_csv(output / "price_analysis.csv", index=False, encoding="utf-8")
    cheapest = df.nsmallest(10, "Price (£)").sort_values("Price (£)", ascending=False)
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(cheapest["Product"], cheapest["Price (£)"], color="#16877c")
    ax.set_xlabel("Price (£)")
    ax.set_title("Lowest-priced products")
    fig.tight_layout()
    fig.savefig(output / "price_comparison.png", dpi=150)
    plt.close(fig)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=3, choices=range(1, 51), metavar="1-50")
    parser.add_argument("--output", type=Path, default=Path("."))
    args = parser.parse_args()
    return 0 if analyze(scrape(args.pages), args.output) else 1


if __name__ == "__main__":
    raise SystemExit(main())
