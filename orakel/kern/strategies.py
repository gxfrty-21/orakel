from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
import pandas as pd

# Alle Signale sind kausal: Signal an Kerze i nutzt ausschliesslich Kerzen <= i.
# Der Backtest eröffnet erst zur Eröffnung von Kerze i+1 — nie zum selben Schlusskurs.


def _ema(reihe: pd.Series, spanne: int) -> pd.Series:
    return reihe.ewm(span=spanne, adjust=False, min_periods=spanne).mean()


def _rsi(close: pd.Series, periode: int) -> pd.Series:
    delta = close.diff()
    gewinn = delta.clip(lower=0.0)
    verlust = (-delta).clip(lower=0.0)
    avg_g = gewinn.ewm(alpha=1 / periode, adjust=False, min_periods=periode).mean()
    avg_v = verlust.ewm(alpha=1 / periode, adjust=False, min_periods=periode).mean()
    rs = avg_g / avg_v.replace(0.0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50.0)


def atr(df: pd.DataFrame, periode: int = 14) -> pd.Series:
    hoch, tief, schluss = df["high"], df["low"], df["close"]
    vor = schluss.shift(1)
    tr = pd.concat([hoch - tief, (hoch - vor).abs(), (tief - vor).abs()], axis=1).max(axis=1)
    return tr.rolling(periode, min_periods=periode).mean()


def _zustand(einstieg: pd.Series, ausstieg: pd.Series) -> pd.Series:
    """Ereignisse in eine Positionshaltung (0/1) übersetzen. Ausstieg gewinnt am selben Balken."""
    s = pd.Series(np.nan, index=einstieg.index, dtype="float64")
    s[einstieg.fillna(False)] = 1.0
    s[ausstieg.fillna(False)] = 0.0
    return s.ffill().fillna(0.0)


def _ema_cross(df: pd.DataFrame, p: dict[str, Any]) -> pd.Series:
    fast, slow = _ema(df["close"], int(p["fast"])), _ema(df["close"], int(p["slow"]))
    return _zustand(fast > slow, fast < slow)


def _donchian(df: pd.DataFrame, p: dict[str, Any]) -> pd.Series:
    n = int(p["lookback"])
    ober = df["high"].rolling(n, min_periods=n).max().shift(1)
    unter = df["low"].rolling(n, min_periods=n).min().shift(1)
    return _zustand(df["close"] > ober, df["close"] < unter)


def _rsi_reversion(df: pd.DataFrame, p: dict[str, Any]) -> pd.Series:
    r = _rsi(df["close"], int(p.get("periode", 14)))
    return _zustand(r < float(p["buy_below"]), r > float(p["exit_above"]))


def _momentum(df: pd.DataFrame, p: dict[str, Any]) -> pd.Series:
    n = int(p["periode"])
    roc = df["close"].pct_change(n)
    return _zustand(roc > float(p.get("schwelle", 0.0)), roc < 0.0)


def _trend_regime(df: pd.DataFrame, _p: dict[str, Any]) -> pd.Series:
    """Vorab festgelegter Trendfilter ohne Parameteroptimierung.

    Long nur, wenn der Schlusskurs über EMA200 liegt **und** EMA50 über EMA200
    liegt. Ausstieg, sobald der Schlusskurs unter EMA50 fällt. Die beiden
    Perioden sind bewusst fest und nicht Teil des Research-Rasters: Damit ist
    dieser Kandidat ein einzelner, vorab registrierter Test und keine weitere
    Optimierungsachse.
    """
    close = df["close"]
    schnell = _ema(close, 50)
    langsam = _ema(close, 200)
    return _zustand((close > langsam) & (schnell > langsam), close < schnell)


@dataclass(frozen=True, slots=True)
class Signalplan:
    """Kausaler Plan für eine Long-Position.

    ``ziel`` ist die 0/1-Zielhaltung. ``stop`` ist optional und enthält je
    Bar mit positivem Ziel den Stop-Preis; ``None`` bedeutet ATR-Fallback. Bei
    ``reentry_sperre`` bleibt das Instrument nach einem Stop gesperrt, bis das
    Ziel wieder neutral war. Die Array-Schnittstelle bleibt kompatibel, damit
    bestehende Konsumenten zunächst nur das Ziel lesen können.
    """

    ziel: np.ndarray
    stop: np.ndarray | None = None
    reentry_sperre: bool = False

    @classmethod
    def aus_ziel(cls, ziel: Any) -> "Signalplan":
        """Erzeugt den rückwärtskompatiblen Plan ohne Stop und Sperre."""
        return cls(ziel=np.asarray(ziel, dtype=float))

    def __len__(self) -> int:
        return len(self.ziel)

    def __getitem__(self, index: Any) -> Any:
        return self.ziel[index]

    def __array__(self, dtype: Any = None, copy: Any = None) -> np.ndarray:
        werte = np.asarray(self.ziel, dtype=dtype)
        return werte.copy() if copy else werte


