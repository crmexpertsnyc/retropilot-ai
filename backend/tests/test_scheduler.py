import asyncio
from datetime import UTC, datetime, timedelta

from app.models.scheduler import CrawlJob
from app.services.crawlers import PRODUCT_FEEDS
from app.services.scheduler import DAY, Job, summarize


def test_summaries():
    assert summarize({"added": 3, "errors": {"CSDb": "x"}}) == "3 added, couldn't reach CSDb"
    assert summarize({"latest": "1.2.0", "newer": True}) == "latest 1.2.0 — newer than yours"
    assert summarize(4) == "4 updated" and summarize(None) == "done"


def test_jobs_listing_configure_and_run(app_client):
    with app_client() as c:
        sch = c.app.state.container.scheduler
        keys = {j["key"] for j in c.get("/api/updates").json()["jobs"]}
        assert {"news", "release-stats", "events-csdb", "events-research", "firmware", "magazines",
                "hardware-catalog", "price-watches"} <= keys
        jobs = {j["key"]: j for j in c.get("/api/updates").json()["jobs"]}
        assert jobs["price-watches"]["blocked"] and jobs["events-research"]["blocked"]     # no eBay keys / no AI
        assert jobs["news"]["every"] == 1800 and jobs["news"]["nextAt"]                     # never run → due now
        # change the interval / switch off
        r = c.patch("/api/updates/events-csdb", json={"every": 7 * DAY}).json()
        assert r["every"] == 7 * DAY
        assert c.patch("/api/updates/events-csdb", json={"every": 123}).status_code == 400
        assert c.patch("/api/updates/events-csdb", json={"enabled": False}).json()["nextAt"] is None
        assert c.patch("/api/updates/nope", json={"enabled": False}).status_code == 404
        # run a job: its result and timing are remembered
        calls = []

        async def work():
            calls.append(1)
            return {"added": 2}

        def boom():
            raise RuntimeError("site down")

        sch.add(Job("test-ok", "Test", "news", DAY, work))
        sch.add(Job("test-bad", "Broken", "news", DAY, boom))
        asyncio.run(sch.run_job("test-ok"))
        asyncio.run(sch.run_job("test-bad"))
        jobs = {j["key"]: j for j in c.get("/api/updates").json()["jobs"]}
        assert jobs["test-ok"]["lastOk"] and jobs["test-ok"]["lastSummary"] == "2 added" and calls == [1]
        assert jobs["test-bad"]["lastOk"] is False and "site down" in jobs["test-bad"]["lastError"]
        assert "test-ok" not in sch._due() and "news" in sch._due() and "events-csdb" not in sch._due()


def test_a_newer_version_is_looked_for_again_after_a_restart(app_client):
    """What was found is not stored, so a console that restarts must not wait a day to say it again."""
    with app_client() as c:
        box = c.app.state.container
        sch = box.scheduler
        sch.configure("news", enabled=True)
        with box.sf() as s:
            for job in sch.jobs:
                sch._row(s, job).last_at = datetime.now(UTC)
            s.commit()
        box.app_update.state["checkedAt"] = None
        assert sch._due() == ["app-update"]
        box.app_update.state["checkedAt"] = datetime.now(UTC).isoformat()
        assert sch._due() == []


def test_a_daily_job_that_missed_a_site_tries_again_soon(app_client):
    """A shop that was busy for a minute is not left out for a day (or a week)."""
    with app_client() as c:
        sch = c.app.state.container.scheduler
        answers = {"busy": {"added": 0, "errors": ["Shop"]}, "fine": {"added": 1}}
        now = {"do": "busy"}

        def work():
            if now["do"] == "broken":
                raise RuntimeError("no network")
            return answers[now["do"]]

        for key, every in (("t-day", DAY), ("t-week", 7 * DAY), ("t-hour", 3600), ("t-paid", 7 * DAY)):
            sch.add(Job(key, key, "news", every, work, again=key != "t-paid"))

        def run(key, do="busy"):
            now["do"] = do
            asyncio.run(sch.run_job(key))
            return wait(key)

        def wait(key):
            j = next(j for j in sch.status() if j["key"] == key)
            secs = (datetime.fromisoformat(j["nextAt"]) - datetime.fromisoformat(j["lastAt"])).total_seconds()
            return secs, j["again"]

        assert run("t-day") == (3600, True) and "t-day" not in sch._due()
        assert run("t-day", "broken") == (6 * 3600, True)
        assert run("t-day") == (DAY, False), "after two tries it waits its turn"
        assert run("t-day") == (3600, True), "and then it may try again"
        assert run("t-day", "fine") == (DAY, False)
        assert run("t-week") == (3600, True)
        assert run("t-hour") == (3600, False)
        assert run("t-paid") == (7 * DAY, False) and run("t-paid", "broken") == (7 * DAY, False)
        sch._missed.clear()                                       # a restart: what the last run missed is still known
        assert wait("t-week") == (3600, True) and run("t-week") == (6 * 3600, True)
        with sch.sf() as s:
            s.get(CrawlJob, "t-week").last_at = datetime.now(UTC) - timedelta(hours=7)
            s.commit()
        assert "t-week" in sch._due()
        assert sch.jobs["events-research"].again is False, "web research with AI costs money"


def test_shops_that_refuse_readers_are_not_read():
    assert not [f for f in PRODUCT_FEEDS if "go4retro" in f["url"]]
