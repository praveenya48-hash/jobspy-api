from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from jobspy import scrape_jobs
import pandas as pd
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/jobs")
def jobs(
    search: str = Query(...),
    location: str = Query("United States"),
    remote: bool = Query(False),
    hours_old: int = Query(72),
    results: int = Query(20),
    sites: str = Query("linkedin,indeed,glassdoor,zip_recruiter,google"),
):
    site_list = [s.strip() for s in sites.split(",")]
    try:
        df = scrape_jobs(
            site_name=site_list,
            search_term=search,
            location=location,
            is_remote=remote,
            hours_old=hours_old,
            results_wanted=results,
            country_indeed="USA",
            description_format="markdown",
        )
    except Exception as e:
        return {"error": str(e), "jobs": []}

    if df is None or df.empty:
        return {"jobs": []}

    df = df.where(pd.notna(df), None)
    jobs_list = []
    for _, row in df.iterrows():
        jobs_list.append({
            "externalId": "jobspy-" + str(row.get("id") or row.get("job_url") or ""),
            "source": "jobspy",
            "title": row.get("title") or "",
            "company": row.get("company") or "",
            "location": row.get("location") or "",
            "isRemote": bool(row.get("is_remote")),
            "salaryMin": row.get("min_amount"),
            "salaryMax": row.get("max_amount"),
            "salaryRaw": str(row.get("min_amount") or "") + ("-" + str(row.get("max_amount")) if row.get("max_amount") else ""),
            "description": (str(row.get("description") or ""))[:2000],
            "applyUrl": row.get("job_url") or row.get("job_url_direct") or "",
            "postedAt": str(row.get("date_posted")) if row.get("date_posted") else None,
            "atsType": "other",
            "site": row.get("site") or "",
        })

    return {"jobs": [j for j in jobs_list if j["applyUrl"]]}