def _h1_retest(df: pd.DataFrame, p: dict[str, Any]) -> Signalplan:
    """H1-Retest: Breakout, Berührung des Levels und spätere Bestätigung.

    Das Level wird am Breakout festgeschrieben. Der Retest muss das Level
    berühren, ohne darunter zu schliessen; erst ein späterer H1-Schluss über
    dem Level setzt das Einstiegssignal. Der Stop liegt unter dem tiefsten
    Retest-Tief. Alle Werte sind aus abgeschlossenen Kerzen berechnet.
    """
    n = len(df)
    ziel = np.zeros(n, dtype=float)
    stop = np.full(n, np.nan, dtype=float)
    lookback = max(1, int(p["lookback"]))
    retest_fenster = max(1, int(p["retest_fenster"]))
    puffer = max(0.0, float(p["stop_puffer_pct"]))

    level = (
        df["high"].rolling(lookback, min_periods=lookback).max().shift(1)
        .to_numpy(dtype=float)
    )
    close = df["close"].to_numpy(dtype=float)
    low = df["low"].to_numpy(dtype=float)

    in_position = False
    breakout_level = np.nan
    positions_stop = np.nan
    retest_tief = np.nan
    retest_bar = -1
    setup_bar = -1

    for i in range(n):
        if in_position:
            # Ein Schluss unter dem festgeschriebenen Level beendet die
            # Position; sonst bleibt die Zielhaltung long.
            if close[i] < breakout_level:
                in_position = False
                continue
            ziel[i] = 1.0
            # Halte-Bars tragen denselben Stop: Ein Walk-Forward-Testfenster
            # kann mitten in der Haltedauer beginnen.
            stop[i] = positions_stop
            continue

        # Das Fenster umfasst die Kerzen setup_bar+1 bis setup_bar+F. Es endet
        # auch, wenn der Ausbruch vor der Bestätigung scheitert.
        if setup_bar >= 0 and (i - setup_bar > retest_fenster or close[i] < breakout_level):
            setup_bar = -1

        if setup_bar < 0:
            if np.isfinite(level[i]) and close[i] > level[i]:
                setup_bar = i
                breakout_level = float(level[i])
                retest_tief = np.nan
                retest_bar = -1
            continue

        if low[i] <= breakout_level:
            if retest_bar < 0:
                retest_bar = i
                retest_tief = float(low[i])
            else:
                retest_tief = min(retest_tief, float(low[i]))
        if retest_bar >= 0 and i > retest_bar and close[i] > breakout_level:
            stop_wert = retest_tief * (1.0 - puffer)
            if np.isfinite(stop_wert) and stop_wert > 0:
                ziel[i] = 1.0
                stop[i] = stop_wert
                positions_stop = stop_wert
                in_position = True
            setup_bar = -1

    return Signalplan(ziel=ziel, stop=stop, reentry_sperre=True)


