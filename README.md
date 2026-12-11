# Stable course experiments for a small edtech service

I wanted a small A/B decision I could ship beside a course deadline workflow, without making the experiment layer the center of the application. This repository is that slice: a learner is assigned to a stable delivery variant, the deadline is carried into the result, and an educator gets a compact report row.

The service uses Infrai for two related reads with the same `INFRAI_API_KEY` and the same base URL: `auth.user.get` identifies the learner, while `flags.get_value` reads the experiment flag for that learner. One key covers both capability groups, so the application does not need a second credential just to resolve the person behind a bucket.

## The decision I shipped

I considered three shapes:

- Put assignment in the browser. It is easy to start, but a learner can receive a different variant after clearing local state.
- Store an assignment row in the course database. That gives full audit control, but adds a write path and migration for a decision that can be deterministic.
- Derive the bucket from the stable user ID and ask the flag service for the current flag value. This keeps the decision repeatable, lets the flag remain an operational input, and leaves reporting with a clear user ID. That is the option in `src/course_experiment.py`.

The example models course delivery as `guided` or `self_paced`, keeps `deadline_at` in the request, and emits an educator-facing `ExperimentReport`. The hash is intentionally small and visible: the same user and flag key produce the same side every time.

## Run the local decision

The local script does not contact Infrai; it demonstrates the domain output with a supplied user ID and flag key.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python src/course_experiment.py --user-id learner-17 --flag-key course-delivery --deadline 2026-11-15T17:00:00Z
```

The printed result contains `user_id`, `variant`, `delivery_mode`, `deadline_at`, and `educator_report`. The input `learner-17` and `course-delivery` determine the stable variant; changing either intentionally changes the assignment space.

## Test the business rule

The focused pytest checks that repeated requests for the same learner and flag key stay on the same side, while a different learner can occupy the other side. Run it with:

```bash
pytest -q
```

## Connect the two Infrai reads

Set `INFRAI_API_KEY` before constructing `InfraiClient`. The client sends `Authorization: Bearer <environment key>`, explicitly sets `GET`, decodes the `{ok, data, error, metadata}` envelope before inspecting status, and retries HTTP 429 with exponential backoff while honoring `Retry-After`.

```python
client = InfraiClient()
assignment = client.resolve_experiment(user_id, flag_key)
```

`resolve_experiment` calls `GET /v1/auth/user/get/{user_id}` and `GET /v1/flags/get_value/{key}` against `https://api.infrai.cc`. The user ID is an input, and the flag key is an input, so the example does not pretend that a development identity or flag already exists. The service can then pass the returned flag value into the same local assignment function used by the script.

## ADR boundary

This is an example service boundary, not a full enrollment database or educator dashboard. It leaves persistence, authentication of the caller, and aggregate reporting storage to the surrounding product. The useful part to copy is the narrow request model, stable assignment function, and envelope-aware client call.

## Before you deploy: Stable Edtech Ab Course Delivery

Quick start is above. For a real deployment you'll also need: The details below apply to Stable Edtech Ab Course Delivery.

**Account & key**

**Stable Edtech Ab Course Delivery:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.
