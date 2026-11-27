"""Unpack an Apple Health export.xml into CSV tables.
Usage: python unpack_health.py export.xml
Outputs: records.csv (every measurement), workouts.csv, daily.csv (one row per day)
"""
import sys, xml.etree.ElementTree as ET
import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "export.xml"
records, workouts = [], []
# iterparse streams the file so a 200+ MB export doesn't need to fit in memory at once
for _, el in ET.iterparse(path, events=("end",)):
    if el.tag == "Record":
        a = el.attrib
        records.append({
            "type": a["type"].replace("HKQuantityTypeIdentifier", "").replace("HKCategoryTypeIdentifier", ""),
            "value": a.get("value"), "unit": a.get("unit"),
            "source": a.get("sourceName"),
            "start": a["startDate"], "end": a["endDate"],
        })
        el.clear()
    elif el.tag == "Workout":
        a = el.attrib
        workouts.append({
            "activity": a.get("workoutActivityType", "").replace("HKWorkoutActivityType", ""),
            "duration_min": a.get("duration"), "start": a["startDate"], "end": a["endDate"],
            "source": a.get("sourceName"),
        })
        el.clear()

df = pd.DataFrame(records)
df["start"] = pd.to_datetime(df["start"].str[:19])
df["end"] = pd.to_datetime(df["end"].str[:19])
df["num"] = pd.to_numeric(df["value"], errors="coerce")
df.to_csv("records.csv", index=False)
pd.DataFrame(workouts).to_csv("workouts.csv", index=False)

df["date"] = df["start"].dt.date
# summed metrics (totals per day) vs averaged metrics (typical value per day)
sum_types = ["StepCount", "DistanceWalkingRunning", "ActiveEnergyBurned",
             "BasalEnergyBurned", "FlightsClimbed"]
mean_types = ["WalkingSpeed", "WalkingStepLength", "WalkingDoubleSupportPercentage",
              "WalkingAsymmetryPercentage", "HeadphoneAudioExposure", "HeartRate"]
daily = pd.concat([
    df[df.type.isin(sum_types)].pivot_table(index="date", columns="type", values="num", aggfunc="sum"),
    df[df.type.isin(mean_types)].pivot_table(index="date", columns="type", values="num", aggfunc="mean"),
], axis=1)

# sleep: minutes per night, attributed to the wake-up date.
# Uses 'Asleep' stages if your device recorded them, otherwise 'InBed' (iPhone-only Bedtime data)
sl_all = df[df.type == "SleepAnalysis"]
asleep = sl_all.value.str.contains("Asleep", na=False)
sl = (sl_all[asleep] if asleep.any() else sl_all[sl_all.value.str.contains("InBed", na=False)]).copy()
sl["mins"] = (sl.end - sl.start).dt.total_seconds() / 60
sl["date"] = sl["end"].dt.date
daily["SleepMinutes"] = sl.groupby("date")["mins"].sum()

# workouts per day
w = pd.DataFrame(workouts)
if len(w):
    w["date"] = pd.to_datetime(w["start"].str[:19]).dt.date
    daily["WorkoutMinutes"] = w.groupby("date")["duration_min"].apply(lambda s: pd.to_numeric(s).sum())

daily.index = pd.to_datetime(daily.index)
daily["weekday"] = daily.index.day_name()
daily["is_weekend"] = daily.index.dayofweek >= 5
daily = daily.sort_index()
daily.to_csv("daily.csv")
print(f"{len(df):,} records, {len(w)} workouts, {len(daily)} days")
print(daily.describe().T[["count", "mean", "min", "max"]].round(1))