def _level_reentry(df: pd.DataFrame, p: dict[str, Any]) -> Signalplan:
    """Level-Wiedereinstieg: Kauf an der Unterstützung, Wiedereinstieg am nächsten Level.

    Regeln, ausschliesslich Long und kausal aus abgeschlossenen Kerzen:

    - Level unten = tiefstes Tief der letzten ``lookback`` Kerzen vor der
      aktuellen Kerze. Level oben = höchstes Hoch derselben Spanne.
    - Einstieg: Die Kerze berührt das untere Level (Tief <= Level) und schliesst
      wieder darüber. Der Schluss darüber ist die Bestätigung; Order-Flow-
      Absorption lässt sich mit Kerzen nicht messen und wird nicht nachgebildet.
    - Stop: unter dem tiefsten Tief der Einstiegskerze, abzüglich Puffer.
    - Ziel: das obere Level, wie es beim Einstieg festgeschrieben wird. Die
      Position endet, sobald eine Kerze darauf oder darüber schliesst.
    - Nach einem Stop oder einem Bruch des Levels ist der nächste Einstieg erst
      an einem anderen Level erlaubt: mindestens ``abstand_atr`` × ATR(14)
      entfernt vom gescheiterten Level. Ein sofortiger Wiedereinstieg an
      derselben Stelle entfällt damit. Nach einem erreichten Ziel gilt die
      Sperre nicht.

    Der Backtest führt Stop und Ziel aus; das Ziel wird über den Schlusskurs
    erkannt und zur folgenden Eröffnung verkauft, nicht als Limitorder im Bar.
    """
    n = len(df)
    ziel = np.zeros(n, dtype=float)
    stop = np.full(n, np.nan, dtype=float)
    lookback = max(2, int(p["lookback"]))
    puffer = max(0.0, float(p["stop_puffer_pct"]))
    abstand = max(0.0, float(p["abstand_atr"]))

    hoch = df["high"].to_numpy(dtype=float)
    tief = df["low"].to_numpy(dtype=float)
    close = df["close"].to_numpy(dtype=float)
    level_unten = (
        df["low"].rolling(lookback, min_periods=lookback).min().shift(1)
        .to_numpy(dtype=float)
    )
    level_oben = (
        df["high"].rolling(lookback, min_periods=lookback).max().shift(1)
        .to_numpy(dtype=float)
    )
    atr_werte = atr(df, 14).to_numpy(dtype=float)

    in_position = False
    positions_stop = np.nan
    ziel_preis = np.nan
    level = np.nan
    gescheitertes_level = np.nan

    for i in range(n):
        if in_position:
            if tief[i] <= positions_stop:
                # Stop: Das Level ist verbraucht, der nächste Einstieg braucht
                # ein anderes Level.
                gescheitertes_level = level
                in_position = False
                continue
            if close[i] >= ziel_preis:
                # Ziel erreicht: Das Level ist nicht gescheitert, die Sperre
                # für das nächste Level entfällt.
                gescheitertes_level = np.nan
                in_position = False
                continue
            if close[i] < level:
                # Schluss unter dem Level: Position endet, Level ist verbraucht.
                gescheitertes_level = level
                in_position = False
                continue
            ziel[i] = 1.0
            # Halte-Bars tragen denselben Stop: Ein Walk-Forward-Testfenster
            # kann mitten in der Haltedauer beginnen.
            stop[i] = positions_stop
            continue

        if not np.isfinite(level_unten[i]) or not np.isfinite(level_oben[i]):
            continue
        if not np.isfinite(atr_werte[i]) or atr_werte[i] <= 0:
            continue
        # Berührung und Bestätigung: Der Schluss muss wieder über dem Level liegen.
        if tief[i] > level_unten[i] or close[i] <= level_unten[i]:
            continue
        # Das Ziel muss über dem Schlusskurs liegen, sonst gibt es keinen Raum.
        if level_oben[i] <= close[i]:
            continue
        if (np.isfinite(gescheitertes_level)
                and abs(level_unten[i] - gescheitertes_level) < abstand * atr_werte[i]):
            continue
        stop_wert = min(tief[i], level_unten[i]) * (1.0 - puffer)
        if not np.isfinite(stop_wert) or stop_wert <= 0 or stop_wert >= close[i]:
            continue

        ziel[i] = 1.0
        stop[i] = stop_wert
        positions_stop = stop_wert
        ziel_preis = level_oben[i]
        level = level_unten[i]
        in_position = True

    return Signalplan(ziel=ziel, stop=stop, reentry_sperre=False)


