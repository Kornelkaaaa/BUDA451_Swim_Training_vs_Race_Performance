"""Unpack a Polar Flow data export (unzipped folder) into CSV tables.
Usage: python unpack_polar.py path/to/polar_folder
Outputs: polar_sessions.csv (one row per workout), polar_daily_activity.csv (one row per day)
"""
import sys, json, glob, os
import pandas as pd

folder = sys.argv[1] if len(sys.argv) > 1 else "."
SPORTS = {}  # sport id -> name, filled from session names
rows = []
for f in glob.glob(os.path.join(folder, "training-session_*.json")):
    s = json.load(open(f))
    ex = (s.get("exercises") or [{}])[0]
    zones = next((z["zones"] for z in ex.get("zones", []) if z.get("type") == "ZONE_TYPE_HEART_RATE"), [])
    zone_min = {f"hr_zone{i+1}_min": round(z.get("inZone", 0) / 60000, 1) for i, z in enumerate(zones)}
    swim = (ex.get("statistics") or {}).get("swimmingStatistics") or {}
    load = s.get("trainingLoadReport") or {}
    phys = s.get("physicalInformation") or {}
    rows.append({
        "start": s.get("startTime"),
        "sport": s.get("name"),
        "sport_id": (s.get("sport") or {}).get("id"),
        "duration_min": (s.get("durationMillis") or 0) / 60000,
        "distance_m": s.get("distanceMeters"),
        "calories": s.get("calories"),
        "hr_avg": s.get("hrAvg"), "hr_max": s.get("hrMax"),
        "cardio_load": load.get("cardioLoad"),
        "recovery_h": float(s.get("recoveryTimeMillis") or 0) / 3.6e6,
        "pools_swum": swim.get("poolsSwum"),
        "device": (s.get("product") or {}).get("modelName"),
        "weight_kg": phys.get("weightKg"), "vo2max": phys.get("vo2Max"),
        "resting_hr": phys.get("restingHeartRate"),
        **zone_min,
    })
ses = pd.DataFrame(rows)
ses["start"] = pd.to_datetime(ses["start"])
ses = ses.sort_values("start")
ses["date"] = ses["start"].dt.date
ses["hour"] = ses["start"].dt.hour
ses.to_csv("polar_sessions.csv", index=False)

# daily activity: Polar stores MET samples through the day; average MET is an activity-intensity score
act = []
for f in glob.glob(os.path.join(folder, "activity-*.json")):
    a = json.load(open(f))
    smp = a.get("samples", {})
    mets = [m["value"] for m in smp.get("mets", []) if m.get("value") is not None]
    steps = smp.get("steps", [])
    act.append({"date": a.get("date"),
                "met_avg": sum(mets) / len(mets) if mets else None,
                "met_high_share": sum(m >= 3 for m in mets) / len(mets) if mets else None,
                "polar_steps": sum(x.get("value", 0) for x in steps) if steps else None})
pd.DataFrame(act).sort_values("date").to_csv("polar_daily_activity.csv", index=False)
print(f"{len(ses)} sessions, {len(act)} activity days")
