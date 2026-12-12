# ClipForge Script Layout A/B Experiment

## Status

**Prepared, not started** (record updated 2026-12-13). No two-week production
window has run and no real-user metrics have been collected. The OpenAI persona
evaluation has not run because `OPENAI_API_KEY` is not configured in the
development environment.

## Objective and hypothesis

Compare the current script-result layouts to determine whether putting the scene
outline before the core message improves successful script generation.

- **A — `classic`:** Hook, core message, scene outline, then CTA and publishing
  details.
- **B — `scene_first`:** Hook, scene outline, core message, then CTA and
  publishing details.
- **Primary metric:** user-level script-generation conversion rate: unique users
  with at least one conversion after their exposure, divided by unique exposed
  users, for each variant.
- **Comparison:** absolute lift and relative lift for B versus A. These are
  descriptive metrics; this report does not calculate statistical significance.
- **Duration:** 14 consecutive UTC calendar days. Record the actual start and
  end dates when the production run begins.

## Assignment and event handling

The backend assigns a stable variant using the user UUID, experiment name, and
salt. The browser records one exposure per browser/variant and records a
conversion after a successful script generation. Keep the experiment enabled
and do not change its salt or variant behavior during the run.

The browser UUID is an anonymous, user-changeable identifier, not an account or
an authorization credential. Interpret results as browser-level observations.

LLM persona simulations are separate from live-user measurement. The simulation
tool creates and deletes temporary projects, does not submit exposure or
conversion events, and labels every response as synthetic feedback.

## Start checklist

1. Provision Cloud SQL for PostgreSQL and a `clipforge` database. The default
   Cloud Run SQLite filesystem is ephemeral and is not suitable for this
   experiment.
2. Grant the Cloud Run runtime service account `Cloud SQL Client` and
   `Secret Manager Secret Accessor` roles.
3. Store the PostgreSQL connection URL in Secret Manager. Set these GitHub
   Actions Variables together:
   - `CLOUD_SQL_INSTANCE`
   - `DATABASE_URL_SECRET`
   - `CLOUD_RUN_SERVICE_ACCOUNT`
4. Deploy and verify `/health`, project creation, and script generation. Confirm
   that a test event remains in PostgreSQL after a new Cloud Run instance starts.
5. Record the UTC start date below. Keep the existing experiment salt fixed for
   the full 14-day window.
6. During the run, use the deployed frontend with real users. Do not mix
   synthetic persona feedback with live exposure/conversion events.
7. After the UTC end date, generate the report:

   ```powershell
   python -m tools.report_ab_test `
     --start-date YYYY-MM-DD `
     --end-date YYYY-MM-DD `
     --output reports/ab-test.json
   ```

The report includes unique exposed users, unique converters, conversion rates,
and B-versus-A lift for the selected inclusive UTC date range. A period shorter
than 14 days is marked incomplete. The `reports/` directory is git-ignored;
archive the generated JSON with the experiment results if it needs to be
retained.

## LLM persona evaluation

There are ten distinct synthetic personas covering beginner creators,
small-business owners, educators, marketers, accessibility needs, time-limited
parents, data-driven creators, subject-matter experts, Korean learners, and
mobile-first creators. To run their scenario-based script evaluations, start
the backend and configure an OpenAI API key in the shell without committing it:

```powershell
$env:OPENAI_API_KEY = "<YOUR_OPENAI_API_KEY>"
python -m tools.evaluate_personas --backend-url http://localhost:8000
```

The output contains the persona, assigned layout, generated script, and
LLM-generated rating and comments. It is simulated qualitative feedback, not
feedback from ten real people and not evidence of A/B effectiveness.

## Run record

| Item | Recorded value |
| --- | --- |
| Status | Prepared; not started |
| Planned duration | 14 consecutive UTC days |
| Start / end dates | Not set |
| Persistent database | Cloud SQL setup and deployment variables still required |
| Real-user events | None collected for this run |
| LLM persona evaluations | Not run; `OPENAI_API_KEY` was absent |
| Metric result | Not available |

### Results

| Variant | Exposed users | Converted users | Conversion rate |
| --- | ---: | ---: | ---: |
| A — `classic` | — | — | — |
| B — `scene_first` | — | — | — |

| Comparison | Result |
| --- | ---: |
| Absolute lift (B − A) | — |
| Relative lift (B versus A) | — |
| Interpretation | Pending a completed 14-day run |
