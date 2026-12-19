"""Zamanlayıcı konteyneri: `python -m app.scheduler`.

- 09.00: açılış + yayın, ardından yedek kontrolü
- Pazar 22.00: önümüzdeki 7 günün taslakları (haftalık üretim)
- Her gün 12.00: yedek kontrolü (onaylı set < 3 ise uyarı)
- Her gün 04.30: saklama süresi dolan misafir, rapor ve oturum kayıtlarını sil

Gece yedeği (pg_dump) ve JWT anahtar dönüşü sunucu cron'unda çalışır (bkz. docs/DEPLOY.md).
"""

import asyncio
import logging
import signal

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import get_settings
from app.content.pipeline import execute_run, start_run
from app.db import get_sessionmaker
from app.game.calendar import TZ, utcnow
from app.jobs import check_reserve, publish_and_reveal, purge_stale_data, report_failed_run
from app.models import GenerationRun

log = logging.getLogger("gy.scheduler")


async def job_publish() -> None:
    settings = get_settings()
    async with get_sessionmaker()() as session:
        await publish_and_reveal(session, utcnow())
        await check_reserve(session, settings, utcnow())


async def job_reserve() -> None:
    async with get_sessionmaker()() as session:
        await check_reserve(session, get_settings(), utcnow())


async def job_purge() -> None:
    async with get_sessionmaker()() as session:
        await purge_stale_data(session, utcnow())


async def job_weekly_generation() -> None:
    """Etkin her baskı için sırayla (aynı anda tek üretim) önümüzdeki 7 günü üretir."""
    settings = get_settings()
    for lang in settings.editions:
        async with get_sessionmaker()() as session:
            run = await start_run(session, trigger="schedule", lang=lang)
        await execute_run(run.id, 7)
        async with get_sessionmaker()() as session:
            done = await session.get(GenerationRun, run.id)
            if done is not None:
                await report_failed_run(settings, done)


def build_scheduler() -> AsyncIOScheduler:
    sched = AsyncIOScheduler(timezone=TZ)
    common = {"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600}
    sched.add_job(
        job_publish, CronTrigger(hour=9, minute=0, second=5, timezone=TZ), id="publish", **common
    )
    sched.add_job(job_reserve, CronTrigger(hour=12, minute=0, timezone=TZ), id="reserve", **common)
    sched.add_job(job_purge, CronTrigger(hour=4, minute=30, timezone=TZ), id="purge", **common)
    sched.add_job(
        job_weekly_generation,
        CronTrigger(day_of_week="sun", hour=22, minute=0, timezone=TZ),
        id="weekly_generation",
        **common,
    )
    return sched


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # httpx INFO logu istek URL'sini yazar; Telegram uyarı URL'si bot token'ını içerir.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    get_settings()  # eksik ayar varsa hemen düşsün
    sched = build_scheduler()
    sched.start()
    # Kaçırılan açılış olursa başlangıçta bir kez telafi et (iş idempotent).
    await job_publish()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:  # Windows
            pass
    log.info("Zamanlayıcı çalışıyor: %s", [j.id for j in sched.get_jobs()])
    await stop.wait()
    sched.shutdown(wait=False)


if __name__ == "__main__":
    asyncio.run(main())
