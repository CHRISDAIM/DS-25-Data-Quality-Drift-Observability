"""Monitor observed NYC yellow taxi batches; no synthetic performance claims."""
from common import *
from dataclasses import dataclass

BASE="https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_"
FILES=[BASE+f"2025-{m:02}.parquet" for m in (1,2)]
COLUMNS=["tpep_pickup_datetime","PULocationID","DOLocationID","trip_distance","fare_amount","passenger_count"]
FEATURES=["trip_distance","fare_amount","passenger_count"]

def validate(frame):
    absent=sorted(set(COLUMNS)-set(frame))
    if absent: return {"schema_missing":absent,"quarantine":True}
    numeric=frame[COLUMNS[1:]].apply(pd.to_numeric,errors="coerce")
    bad_time=pd.to_datetime(frame[COLUMNS[0]],errors="coerce").isna()
    bad_zone=~numeric[["PULocationID","DOLocationID"]].apply(lambda col: col.between(1,265)&(col%1==0)).all(axis=1)
    impossible=~numeric["trip_distance"].between(0,250)|~numeric["fare_amount"].between(-100,1000)
    bad_n=numeric["passenger_count"].notna()&~numeric["passenger_count"].between(0,9)
    invalid=bad_time|bad_zone|impossible|bad_n
    return {"rows":int(len(frame)),"invalid_rows":int(invalid.sum()),"invalid_share":float(invalid.mean()) if len(frame) else 1.0,
            "passenger_count_missing":float(numeric["passenger_count"].isna().mean()) if len(frame) else 1.0,
            "quarantine":bool(not len(frame) or invalid.mean()>.01)}

def histogram(series,edges):
    a=series.dropna().to_numpy()
    bins=np.histogram(a,edges)[0]
    counts=np.r_[bins,len(series)-len(a)] + .5
    return counts/counts.sum()

def psi(expected,actual):
    return float(np.sum((actual-expected)*np.log(actual/expected)))

def main(data_dir):
    paths=[fetch(data_dir,u) for u in FILES]
    frames=[]
    for path,month in zip(paths,[1,2]):
        x=pd.read_parquet(path,columns=COLUMNS)
        d=x.tpep_pickup_datetime
        # Retain unparseable timestamps as a separate monthly structural check.
        if d.isna().any(): print("Invalid pickup timestamps:",int(d.isna().sum()))
        frames.append(x[(d.dt.year==2025)&(d.dt.month==month)].assign(day=lambda a:a.tpep_pickup_datetime.dt.floor("D")))
    jan,feb=frames
    ref=jan[jan.day.dt.day<=21]
    calibration=jan[jan.day.dt.day>21]
    edges={}
    profiles={}
    for f in FEATURES:
        edges[f]=np.r_[-np.inf,np.unique(ref[f].quantile(np.linspace(.1,.9,9)).to_numpy()),np.inf]
        profiles[f]=histogram(ref[f],edges[f])
    def score(data):
        for day,batch in data.groupby("day"):
            quality=validate(batch)
            values={f:round(psi(profiles[f],histogram(batch[f],edges[f])),6) for f in FEATURES}
            yield {"day":str(day.date()),**quality,"psi":values,"max_psi":max(values.values())}
    cal=list(score(calibration))
    threshold=max(.025,max(d["max_psi"] for d in cal))
    batches=list(score(feb))
    quarantine=warnings=baseline=0
    for row in batches:
        row["decision"]="quarantine" if row["quarantine"] else "review" if row["max_psi"]>threshold else "accept"
        quarantine+=row["decision"]=="quarantine"
        warnings+=row["decision"]=="review"
        baseline+=(not row["quarantine"] and row["max_psi"]>.1)
    missing={p.name:int(pd.read_parquet(p,columns=[COLUMNS[0]])[COLUMNS[0]].isna().sum()) for p in paths}
    report({"decision":"Quarantine malformed batches; review PSI warnings without assuming model drift.",
            "data_sha256":{p.name:checksum(p) for p in paths},
            "validation":{"ref_rows":len(ref),"calibration_days":len(cal),"February_days":len(batches),
            "quarantines":quarantine,"calibrated_drift_warnings":warnings,"fixed_PSI_0.1_warnings":baseline,
            "threshold":threshold,"timestamp_nulls_outside_dated_batches":missing},"batches":batches})

if __name__=="__main__": main(read_args().data_dir)
