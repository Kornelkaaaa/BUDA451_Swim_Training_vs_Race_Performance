"""Turn pasted SwimCloud event history into races.csv and join Polar training before each race.
Usage: python build_races.py progression_raw.txt polar_sessions.csv
"""
import sys
import pandas as pd
RAW = sys.argv[1] if len(sys.argv) > 1 else "progression_raw.txt"
POLAR = sys.argv[2] if len(sys.argv) > 2 else "polar_sessions.csv"
rows, event = [], None
for line in open(RAW, encoding="utf-8"):
    line = line.rstrip("\n")
    if line.startswith("## "):
        event = line[3:]; continue
    if not line.strip(): continue
    t, flag, meet, date = line.split("\t")
    m, s = (t.split(":") if ":" in t else ("0", t))
    dist, stroke, course = event.split()
    rows.append(dict(event=f"{dist} {stroke}", course=course, distance=int(dist),
                     time_s=int(m) * 60 + float(s), time=t, flag=flag, meet=meet.strip().rstrip(","),
                     date=pd.to_datetime(date)))
r = pd.DataFrame(rows).drop_duplicates()
# flags: R = relay split, X = exhibition swim, NICA/NICB = qualifying standards (a real individual swim)
r["relay"] = r.flag.eq("R"); r["exhibition"] = r.flag.eq("X")
ind = r[~r.relay & ~r.exhibition].copy()
ind["key"] = ind.event + " " + ind.course
ind["pct_off_career_best"] = 100 * (ind.time_s / ind.groupby("key").time_s.transform("min") - 1)
ind = ind.sort_values("date")
ind["pb_to_date"] = ind.groupby("key").time_s.cummin()
ind["is_pb"] = ind.time_s.eq(ind.pb_to_date) & ~ind.duplicated(["key", "pb_to_date"])
champs = r"Championship|Mistrzostwa|Invitational|Big XII|Summit|CSCAA|Zimowe|Finał"
ind["meet_type"] = ind.meet.str.contains(champs, case=False).map({True: "championship/invite", False: "dual/other"})
ind["season"] = ind.date.apply(lambda d: f"{d.year}-{str(d.year+1)[2:]}" if d.month >= 8 else f"{d.year-1}-{str(d.year)[2:]}")
ind["team"] = ind.date.apply(lambda d: "Poland (club)" if d < pd.Timestamp("2022-08-01") else
                             ("Lindenwood" if d < pd.Timestamp("2024-08-01") else "WVU"))

# Polar training load before each race
p = pd.read_csv(POLAR, parse_dates=["start"])
def before(d, days):
    x = p[(p.start < d) & (p.start >= d - pd.Timedelta(days=days))]
    return len(x), x.duration_min.sum() / 60, x.cardio_load.sum()
for days in (7, 14, 28):
    vals = ind.date.apply(lambda d: before(d, days))
    ind[f"sessions_{days}d"] = [v[0] for v in vals]
    ind[f"train_h_{days}d"] = [round(v[1], 1) for v in vals]
    ind[f"cardio_load_{days}d"] = [round(v[2]) for v in vals]
ind["days_since_last_session"] = ind.date.apply(
    lambda d: (d - p.start[p.start < d].max()).days if (p.start < d).any() else None)
# taper indicator: last-7-day load relative to the 28-day weekly average
ind["taper_ratio"] = (ind.cardio_load_7d / (ind.cardio_load_28d / 4)).round(2)
ind["polar_covered"] = ind.sessions_28d > 0
ind.drop(columns=["key"]).to_csv("races.csv", index=False)
r.to_csv("races_all_including_relays.csv", index=False)

print(len(r), "swims total;", len(ind), "individual;", ind.polar_covered.sum(), "with Polar training in the 28 days before")
print(ind.groupby(["team"]).agg(swims=("time", "size"), pbs=("is_pb", "sum"), covered=("polar_covered", "sum"),
      avg_pct_off_best=("pct_off_career_best", "mean")).round(2))
c = ind[ind.polar_covered]
print(c[["pct_off_career_best", "train_h_28d", "cardio_load_7d", "taper_ratio", "days_since_last_session"]].corr().round(2).iloc[0])
print(c.groupby("season").agg(n=("time","size"), off=("pct_off_career_best","mean"), h28=("train_h_28d","mean"), taper=("taper_ratio","mean")).round(2))
