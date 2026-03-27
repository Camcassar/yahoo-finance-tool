import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

# Yahoo Finance Tool v1.1 — updated by Claude Code


# --- Calculations ---

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df["MA_20"] = df["Close"].rolling(20).mean()
    df["MA_50"] = df["Close"].rolling(50).mean()
    df["RSI"] = calc_rsi(df["Close"])
    return df


# --- Data Fetchers ---

def get_stock_info(ticker: str):
    info = yf.Ticker(ticker).info
    print(f"\n--- {ticker.upper()} Overview ---")
    fields = {
        "Name":        info.get("longName"),
        "Sector":      info.get("sector"),
        "Industry":    info.get("industry"),
        "Market Cap":  f"${info.get('marketCap', 0):,.0f}",
        "Price":       f"${info.get('currentPrice', 'N/A')}",
        "52W High":    f"${info.get('fiftyTwoWeekHigh', 'N/A')}",
        "52W Low":     f"${info.get('fiftyTwoWeekLow', 'N/A')}",
        "P/E Ratio":   info.get("trailingPE", "N/A"),
        "EPS":         info.get("trailingEps", "N/A"),
        "Dividend":    info.get("dividendYield", "N/A"),
        "Beta":        info.get("beta", "N/A"),
        "Analyst":     info.get("recommendationKey", "N/A").upper(),
    }
    for k, v in fields.items():
        print(f"  {k:<14} {v}")


def get_historical_data(ticker: str, period: str = "3mo") -> pd.DataFrame:
    df = yf.Ticker(ticker).history(period=period)
    print(f"\n--- {ticker.upper()} Last 10 Trading Days ---")
    print(df[["Open", "High", "Low", "Close", "Volume"]].tail(10).round(2).to_string())
    return df


def get_earnings(ticker: str):
    stock = yf.Ticker(ticker)
    print(f"\n--- {ticker.upper()} Earnings ---")
    try:
        cal = stock.calendar
        if cal is not None and not cal.empty:
            print(cal.to_string())
        else:
            print("  No upcoming earnings data available.")
    except Exception:
        print("  Could not retrieve earnings data.")

    print(f"\n  Recent EPS (quarterly):")
    try:
        hist = stock.quarterly_earnings
        if hist is not None and not hist.empty:
            print(hist.tail(4).to_string())
        else:
            print("  No quarterly earnings available.")
    except Exception:
        print("  Could not retrieve quarterly earnings.")


def get_news(ticker: str, limit: int = 5):
    stock = yf.Ticker(ticker)
    print(f"\n--- {ticker.upper()} Recent News ---")
    try:
        articles = stock.news[:limit]
        if not articles:
            print("  No news available.")
            return
        for i, article in enumerate(articles, 1):
            title = article.get("title", "No title")
            source = article.get("publisher", "Unknown")
            ts = article.get("providerPublishTime", 0)
            date = datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else "N/A"
            print(f"  {i}. [{date}] {title}  ({source})")
    except Exception as e:
        print(f"  Could not retrieve news: {e}")


# --- Charts ---

def plot_price_and_rsi(ticker: str, df: pd.DataFrame):
    df = add_indicators(df)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7), sharex=True,
                                    gridspec_kw={"height_ratios": [3, 1]})
    fig.suptitle(f"{ticker.upper()} — Price & RSI", fontsize=14)

    ax1.plot(df.index, df["Close"], label="Close", linewidth=1.5)
    ax1.plot(df.index, df["MA_20"], label="MA 20", linestyle="--", linewidth=1)
    ax1.plot(df.index, df["MA_50"], label="MA 50", linestyle="--", linewidth=1)
    ax1.set_ylabel("Price (USD)")
    ax1.legend(fontsize=8)

    ax2.plot(df.index, df["RSI"], color="purple", linewidth=1)
    ax2.axhline(70, color="red", linestyle="--", linewidth=0.8, label="Overbought (70)")
    ax2.axhline(30, color="green", linestyle="--", linewidth=0.8, label="Oversold (30)")
    ax2.set_ylabel("RSI")
    ax2.set_ylim(0, 100)
    ax2.legend(fontsize=8)

    plt.tight_layout()
    plt.show()


def compare_tickers(tickers: list, period: str = "3mo"):
    print(f"\n--- Comparing: {', '.join(t.upper() for t in tickers)} ---")
    plt.figure(figsize=(12, 5))
    for ticker in tickers:
        df = yf.Ticker(ticker).history(period=period)
        if df.empty:
            print(f"  Warning: no data for {ticker}")
            continue
        normalised = (df["Close"] / df["Close"].iloc[0]) * 100
        plt.plot(df.index, normalised, label=ticker.upper())
    plt.title(f"Normalised Price Comparison ({period}) — base = 100")
    plt.xlabel("Date")
    plt.ylabel("Indexed Price")
    plt.legend()
    plt.tight_layout()
    plt.show()


# --- Export ---

def export_to_csv(ticker: str, df: pd.DataFrame):
    df = add_indicators(df)
    filename = f"{ticker.upper()}_{datetime.today().strftime('%Y-%m-%d')}.csv"
    df.to_csv(filename)
    print(f"\n  Exported to {filename}")


# --- Menu ---

def menu():
    print("\n=============================")
    print("   Yahoo Finance Tool")
    print("=============================")
    print("  1. Stock overview")
    print("  2. Price chart + RSI")
    print("  3. Compare tickers")
    print("  4. Earnings & EPS")
    print("  5. Latest news")
    print("  6. Export history to CSV")
    print("  7. Portfolio tracker (new)")
    print("  8. Exit")
    print("-----------------------------")
    return input("  Choose: ").strip()


if __name__ == "__main__":
    while True:
        choice = menu()

        if choice == "1":
            ticker = input("  Ticker: ").strip()
            get_stock_info(ticker)

        elif choice == "2":
            ticker = input("  Ticker: ").strip()
            period = input("  Period (1mo/3mo/6mo/1y) [default 3mo]: ").strip() or "3mo"
            df = get_historical_data(ticker, period)
            plot_price_and_rsi(ticker, df)

        elif choice == "3":
            raw = input("  Tickers (comma-separated, e.g. AAPL,MSFT,TSLA): ")
            tickers = [t.strip() for t in raw.split(",")]
            period = input("  Period [default 3mo]: ").strip() or "3mo"
            compare_tickers(tickers, period)

        elif choice == "4":
            ticker = input("  Ticker: ").strip()
            get_earnings(ticker)

        elif choice == "5":
            ticker = input("  Ticker: ").strip()
            limit = input("  How many articles? [default 5]: ").strip()
            get_news(ticker, int(limit) if limit.isdigit() else 5)

        elif choice == "6":
            ticker = input("  Ticker: ").strip()
            period = input("  Period [default 3mo]: ").strip() or "3mo"
            df = get_historical_data(ticker, period)
            export_to_csv(ticker, df)

        elif choice == "7":
            print("\n  Bye.")
            break

        else:
            print("  Invalid option.")