def _hvn_zone(
    hoch: np.ndarray, tief: np.ndarray, volumen: np.ndarray,
    ende: int, fenster: int, breite: float,
) -> tuple[float, float] | None:
    """Volumenprofil-Zone aus den ``fenster`` Kerzen vor ``ende``.

    Das Tick-Volumen jeder Kerze wird gleichmässig auf die Preisfelder
    verteilt, die ihre Spanne berührt. Die Zone ist das Feld mit dem höchsten
    kumulierten Volumen; bei Gleichstand gewinnt das tiefere Feld. Alle Daten
    liegen vor ``ende``, also vor der Signal-Kerze.
    """
    if ende < fenster or fenster < 2 or breite <= 0:
        return None
    h = hoch[ende - fenster:ende]
    t = tief[ende - fenster:ende]
    v = volumen[ende - fenster:ende]
    gueltig = np.isfinite(h) & np.isfinite(t) & np.isfinite(v)
    if not np.any(gueltig):
        return None
    h, t, v = h[gueltig], t[gueltig], v[gueltig]
    unten, oben = float(np.min(t)), float(np.max(h))
    if not np.isfinite(unten) or not np.isfinite(oben) or oben <= unten:
        return None
    anzahl = int(np.ceil((oben - unten) / breite))
    if anzahl < 1:
        return None
    if anzahl > 200:
        # Sehr breite Spanne: Breite so vergrössern, dass höchstens 200
        # Felder entstehen. Die Zone wird dadurch breiter, nicht feiner.
        breite = (oben - unten) / 200
        anzahl = 200
    historie = np.zeros(anzahl, dtype=float)
    for j in range(len(h)):
        von = int(np.floor((t[j] - unten) / breite))
        bis = int(np.floor((h[j] - unten) / breite))
        von = max(0, min(anzahl - 1, von))
        bis = max(0, min(anzahl - 1, bis))
        if bis < von:
            continue
        historie[von:bis + 1] += float(v[j]) / (bis - von + 1)
    if float(historie.sum()) <= 0:
        return None
    bester = int(np.argmax(historie))
    mitte = unten + (bester + 0.5) * breite
    return mitte - breite / 2, mitte + breite / 2


