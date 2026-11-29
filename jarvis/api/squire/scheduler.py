import os
import shutil

from jarvis.api import triggers
from jarvis.modules.crontab import expression


def rh_cron_schedule() -> expression.CronExpression:
    """Creates a cron expression for ``stock_report.py`` to run the stock report every hour during the weekdays.

    See Also:
        - Starting December 6, 2026; NASDAQ changes(d) the trading schedule from 9-16 ET to 23 hours a day.
        - https://finance.yahoo.com/markets/stocks/articles/nasdaq-confirms-23-hour-trading-090517776.html

    Returns:
        CronExpression:
        Crontab expression object running every hour.
    """
    # noinspection PyDeprecation
    job = f"{shutil.which(cmd='python')} {os.path.join(triggers.__path__[0], 'stock_report.py')}"
    return expression.CronExpression(f"0 * * * 1-5 {job}")


def sm_cron_schedule(include_weekends: bool = False) -> expression.CronExpression:
    """Creates a cron expression for ``stock_monitor.py``.

    Args:
        include_weekends: Takes a boolean flag to run cron schedule over the weekends.

    Returns:
        CronExpression:
        Crontab expression object running every 15 minutes.
    """
    # noinspection PyDeprecation
    job = f"{shutil.which(cmd='python')} {os.path.join(triggers.__path__[0], 'stock_monitor.py')}"
    if include_weekends:
        return expression.CronExpression(f"*/15 * * * * {job}")
    return expression.CronExpression(f"*/15 * * * 1-5 {job}")
