from utils.json_utils import dict_to_json_load, save_json
from datetime import datetime

class ApiLimiter:
    def __init__(self) -> None:
        pass

    @staticmethod
    def get_date() -> str:
        """Returns the current calendar date formatted as an ISO 8601 string."""
        return datetime.now().date().strftime("%Y-%m-%d")

    def set_api_counter(self, api_counter_json_name: str) -> None:
        """Increments the daily API execution counter within the persistent JSON registry for the current date footprint."""
        counter_dict = dict_to_json_load(api_counter_json_name)
        date = self.get_date()

        entry = counter_dict.get(date)
        if not entry:
            counter_dict[date] = 1
        else:
            counter_dict[date] += 1

        save_json(api_counter_json_name, counter_dict)

    def get_api_counter(self, api_counter_json_name: str) -> int:
        """Retrieves the total volume of consumed API requests recorded for the current calendar date."""
        date = self.get_date()
        counter_dict = dict_to_json_load(api_counter_json_name)

        return counter_dict.get(date, 0)