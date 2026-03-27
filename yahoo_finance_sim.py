import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

# Yahoo Finance Tool v1.3


# --- Indicators ---

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["MA_20"] = df["Close"].rolling(20).mean()
    df["MA_50"] = df["Close"].rolling(50).mean()
    df["RSI"]   = calc_rsi(df["Close"])
    return df


# --- Data Fetchers ---

def fetch_stock_info(ticker: str) -> str:
    info = yf.Ticker(ticker).info
    fields = {
        "Name":       info.get("longName", "N/A"),
        "Sector":     info.get("sector", "N/A"),
        "Industry":   info.get("industry", "N/A"),
        "Market Cap": f"${info.get('marketCap', 0):,.0f}",
        "Price":      f"${info.get('currentPrice', 'N/A')}",
        "52W High":   f"${info.get('fiftyTwoWeekHigh', 'N/A')}",
        "52W Low":    f"${info.get('fiftyTwoWeekLow', 'N/A')}",
        "P/E Ratio":  info.get("trailingPE", "N/A"),
        "EPS":        info.get("trailingEps", "N/A"),
        "Dividend":   info.get("dividendYield", "N/A"),
        "Beta":       info.get("beta", "N/A"),
        "Analyst":    str(info.get("recommendationKey", "N/A")).upper(),
    }
    lines = [f"{ticker.upper()} — Overview", "=" * 40]
    for k, v in fields.items():
        lines.append(f"  {k:<14}{v}")
    return "\n".join(lines)


def fetch_news(ticker: str, limit: int = 8) -> str:
    articles = yf.Ticker(ticker).news[:limit]
    lines = [f"{ticker.upper()} — Recent News", "=" * 40, ""]
    if not articles:
        return "No news available."
    for i, article in enumerate(articles, 1):
        content = article.get("content", {})
        title   = content.get("title", "No title")
        source  = content.get("provider", {}).get("displayName", "Unknown")
        pub     = content.get("pubDate", "")
        date    = pub[:10] if pub else "N/A"
        lines.append(f"{i}.  {title}")
        lines.append(f"    {source}  ·  {date}\n")
    return "\n".join(lines)


def fetch_earnings(ticker: str) -> str:
    stock = yf.Ticker(ticker)
    lines = [f"{ticker.upper()} — Earnings", "=" * 40, ""]
    try:
        cal = stock.calendar
        if cal is not None and not cal.empty:
            lines.append("Upcoming:\n" + cal.to_string())
        else:
            lines.append("No upcoming earnings data.")
    except Exception:
        lines.append("Could not retrieve earnings calendar.")
    lines.append("")
    try:
        hist = stock.quarterly_earnings
        if hist is not None and not hist.empty:
            lines.append("Quarterly EPS:\n" + hist.tail(4).to_string())
        else:
            lines.append("No quarterly earnings available.")
    except Exception:
        lines.append("Could not retrieve quarterly earnings.")
    return "\n".join(lines)


# --- GUI ---

BG       = "#1e1e2e"
BG_PANEL = "#2a2a3e"
FG       = "#cdd6f4"
ACCENT   = "#89b4fa"
RED      = "#f38ba8"
GREEN    = "#a6e3a1"
YELLOW   = "#f9e2af"
PURPLE   = "#cba6f7"
FONT     = ("Helvetica", 11)
MONO     = ("Courier", 11)


class YahooFinanceApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Yahoo Finance Tool")
        self.root.geometry("1000x700")
        self.root.configure(bg=BG)

        self._apply_styles()
        self._build_top_bar()
        self._build_tabs()
        self._set_placeholder()

    def _apply_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TNotebook",         background=BG,       borderwidth=0)
        style.configure("TNotebook.Tab",     background=BG_PANEL, foreground=FG,
                        padding=[14, 6],     font=FONT)
        style.map("TNotebook.Tab",
                  background=[("selected", BG)],
                  foreground=[("selected", ACCENT)])

        style.configure("TCombobox", fieldbackground=BG_PANEL, background=BG_PANEL,
                        foreground=FG, arrowcolor=FG)

        style.configure("Load.TButton", background=ACCENT, foreground=BG,
                        font=("Helvetica", 11, "bold"), padding=[14, 6])
        style.map("Load.TButton",
                  background=[("active", PURPLE)])

        style.configure("Compare.TButton", background=GREEN, foreground=BG,
                        font=("Helvetica", 11, "bold"), padding=[10, 5])
        style.map("Compare.TButton",
                  background=[("active", YELLOW)])

    def _build_top_bar(self):
        bar = tk.Frame(self.root, bg=BG_PANEL, pady=10)
        bar.pack(fill="x")

        tk.Label(bar, text="Yahoo Finance Tool", bg=BG_PANEL, fg=ACCENT,
                 font=("Helvetica", 15, "bold")).pack(side="left", padx=16)

        # Right-side controls
        right = tk.Frame(bar, bg=BG_PANEL)
        right.pack(side="right", padx=16)

        tk.Label(right, text="Ticker:", bg=BG_PANEL, fg=FG, font=FONT).pack(side="left")
        self.ticker_entry = tk.Entry(right, width=9, font=FONT,
                                     bg=BG, fg=FG, insertbackground=FG,
                                     relief="flat", bd=4)
        self.ticker_entry.insert(0, "AAPL")
        self.ticker_entry.pack(side="left", padx=(4, 12))

        tk.Label(right, text="Period:", bg=BG_PANEL, fg=FG, font=FONT).pack(side="left")
        self.period_var = tk.StringVar(value="3mo")
        period_cb = ttk.Combobox(right, textvariable=self.period_var,
                                  values=["1mo", "3mo", "6mo", "1y", "2y"],
                                  width=5, state="readonly")
        period_cb.pack(side="left", padx=(4, 14))

        ttk.Button(right, text="Load", style="Load.TButton",
                   command=self.load_all).pack(side="left")

    def _make_text_tab(self, label: str):
        frame = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(frame, text=f"  {label}  ")
        text = scrolledtext.ScrolledText(
            frame, font=MONO, wrap="word",
            bg=BG, fg=FG, insertbackground=FG,
            selectbackground=ACCENT, selectforeground=BG,
            relief="flat", bd=10, state="disabled"
        )
        text.pack(fill="both", expand=True)
        return text

    def _build_tabs(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(8, 12))

        self.tab_overview = self._make_text_tab("Overview")
        self._build_chart_tab()
        self.tab_news     = self._make_text_tab("News")
        self.tab_earnings = self._make_text_tab("Earnings")
        self._build_compare_tab()

    def _build_chart_tab(self):
        self.chart_frame = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.chart_frame, text="  Chart  ")

    def _build_compare_tab(self):
        frame = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(frame, text="  Compare  ")

        top = tk.Frame(frame, bg=BG, pady=10)
        top.pack(fill="x", padx=12)

        tk.Label(top, text="Tickers (comma-separated):",
                 bg=BG, fg=FG, font=FONT).pack(side="left")
        self.compare_entry = tk.Entry(top, width=28, font=FONT,
                                       bg=BG_PANEL, fg=FG, insertbackground=FG,
                                       relief="flat", bd=4)
        self.compare_entry.insert(0, "AAPL, MSFT, TSLA")
        self.compare_entry.pack(side="left", padx=(6, 12))

        ttk.Button(top, text="Compare", style="Compare.TButton",
                   command=self.run_compare).pack(side="left")

        self.compare_plot_frame = tk.Frame(frame, bg=BG)
        self.compare_plot_frame.pack(fill="both", expand=True)

    def _set_placeholder(self):
        self._write(self.tab_overview,
                    "Enter a ticker above and click  Load  to get started.\n\n"
                    "Example tickers:  AAPL  TSLA  MSFT  AMZN  NVDA")
        self._write(self.tab_news,
                    "News will appear here after loading a ticker.")
        self._write(self.tab_earnings,
                    "Earnings data will appear here after loading a ticker.")

    # --- Load ---

    def load_all(self):
        ticker = self.ticker_entry.get().strip().upper()
        if not ticker:
            messagebox.showwarning("Input needed", "Please enter a ticker symbol.")
            return

        period = self.period_var.get()
        self._write(self.tab_overview, f"Loading {ticker}...")
        self._write(self.tab_news,     "Loading news...")
        self._write(self.tab_earnings, "Loading earnings...")
        self.root.update()

        # Overview
        try:
            self._write(self.tab_overview, fetch_stock_info(ticker))
        except Exception as e:
            self._write(self.tab_overview, f"Error fetching overview:\n{e}")

        # News
        try:
            self._write(self.tab_news, fetch_news(ticker))
        except Exception as e:
            self._write(self.tab_news, f"Error fetching news:\n{e}")

        # Earnings
        try:
            self._write(self.tab_earnings, fetch_earnings(ticker))
        except Exception as e:
            self._write(self.tab_earnings, f"Error fetching earnings:\n{e}")

        # Chart
        try:
            df = yf.Ticker(ticker).history(period=period)
            if df.empty:
                raise ValueError("No price data returned.")
            self._draw_chart(ticker, add_indicators(df))
        except Exception as e:
            for w in self.chart_frame.winfo_children():
                w.destroy()
            tk.Label(self.chart_frame, text=f"Chart error: {e}",
                     bg=BG, fg=RED, font=FONT).pack(pady=40)

    # --- Chart ---

    def _draw_chart(self, ticker: str, df: pd.DataFrame):
        for w in self.chart_frame.winfo_children():
            w.destroy()

        fig, (ax1, ax2) = plt.subplots(
            2, 1, figsize=(11, 5.5), sharex=True,
            gridspec_kw={"height_ratios": [3, 1]},
            facecolor=BG
        )
        for ax in (ax1, ax2):
            ax.set_facecolor(BG_PANEL)
            ax.tick_params(colors=FG, labelsize=8)
            for spine in ax.spines.values():
                spine.set_edgecolor("#44475a")

        ax1.plot(df.index, df["Close"], color=ACCENT,  linewidth=1.8, label="Close")
        ax1.plot(df.index, df["MA_20"], color=YELLOW,  linewidth=1,   linestyle="--", label="MA 20")
        ax1.plot(df.index, df["MA_50"], color=PURPLE,  linewidth=1,   linestyle="--", label="MA 50")
        ax1.set_ylabel("Price (USD)", color=FG, fontsize=9)
        ax1.set_title(f"{ticker} — Price & RSI", color=FG, fontsize=12, pad=8)
        ax1.legend(fontsize=8, facecolor=BG_PANEL, labelcolor=FG, edgecolor="#44475a")

        ax2.plot(df.index, df["RSI"], color=PURPLE, linewidth=1.2)
        ax2.axhline(70, color=RED,   linestyle="--", linewidth=0.8, label="Overbought 70")
        ax2.axhline(30, color=GREEN, linestyle="--", linewidth=0.8, label="Oversold 30")
        ax2.fill_between(df.index, df["RSI"], 70,
                         where=(df["RSI"] >= 70), alpha=0.15, color=RED)
        ax2.fill_between(df.index, df["RSI"], 30,
                         where=(df["RSI"] <= 30), alpha=0.15, color=GREEN)
        ax2.set_ylabel("RSI", color=FG, fontsize=9)
        ax2.set_ylim(0, 100)
        ax2.legend(fontsize=7, facecolor=BG_PANEL, labelcolor=FG, edgecolor="#44475a")

        fig.tight_layout(pad=1.5)
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    # --- Compare ---

    def run_compare(self):
        raw     = self.compare_entry.get()
        tickers = [t.strip().upper() for t in raw.split(",") if t.strip()]
        period  = self.period_var.get()

        for w in self.compare_plot_frame.winfo_children():
            w.destroy()

        fig, ax = plt.subplots(figsize=(11, 5), facecolor=BG)
        ax.set_facecolor(BG_PANEL)
        ax.tick_params(colors=FG, labelsize=8)
        for spine in ax.spines.values():
            spine.set_edgecolor("#44475a")

        colors = [ACCENT, GREEN, YELLOW, PURPLE, RED, "#fab387", "#94e2d5"]
        for i, ticker in enumerate(tickers):
            df = yf.Ticker(ticker).history(period=period)
            if not df.empty:
                norm = (df["Close"] / df["Close"].iloc[0]) * 100
                ax.plot(df.index, norm, label=ticker,
                        linewidth=1.8, color=colors[i % len(colors)])

        ax.set_title(f"Normalised Comparison ({period}) — base = 100",
                     color=FG, fontsize=12, pad=8)
        ax.set_ylabel("Indexed Price", color=FG, fontsize=9)
        ax.legend(fontsize=9, facecolor=BG_PANEL, labelcolor=FG, edgecolor="#44475a")
        fig.tight_layout(pad=1.5)

        canvas = FigureCanvasTkAgg(fig, master=self.compare_plot_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    # --- Helpers ---

    @staticmethod
    def _write(widget: scrolledtext.ScrolledText, text: str):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", text)
        widget.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    YahooFinanceApp(root)
    root.mainloop()
