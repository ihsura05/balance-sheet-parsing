import pdfplumber
import re
import pandas as pd
from colorama import Fore, Style, init

# -------------------- Setup --------------------
init(autoreset=True)

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 0)
pd.set_option('display.max_colwidth', None)

# -------------------- % Change Helper --------------------
def add_percentage_change(df):
    df["% Change"] = ((df["Mar 31, 2025"] - df["Mar 31, 2024"]) / df["Mar 31, 2024"].replace(0, pd.NA)) * 100
    df["% Change"] = df["% Change"].round(2)
    return df

# -------------------- Balance Sheet Check --------------------
def check_balance(df, company_name):
    total_assets_24 = 0
    total_equity_liabilities_24 = 0
    total_assets_25 = 0
    total_equity_liabilities_25 = 0

    for _, row in df.iterrows():
        label = row["Category"].strip().lower()

        if "total assets" in label:
            total_assets_24 += row["Mar 31, 2024"]
        if "total equity and liabilities" in label:
            total_equity_liabilities_24 += row["Mar 31, 2024"]
        if "total assets" in label:
            total_assets_25 += row["Mar 31, 2025"]
        if "total equity and liabilities" in label:
            total_equity_liabilities_25 += row["Mar 31, 2025"]

    if (total_assets_24 + total_assets_25 == 0):
        print(f"\n⚠️ Could not find total assets for {company_name}\n")
        return

    print(f"\n📊 Balance Sheet Check for {company_name} (March 31, 2025):")
    print(f"➡️  Total Assets (2024):               ₹ {total_assets_24:,}")
    print(f"➡️  Total Equity + Liabilities (2024): ₹ {total_equity_liabilities_24:,}")
    print(f"➡️  Total Assets (2025):               ₹ {total_assets_25:,}")
    print(f"➡️  Total Equity + Liabilities (2025): ₹ {total_equity_liabilities_25:,}")

    if (total_assets_24 == total_equity_liabilities_24) and (total_assets_25 == total_equity_liabilities_25):
        print(Fore.GREEN + "✅ Balance sheet is CORRECT ✅")
    else:
        print(Fore.RED + "❌ Balance sheet does NOT BALANCE ❌")

# -------------------- TCS Extractor --------------------
def extract_tcs_balance_sheet(pdf_path):
    data = []
    capture = False

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if "Consolidated Balance Sheet" in text:
                lines = text.split('\n')
                for line in lines:
                    if "ASSETS" in line:
                        capture = True
                    if capture:
                        match = re.search(r'^(.*?)\s+([\d,]+)\s+([\d,]+)$', line)
                        if match:
                            label = match.group(1).strip()
                            val_2024 = match.group(2).replace(',', '')
                            val_2025 = match.group(3).replace(',', '')
                            data.append((label, int(val_2025), int(val_2024)))  # 2025 first
                    if "TOTAL EQUITY AND LIABILITIES" in line:
                        break

    df = pd.DataFrame(data, columns=["Category", "Mar 31, 2025", "Mar 31, 2024"])
    return df

# -------------------- Reliance Extractor --------------------
def extract_reliance_balance_sheet(pdf_path):
    data = []
    capture = False
    exclusion_keywords = ["telephone", "telefax", "registered office", "maker chambers"]

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            if "AUDITED CONSOLIDATED BALANCE SHEET AS AT 31ST MARCH, 2025" in text:
                lines = text.split('\n')
                for line in lines:
                    if "ASSETS" in line:
                        capture = True
                    if capture:
                        if any(keyword in line.lower() for keyword in exclusion_keywords):
                            continue

                        match = re.search(r'^(.*?)\s+([\d,]+)\s+([\d,]+)$', line.strip())
                        if match:
                            label = match.group(1).strip()
                            val_2025 = match.group(2).replace(',', '')
                            val_2024 = match.group(3).replace(',', '')
                            data.append((label, int(val_2025), int(val_2024)))

    df = pd.DataFrame(data, columns=["Category", "Mar 31, 2025", "Mar 31, 2024"])
    return df

# -------------------- Print with Colors & % --------------------
def print_colored_df(df, title):
    print(Fore.CYAN + Style.BRIGHT + f"\n{title}\n" + Style.RESET_ALL)
    header = f"{'Category':<50} {'Mar 31, 2025':>15} {'Mar 31, 2024':>15} {'% Change':>12}"
    print(Fore.YELLOW + Style.BRIGHT + header + Style.RESET_ALL)
    for _, row in df.iterrows():
        pct = f"{row['% Change']:.2f}%" if pd.notna(row['% Change']) else "N/A"
        print(f"{row['Category']:<50} {row['Mar 31, 2025']:>15,} {row['Mar 31, 2024']:>15,} {pct:>12}")

# -------------------- Run & Display --------------------
# --- TCS ---
df_tcs = extract_tcs_balance_sheet("TCS Balance Sheet 2024-25.pdf")
df_tcs = add_percentage_change(df_tcs)
print_colored_df(df_tcs, "🔷 TCS Balance Sheet")
check_balance(df_tcs, "TCS")

# --- Reliance ---
df_rel = extract_reliance_balance_sheet("Reliance Balance Sheet 2024-2025.pdf")
df_rel = add_percentage_change(df_rel)
print_colored_df(df_rel, "🔶 Reliance Balance Sheet")
check_balance(df_rel, "Reliance")