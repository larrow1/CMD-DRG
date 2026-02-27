"""Scrape DX/MDC/MS-DRG mapping tables from CMS ICD-10 V39 Definitions Manual."""

import time

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.cms.gov/icd10m/version39-fullcode-cms/fullcode_cms/"

# Page 1 is P0378.html; pages 2-74 are P1103.html through P1175.html
PAGES = ["P0378.html"] + [f"P{i}.html" for i in range(1103, 1176)]

DELAY = 0.5  # seconds between requests


def scrape_page(url: str) -> list[tuple[str, str, str]]:
    """Fetch one page and return list of (DX, MDC, MS-DRG) tuples."""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    table = soup.find("table", class_="appndb")
    if not table:
        return []

    rows: list[tuple[str, str, str]] = []
    for tr in table.find_all("tr"):
        # Skip header rows
        if tr.find("th"):
            continue

        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        # 11 columns: [DX, MDC, DRG, spacer, DX, MDC, DRG, spacer, DX, MDC, DRG]
        # Extract 3 groups at column offsets 0, 4, 8
        for offset in (0, 4, 8):
            if offset + 2 < len(cells):
                dx = cells[offset]
                mdc = cells[offset + 1]
                drg = cells[offset + 2]
                # Skip empty/nbsp cells from partial final rows
                if dx and dx != "\xa0":
                    rows.append((dx, mdc, drg))

    return rows


def main() -> None:
    all_rows: list[tuple[str, str, str]] = []

    for i, page in enumerate(PAGES, 1):
        url = BASE_URL + page
        print(f"[{i}/{len(PAGES)}] {page}", end=" ... ", flush=True)
        rows = scrape_page(url)
        print(f"{len(rows)} rows")
        all_rows.extend(rows)
        if i < len(PAGES):
            time.sleep(DELAY)

    df = pd.DataFrame(all_rows, columns=["DX", "MDC", "MS-DRG"])
    output = "dx_mdc_msdrg.csv"
    df.to_csv(output, index=False)
    print(f"\nDone — {len(df)} rows written to {output}")


if __name__ == "__main__":
    main()