def _hvn_absorption(df: pd.DataFrame, p: dict[str, Any]) -> Signalplan:
    """Orderflow-Näherung mit HVN, Imbalance, Absorption und Heatmap.

    Ausschliesslich Long und kausal. Die Short-Regeln sind gespiegelt, aber
    der unveränderte Richter ist long-only und führt sie nicht aus.

    - HVN: Volumenprofil der letzten ``profil_fenster`` Kerzen; die Zone ist
      das Preisfeld mit dem höchsten Tick-Volumen, Breite ``zone_atr`` × ATR(14).
    - Heatmap: mindestens ``min_touches`` Berührungen der Zone in den letzten
      ``touch_fenster`` Kerzen.
    - Imbalance: in den letzten ``setup_fenster`` Kerzen gibt es eine bärische
      Kerze mit Körperanteil ``>= imbalance_body``, die die Zone berührt.
    - Absorption: aktuelle Kerze mit Tick-Volumen ``>= absorp_vol`` × dem
      Durchschnitt der letzten 20 Kerzen, Körperanteil ``<= absorp_body``,
      unterem Dochtanteil ``>= absorp_wick``, Schluss über dem Eröffnungskurs
      und zurück in oder über der Zone.
    - Spread-Filter: aktueller Spread höchstens 1,5 × dem Median der letzten
      40 Kerzen. Fehlt der Spread oder ist der Median null, wird nicht gefiltert.
    - Einstieg: Signal am Kerzenschluss, Ausführung zur folgenden Eröffnung.
    - Stop: unter dem Einstiegstief bzw. der Zone minus ``stop_puffer_atr`` × ATR.
    - Ziel: ``tp_r`` × Risiko, erkannt am Schlusskurs; ``max_hold`` Kerzen.
    """
    n = len(df)
    ziel = np.zeros(n, dtype=float)
    stop = np.full(n, np.nan, dtype=float)
    if n < 3:
        return Signalplan(ziel=ziel, stop=stop, reentry_sperre=False)

    profil = max(2, int(p["profil_fenster"]))
    zone_atr = max(0.05, float(p["zone_atr"]))
    absorp_vol = max(0.0, float(p["absorp_vol"]))
    imbalance_body = max(0.0, min(1.0, float(p["imbalance_body"])))
    absorp_body = max(0.0, min(1.0, float(p["absorp_body"])))
    absorp_wick = max(0.0, min(1.0, float(p["absorp_wick"])))
    setup_fenster = max(1, int(p["setup_fenster"]))
    touch_fenster = max(1, int(p["touch_fenster"]))
    min_touches = max(1, int(p["min_touches"]))
    stop_puffer_atr = max(0.0, float(p["stop_puffer_atr"]))
    tp_r = max(0.1, float(p["tp_r"]))
    max_hold = max(1, int(p["max_hold"]))

    # Feste Fenster der Näherung. Nur die Rasterwerte oben sind optimierbar.
    volumen_fenster = 20
    spread_fenster = 40
    spread_faktor = 1.5
    zonen_puffer_atr = 0.25

    offen = df["open"].to_numpy(dtype=float)
    hoch = df["high"].to_numpy(dtype=float)
    tief = df["low"].to_numpy(dtype=float)
    close = df["close"].to_numpy(dtype=float)
    volumen_serie = (
        df["tick_volume"] if "tick_volume" in df.columns else df["volume"]
    )
    volumen_serie = volumen_serie.fillna(0.0)
    volumen = volumen_serie.to_numpy(dtype=float)
    if "spread" in df:
        spread = df["spread"].fillna(0.0).to_numpy(dtype=float)
    else:
        spread = np.zeros(n, dtype=float)

    spanne = np.maximum(hoch - tief, 1e-12)
    koerper = np.abs(close - offen) / spanne
    docht_unten = (np.minimum(offen, close) - tief) / spanne
    atr_werte = atr(df, 14).to_numpy(dtype=float)
    vol_avg = (
        volumen_serie.rolling(volumen_fenster, min_periods=volumen_fenster)
        .mean().shift(1).to_numpy(dtype=float)
    )
    spread_median = (
        df["spread"].fillna(0.0)
        .rolling(spread_fenster, min_periods=10).median().shift(1)
        .to_numpy(dtype=float)
        if "spread" in df else np.full(n, np.nan, dtype=float)
    )
    spread_ok = np.ones(n, dtype=bool)
    spread_gueltig = np.isfinite(spread_median) & (spread_median > 0)
    spread_ok[spread_gueltig] = (
        spread[spread_gueltig] <= spread_faktor * spread_median[spread_gueltig]
    )

    in_position = False
    positions_stop = np.nan
    ziel_preis = np.nan
    entry_bar = -1

    for i in range(max(profil, 20, 40) + 1, n):
        if in_position:
            if tief[i] <= positions_stop:
                in_position = False
                continue
            if close[i] >= ziel_preis:
                in_position = False
                continue
            if i - entry_bar >= max_hold:
                in_position = False
                continue
            ziel[i] = 1.0
            stop[i] = positions_stop
            continue

        if not spread_ok[i]:
            continue
        if not np.isfinite(vol_avg[i]) or vol_avg[i] <= 0:
            continue
        if volumen[i] < absorp_vol * vol_avg[i]:
            continue
        if koerper[i] > absorp_body or docht_unten[i] < absorp_wick:
            continue
        if close[i] <= offen[i]:
            continue
        if not np.isfinite(atr_werte[i - 1]) or atr_werte[i - 1] <= 0:
            continue

        zone = _hvn_zone(
            hoch, tief, volumen, i, profil, zone_atr * atr_werte[i - 1],
        )
        if zone is None:
            continue
        zone_unten, zone_oben = zone
        if close[i - 1] <= zone_oben:
            continue
        if tief[i] > zone_oben or hoch[i] < zone_unten:
            continue
        if close[i] < zone_unten or close[i] > zone_oben + zonen_puffer_atr * atr_werte[i]:
            continue

        beruehrungen = 0
        for j in range(max(0, i - touch_fenster), i):
            if tief[j] <= zone_oben and hoch[j] >= zone_unten:
                beruehrungen += 1
        if beruehrungen < min_touches:
            continue

        imbalance = False
        for j in range(max(0, i - setup_fenster), i):
            if (
                close[j] < offen[j]
                and koerper[j] >= imbalance_body
                and tief[j] <= zone_oben
                and hoch[j] >= zone_unten
            ):
                imbalance = True
                break
        if not imbalance:
            continue

        stop_wert = min(tief[i], zone_unten) - stop_puffer_atr * atr_werte[i]
        if (
            not np.isfinite(stop_wert)
            or stop_wert <= 0
            or stop_wert >= close[i]
        ):
            continue

        ziel[i] = 1.0
        stop[i] = stop_wert
        positions_stop = stop_wert
        ziel_preis = close[i] + tp_r * (close[i] - stop_wert)
        entry_bar = i
        in_position = True

    return Signalplan(ziel=ziel, stop=stop, reentry_sperre=False)


