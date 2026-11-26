import matplotlib.pyplot as plt
import matplotlib.dates as mdates

C_HIST, C_MA, C_FC = "#1f77b4", "#ff7f0e", "#d62728"
C_UP, C_DOWN = "#2ca02c", "#d62728"


def plot_forecast(ticker, close, forecast_dates, fc, model_name, horizon, path):
    hist_dates, hist_vals = close.index, close.to_numpy()
    last_price = float(hist_vals[-1])
    ma20 = close.rolling(20).mean()
    ret5 = close.pct_change(5) * 100
    ups, downs = close[ret5 >= 3], close[ret5 <= -3]

    med = fc["median"]
    has_band = "q10" in fc and "q90" in fc
    change_pct = (med[-1] - last_price) / last_price * 100

    fig, axes = plt.subplots(3, 1, figsize=(13, 13), gridspec_kw={"hspace": 0.45})
    fig.suptitle(f"AI Stock Predictor — {ticker} ({model_name}, прогноз на {horizon} торговых дней)",
                 fontsize=14, fontweight="bold")

    ax = axes[0]
    ax.plot(hist_dates, hist_vals, color=C_HIST, lw=1.4, label="Цена закрытия (Close)")
    ax.plot(hist_dates, ma20.values, color=C_MA, lw=1, ls="--", label="MA 20")
    ax.scatter(ups.index, ups.values, marker="^", color=C_UP, s=40, zorder=3,
               label="Рост за 5 дн. ≥ +3%")
    ax.scatter(downs.index, downs.values, marker="v", color=C_DOWN, s=40, zorder=3,
               label="Падение за 5 дн. ≤ −3%")
    ax.set_title("1. Историческая динамика цены")

    ax = axes[1]
    ax.plot(hist_dates[-30:], hist_vals[-30:], color=C_HIST, lw=1.5,
            label="Факт (последние 30 дн.)")
    ax.plot(forecast_dates, med, color=C_FC, lw=2, ls="--", marker="o", ms=4,
            label=f"Прогноз ({model_name})")
    if has_band:
        ax.fill_between(forecast_dates, fc["q10"], fc["q90"], color=C_FC, alpha=0.15,
                        label="Интервал 10–90%")
    ax.axvline(hist_dates[-1], color="black", ls="--", lw=1.5, label="Граница прогноза")
    ax.annotate(f"{med[-1]:.2f} ({change_pct:+.2f}%)", xy=(forecast_dates[-1], med[-1]),
                xytext=(-10, 12), textcoords="offset points", ha="right", fontsize=9,
                bbox=dict(boxstyle="round", fc="white", ec="gray"))
    ax.set_title(f"2. Прогнозируемая цена закрытия на {horizon} торговых дней")

    ax = axes[2]
    ax.plot(hist_dates, hist_vals, color=C_HIST, lw=1.2, label="Фактическая цена (история)")
    ax.plot(forecast_dates, med, color=C_FC, lw=2, marker="o", ms=3, label="Прогноз модели")
    if has_band:
        ax.fill_between(forecast_dates, fc["q10"], fc["q90"], color=C_FC, alpha=0.12,
                        label="Диапазон прогноза")
    ax.axvline(hist_dates[-1], color="black", ls="--", lw=1.8,
               label="Граница: история / прогноз")
    ax.set_title("3. Совместный график: история и прогноз")

    for ax in axes:
        ax.set_ylabel("Цена, USD")
        ax.grid(alpha=0.3)
        ax.legend(loc="upper left", fontsize=9)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.tick_params(axis="x", labelrotation=30)
    axes[-1].set_xlabel("Дата")

    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)