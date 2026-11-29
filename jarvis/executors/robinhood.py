"""Initiates robinhood client to get the portfolio details."""
import logging
import math
import time
from typing import Any, Dict, List

import pyrobinhood
import requests

from jarvis.executors import communicator, location
from jarvis.modules.audio import speaker
from jarvis.modules.exceptions import EgressErrors
from jarvis.modules.logger import logger
from jarvis.modules.models import enums, models
from jarvis.modules.utils import support


class Robinhood:
    """Wrapper for Robinhood API interactions.

    >>> Robinhood

    """

    def __init__(self, custom_logger: logging.Logger | None = None):
        self.logger = custom_logger or logger
        self.rh = self.login_loop()

    def login_loop(self) -> pyrobinhood.RobinhoodClient | None:
        """Ensures robinhood session is logged in.

        See Also:
            - Creates a `pyrobinhood.RobinhoodClient` client and validates the session.
            - Runs recall option, which tests the existing session with a sample API call during initial launch.
            - If existing session is invalid/expired/near-expiry; then notifies the user and initiates a login flow.

        Returns:
            pyrobinhood.RobinhoodClient | None
            Returns the `RobinhoodClient` object if session is valid, None otherwise.
        """
        rh_client = pyrobinhood.RobinhoodClient(logger=self.logger)
        # Set recall to true only during the initial launch
        if _rh_session := rh_client.has_valid_session(recall=models.settings.pname == enums.ProcessNames.jarvis):
            # MARK: Ensure token will be valid at least for the next 5m
            if _rh_session["expires_in"] > 300:
                return rh_client
            else:
                self.logger.warning("Existing session for robinhood is near expiry, renewing...")
        current_lat, current_lon = location.get_coordinates_from_ip()
        location_info = location.get_location_from_coordinates(coordinates=(current_lat, current_lon))
        city = (
            location_info.get("city")
            or location_info.get("county")
            or location_info.get("neighbourhood")
            or location_info.get("road")
        )
        state = location_info.get("state") or location_info.get("postcode")
        country = location_info.get("country") or location_info.get("country_code")
        if any((city, state, country)):
            location_final = f"{city or 'N/A'}, {state or 'N/A'}, {country or 'N/A'}"
        else:
            location_final = "an unknown location"
        communicator.notify(
            subject="JARVIS: Robinhood Login",
            body=f"Jarvis made a login attempt from {location_final}. This request is safe to approve.",
        )
        time.sleep(3)
        _rh_session = rh_client.login(
            username=models.env.robinhood_user,
            password=models.env.robinhood_pass,
        )
        if _rh_session:
            self.logger.info("Login attempt was successful.")
            return rh_client
        self.logger.error("Login attempt was unsuccessful.")
        return None

    def get_stock_info(self, ticker: str) -> Dict[str, Any] | None:
        """Get raw stock information from Robinhood for a particular ticker.

        Args:
            ticker: Stock ticker.

        Returns:
            Dict[str, Any]:
            Returns a dictionary of stock information from Robinhood.
        """
        if not self.rh:
            return None
        if raw_details := self.rh.get_quotes(ticker)[0]:
            raw_details["simple_name"] = "N/A"
            try:
                if simple_name := requests.get(url=raw_details["instrument"]).json()["simple_name"]:
                    raw_details["simple_name"] = simple_name
                    return raw_details
            except EgressErrors as error:
                logger.error(error, exc_info=True)
            return raw_details
        else:
            logger.error("Unable to retrieve stock information for the ticker: %s", ticker)
        return None

    def get_positions(self) -> List[Dict[str, Any]]:
        """Get position information from Robinhood.

        Returns:
            List[Dict[str, Any]]:
            Returns a list of key-value pairs containing traded positions.
        """
        if not self.rh:
            return []
        return self.rh.get_all_positions()

    def get_portfolio(self) -> Dict[str, Any]:
        """Gets the information associated with the portfolios profile.

        Returns:
            Dict[str, Any]:
            Returns key-value pairs with portfolio information.
        """
        if not self.rh:
            return {}
        return self.rh.load_portfolio_profile()

    def get_summary(self) -> str:
        """Fetches all necessary information about the user's investment portfolio.

        Returns:
            str:
            A string value of total purchased stocks and resultant profit/loss.
        """
        shares_total = []
        loss_total = []
        profit_total = []
        n = 0
        n_ = 0
        for data in self.get_positions():
            ticker = data["symbol"]
            buy = round(float(data["average_buy_price"]), 2)
            shares_count = int(data["quantity"].split(".")[0])
            if shares_count != 0:
                n = n + 1
                n_ = n_ + shares_count
            else:
                continue
            if not (raw_details := self.get_stock_info(ticker)):
                continue
            total = round(shares_count * float(buy), 2)
            shares_total.append(total)
            current = round(float(raw_details["last_trade_price"]), 2)
            current_total = round(shares_count * current, 2)
            # calculates difference between current and purchased total
            difference = round(float(current_total - total), 2)
            if difference < 0:
                loss_total.append(-difference)
            else:
                profit_total.append(difference)

        portfolio = self.get_portfolio()
        net_worth = round(float(portfolio["equity"]))
        withdrawable_amount = round(float(portfolio["withdrawable_amount"]))
        total_buy = round(math.fsum(shares_total))
        total_diff = round(net_worth - total_buy) - withdrawable_amount

        output = (
            f"You have purchased {n:,} stocks and currently own {n_:,} shares {models.env.title}. "
            f"Your total investment is ${net_worth:,} now, and it was ${total_buy:,} when you purchased. "
            f"Your current withdrawable amount is ${withdrawable_amount:,}. "
        )

        if total_diff < 0:
            output += f"Currently we are on an overall loss of ${total_diff:,} {models.env.title}."
        else:
            output += f"Currently we are on an overall profit of ${total_diff:,} {models.env.title}."

        return output


# noinspection PyUnusedLocal
def robinhood(*args) -> None:
    """Gets investment details from robinhood API."""
    if not all([models.env.robinhood_user, models.env.robinhood_pass]):
        logger.warning("Robinhood username or password.")
        support.no_env_vars()
        return

    # Tries to get information from DB from the hourly CRON job for stock report
    with models.db.connection as connection:
        cursor = connection.cursor()
        state = cursor.execute("SELECT summary FROM robinhood").fetchone()
    if state and state[0]:
        logger.info("Retrieved previously stored summary")
        speaker.speak(text=state[0])
        return
    try:
        summary = Robinhood().get_summary()
    except Exception as error:
        logger.exception(error)
        speaker.speak(text=f"I'm sorry {models.env.title}! I wasn't able to fetch your investment summary.")
        return
    speaker.speak(text=summary)
    with models.db.connection as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM robinhood;")
        cursor.execute("INSERT or REPLACE INTO robinhood (summary) VALUES (?);", (summary,))
        connection.commit()
    logger.info("Stored summary in database.")