@dataclass(frozen=True, slots=True)
class Strategie:
    name: str
    beschreibung: str
    warmup: int
    rechner: Callable[[pd.DataFrame, dict[str, Any]], pd.Series | Signalplan]
    grid: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    # Paare, bei denen der erste Parameter kleiner als der zweite bleiben muss.
    parameter_ordnung: tuple[tuple[str, str], ...] = ()

    def signale(self, df: pd.DataFrame, parameter: dict[str, Any]) -> Signalplan | np.ndarray:
        werte = self.rechner(df, parameter)
        if isinstance(werte, Signalplan):
            return werte
        return werte.to_numpy(dtype=float)

    def schluessel(self, parameter: dict[str, Any]) -> str:
        teile = ",".join(f"{k}={parameter[k]}" for k in sorted(parameter))
        return f"{self.name}|{teile}"


def strategien(cfg: Any, *, zeitrahmen: str | None = None) -> dict[str, Strategie]:
    """Baut das Strategienraster für ein Bewertungsraster.

    ``zeitrahmen`` beschränkt das Raster auf den tatsächlich gelesenen
    Zeitrahmen. H1 bleibt zusätzlich an ``richter_zeitrahmen = "H1"``
    gebunden; der Paper-Takt übergibt ``M15`` und kann die H1-Strategie
    deshalb nicht aktivieren.
    """
    r = cfg["research"]
    richter = cfg.richter_zeitrahmen
    raster = str(zeitrahmen or richter).upper()
    ema_grid = [{"fast": f, "slow": s} for f in r["ema_fast"] for s in r["ema_slow"] if f < s]
    don_grid = [{"lookback": n} for n in r["donchian"]]
    rsi_grid = [
        {"periode": 14, "buy_below": b, "exit_above": e}
        for b in r["rsi_buy"] for e in r["rsi_exit"] if b < e
    ]
    roc_grid = [{"periode": n, "schwelle": 0.0} for n in r["roc_period"]]
    # H1-Retest nur mit H1-Daten: Der Richter muss H1 bewerten, und das
    # übergebene Raster darf nicht auf M15 beschränkt sein. Paper übergibt M15.
    h1_aktiv = richter == "H1" and raster == "H1"
    retest_grid = []
    level_grid = []
    hvn_grid = []
    if h1_aktiv:
        retest_grid = [
            {"lookback": lookback, "retest_fenster": fenster, "stop_puffer_pct": puffer}
            for lookback in r.get("h1_retest_lookback", ())
            for fenster in r.get("h1_retest_fenster", ())
            for puffer in r.get("h1_retest_stop_puffer_pct", ())
        ]
        # Level-Wiedereinstieg nur mit H1-Daten, wie der H1-Retest. Der
        # Paper-Takt bleibt M15 und sieht diese Strategie deshalb nicht.
        level_grid = [
            {"lookback": lookback, "stop_puffer_pct": puffer, "abstand_atr": abstand}
            for lookback in r.get("level_reentry_lookback", ())
            for puffer in r.get("level_reentry_stop_puffer_pct", ())
            for abstand in r.get("level_reentry_abstand_atr", ())
        ]
        hvn_grid = [
            {
                "profil_fenster": n,
                "zone_atr": zone,
                "absorp_vol": vol,
                "imbalance_body": imbalance,
                "absorp_body": body,
                "absorp_wick": wick,
                "setup_fenster": setup,
                "touch_fenster": touch,
                "min_touches": min_touch,
                "stop_puffer_atr": puffer,
                "tp_r": tp,
                "max_hold": hold,
            }
            for n in r.get("hvn_profil_fenster", ())
            for zone in r.get("hvn_zone_atr", ())
            for vol in r.get("hvn_absorp_vol", ())
            for imbalance in r.get("hvn_imbalance_body", ())
            for body in r.get("hvn_absorp_body", ())
            for wick in r.get("hvn_absorp_wick", ())
            for setup in r.get("hvn_setup_fenster", ())
            for touch in r.get("hvn_touch_fenster", ())
            for min_touch in r.get("hvn_min_touches", ())
            for puffer in r.get("hvn_stop_puffer_atr", ())
            for tp in r.get("hvn_tp_r", ())
            for hold in r.get("hvn_max_hold", ())
        ]

    auswahl = {
        "ema_cross": Strategie(
            name="ema_cross",
            beschreibung="Trendfolge: Long, solange der schnelle EMA über dem langsamen liegt. "
                         "Ausstieg bei Gegenkreuzung.",
            warmup=110,
            rechner=_ema_cross,
            grid=tuple(ema_grid),
            parameter_ordnung=(("fast", "slow"),),
        ),
        "donchian": Strategie(
            name="donchian",
            beschreibung="Ausbruch: Long über dem Hoch der letzten N Kerzen, Ausstieg unter dem Tief. "
                         "Klassischer Trendfolger ohne Prognose.",
            warmup=60,
            rechner=_donchian,
            grid=tuple(don_grid),
        ),
        "rsi_reversion": Strategie(
            name="rsi_reversion",
            beschreibung="Rücksetzer-Kauf: Einstieg bei überverkauftem RSI, Ausstieg bei Erholung. "
                         "Gegenläufer im Seitwärtsmarkt.",
            warmup=30,
            rechner=_rsi_reversion,
            grid=tuple(rsi_grid),
            parameter_ordnung=(("buy_below", "exit_above"),),
        ),
        "momentum": Strategie(
            name="momentum",
            beschreibung="Momentum: Long, wenn die Rendite der letzten N Kerzen positiv ist, "
                         "Ausstieg bei negativer Rendite.",
            warmup=50,
            rechner=_momentum,
            grid=tuple(roc_grid),
        ),
        "trend_regime": Strategie(
            name="trend_regime",
            beschreibung="Trendregime: Long nur über EMA200 und mit EMA50 über EMA200; "
                         "Ausstieg unter EMA50. Feste Perioden, keine Optimierung.",
            warmup=250,
            rechner=_trend_regime,
            grid=(({"fast": 50, "slow": 200}),),
        ),
    }
    if retest_grid:
        auswahl["h1_retest"] = Strategie(
            name="h1_retest",
            beschreibung="H1-Retest: Ausbruch über das Hoch der letzten N H1-Kerzen, "
                         "Bestätigung erst nach einem Retest; Stop unter dem Retest-Tief, "
                         "Re-Entry nach Stop erst nach neutralem Ziel.",
            warmup=60,
            rechner=_h1_retest,
            grid=tuple(retest_grid),
        )
    if hvn_grid:
        auswahl["hvn_absorption"] = Strategie(
            name="hvn_absorption",
            beschreibung="Orderflow-Näherung: HVN-Zone aus dem Tick-Volumen-Profil, "
                         "bärischer Impuls in die Zone, mehrere Zonen-Tests und eine "
                         "Absorptionskerze mit Volumenspike, kleinem Körper und langem "
                         "unterem Docht. Long, Stop unter Tief/Zone, Ziel als R-Vielfaches, "
                         "maximale Haltedauer. Short-Regeln sind gespiegelt, werden aber "
                         "vom long-only Richter nicht ausgeführt.",
            warmup=120,
            rechner=_hvn_absorption,
            grid=tuple(hvn_grid),
        )
    if level_grid:
        auswahl["level_reentry"] = Strategie(
            name="level_reentry",
            beschreibung="Level-Wiedereinstieg: Kauf an der Unterstützung aus N H1-Kerzen, "
                         "Bestätigung durch einen Schluss über dem Level, Stop unter dem Tief, "
                         "Ziel am nächsten Level oben. Nach einem Stop oder einem Schluss unter "
                         "dem Level ist der nächste Einstieg erst an einem anderen, mindestens "
                         "einen ATR entfernten Level erlaubt.",
            warmup=60,
            rechner=_level_reentry,
            grid=tuple(level_grid),
        )
    return auswahl


def kandidaten(cfg: Any) -> list[tuple[Strategie, dict[str, Any]]]:
    """Das freigegebene Parameter-Raster. Nichts ausserhalb dieser Liste wird getestet."""
    raus: list[tuple[Strategie, dict[str, Any]]] = []
    for strat in strategien(cfg).values():
        for parameter in strat.grid:
            raus.append((strat, dict(parameter)))
    return raus


def nachbarn(parameter: dict[str, Any], grid: tuple[dict[str, Any], ...]) -> list[dict[str, Any]]:
    """Parameter, die sich in genau einem Wert unterscheiden (Robustheits-Test)."""
    raus = []
    for kandidat in grid:
        unterschiede = [k for k in set(parameter) | set(kandidat) if parameter.get(k) != kandidat.get(k)]
        if len(unterschiede) == 1:
            raus.append(dict(kandidat))
    return raus
