import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

# Yahoo Finance Tool v1.2 — GUI added by Claude Code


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

def fetch_stock_info(ticker: str) -> str:
    info = yf.Ticker(ticker).info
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
        "Analyst":     str(info.get("recommendationKey", "N/A")).upper(),
    }
    lines = [f"{ticker.upper()} — Overview\n{'='*40}"]
    for k, v in fields.items():
        lines.append(f"  {k:<14} {v}")
    return "\n".join(lines)


def fetch_news(ticker: str, limit: int = 5) -> str:
    stock = yf.Ticker(ticker)
    lines = [f"{ticker.upper()} — Recent News\n{'='*40}"]
    try:
        articles = stock.news[:limit]
        if not articles:
            return "No news available."
        for i, article in enumerate(articles, 1):
            title = article.get("title", "No title")
            source = article.get("publisher", "Unknown")
            ts = article.get("providerPublishTime", 0)
            date = datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else "N/A"
            lines.append(f"{i}. [{date}] {title}\n   Source: {source}\n")
    except Exception as e:
        lines.append(f"Error: {e}")
    return "\n".join(lines)


def fetch_earnings(ticker: str) -> str:
    stock = yf.Ticker(ticker)
    lines = [f"{ticker.upper()} — Earnings\n{'='*40}"]
    try:
        cal = stock.calendar
        if cal is not None and not cal.empty:
            lines.append(cal.to_string())
        else:
            lines.append("No upcoming earnings data.")
    except Exception:
        lines.append("Could not retrieve earnings calendar.")
    try:
        hist = stock.quarterly_earnings
        if hist is not None and not hist.empty:
            lines.append("\nQuarterly EPS:\n" + hist.tail(4).to_string())
        else:
            lines.append("\nNo quarterly earnings available.")
    except Exception:
        lines.append("\nCould not retrieve quarterly earnings.")
    return "\n".join(lines)


# --- GUI ---

class YahooFinanceApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Yahoo Finance Tool")
        self.root.geometry("950x680")
        self.root.resizable(True, True)

        self._build_top_bar()
        self._build_tabs()

    def _build_top_bar(self):
        bar = tk.Frame(self.root, bg="#1a1a2e", pady=8)
        bar.pack(fill="x")

        tk.Label(bar, text="Yahoo Finance Tool", bg="#1a1a2e", fg="white",
                 font=("Helvetica", 16, "bold")).pack(side="left", padx=16)

        right = tk.Frame(bar, bg="#1a1a2e")
        right.pack(side="right", padx=16)

        tk.Label(right, text="Ticker:", bg="#1a1a2e", fg="white",
                 font=("Helvetica", 11)).pack(side="left")
        self.ticker_entry = tk.Entry(right, width=10, font=("Helvetica", 11))
        self.ticker_entry.insert(0, "AAPL")
        self.ticker_entry.pack(side="left", padx=(4, 8))

        tk.Label(right, text="Period:", bg="#1a1a2e", fg="white",
                 font=("Helvetica", 11)).pack(side="left")
        self.period_var = tk.StringVar(value="3mo")
        period_menu = ttk.Combobox(right, textvariable=self.period_var,
                                   values=["1mo", "3mo", "6mo", "1y", "2y"],
                                   width=5, state="readonly")
        period_menu.pack(side="left", padx=(4, 12))

        tk.Button(right, text="Load", bg="#e94560", fg="white",
                  font=("Helvetica", 11, "bold"), relief="flat", padx=12,
                  command=self.load_all).pack(side="left")

    def _build_tabs(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_overview = self._text_tab("Overview")
        self.tab_chart    = self._chart_tab()
        self.tab_news     = self._text_tab("News")
        self.tab_earnings = self._text_tab("Earnings")
        self.tab_compare  = self._compare_tab()

    def _text_tab(self, label: str) -> scrolledtext.ScrolledText:
        frame = tk.Frame(self.notebook)
        self.notebook.add(frame, text=label)
        text = scrolledtext.ScrolledText(frame, font=("Courier", 11), wrap="word",
                                          bg="#0f0f1a", fg="#e0e0e0",
                                          insertbackground="white")
        text.pack(fill="both", expand=True)
        return text

    def _chart_tab(self):
        frame = tk.Frame(self.notebook, bg="#0f0f1a")
        self.notebook.add(frame, text="Chart")
        self.chart_frame = frame
        return frame

    def _compare_tab(self):
        frame = tk.Frame(self.notebook)
        self.notebook.add(frame, text="Compare")

        top = tk.Frame(frame)
        top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text="Tickers (comma-separated):",
                 font=("Helvetica", 11)).pack(side="left")
        self.compare_entry = tk.Entry(top, width=30, font=("Helvetica", 11))
        self.compare_entry.insert(0, "AAPL, MSFT, TSLA")
        self.compare_entry.pack(side="left", padx=8)
        tk.Button(top, text="Compare", bg="#e94560", fg="white",
                  font=("Helvetica", 11, "bold"), relief="flat", padx=10,
                  command=self.run_compare).pack(side="left")

        self.compare_frame = tk.Frame(frame, bg="#0f0f1a")
        self.compare_frame.pack(fill="both", expand=True)
        return frame

    # --- Actions ---

    def load_all(self):
        ticker = self.ticker_entry.get().strip().upper()
        period = self.period_var.get()
        if not ticker:
            messagebox.showwarning("Input needed", "Please enter a ticker symbol.")
            return
        self._set_text(self.tab_overview, "Loading...")
        self._set_text(self.tab_news, "Loading...")
        self._set_text(self.tab_earnings, "Loading...")
        self.root.update()

        try:
            self._set_text(self.tab_overview, fetch_stock_info(ticker))
        except Exception as e:
            self._set_text(self.tab_overview, f"Error: {e}")

        try:
            self._set_text(self.tab_news, fetch_news(ticker))
        except Exception as e:
            self._set_text(self.tab_news, f"Error: {e}")

        try:
            self._set_text(self.tab_earnings, fetch_earnings(ticker))
        except Exception as e:
            self._set_text(self.tab_earnings, f"Error: {e}")

        try:
            df = yf.Ticker(ticker).history(period=period)
            df = add_indicators(df)
            self._draw_chart(ticker, df)
        except Exception as e:
            self._set_text(self.tab_overview, f"Chart error: {e}")

    def _draw_chart(self, ticker: str, df: pd.DataFrame):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 5.5), sharex=True,
                                        gridspec_kw={"height_ratios": [3, 1]},
                                        facecolor="#0f0f1a")
        for ax in (ax1, ax2):
            ax.set_facecolor("#0f0f1a")
            ax.tick_params(colors="#aaaaaa")
            for spine in ax.spines.values():
                spine.set_edgecolor("#333355")

        ax1.plot(df.index, df["Close"], color="#4fc3f7", linewidth=1.5, label="Close")
        ax1.plot(df.index, df["MA_20"], color="#ffb74d", linestyle="--", linewidth=1, label="MA 20")
        ax1.plot(df.index, df["MA_50"], color="#ce93d8", linestyle="--", linewidth=1, label="MA 50")
        ax1.set_ylabel("Price (USD)", color="#aaaaaa")
        ax1.legend(fontsize=8, facecolor="#1a1a2e", labelcolor="white")
        ax1.set_title(f"{ticker} — Price & RSI", color="white", fontsize=12)

        ax2.plot(df.index, df["RSI"], color="#b39ddb", linewidth=1)
        ax2.axhline(70, color="#e57373", linestyle="--", linewidth=0.8)
        ax2.axhline(30, color="#81c784", linestyle="--", linewidth=0.8)
        ax2.set_ylabel("RSI", color="#aaaaaa")
        ax2.set_ylim(0, 100)

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    def run_compare(self):
        raw = self.compare_entry.get()
        tickers = [t.strip().upper() for t in raw.split(",") if t.strip()]
        period = self.period_var.get()

        for widget in self.compare_frame.winfo_children():
            widget.destroy()

        fig, ax = plt.subplots(figsize=(11, 5), facecolor="#0f0f1a")
        ax.set_facecolor("#0f0f1a")
        ax.tick_params(colors="#aaaaaa")
        for spine in ax.spines.values():
            spine.set_edgecolor("#333355")

        for ticker in tickers:
            df = yf.Ticker(ticker).history(period=period)
            if not df.empty:
                norm = (df["Close"] / df["Close"].iloc[0]) * 100
                ax.plot(df.index, norm, label=ticker, linewidth=1.5)

        ax.set_title(f"Normalised Comparison ({period}) — base = 100",
                     color="white", fontsize=12)
        ax.set_ylabel("Indexed Price", color="#aaaaaa")
        ax.legend(fontsize=9, facecolor="#1a1a2e", labelcolor="white")
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.compare_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    @staticmethod
    def _set_text(widget: scrolledtext.ScrolledText, text: str):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", text)
        widget.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    app = YahooFinanceApp(root)
    root.mainloop()
