import pytest
from unittest.mock import MagicMock, patch, call
from user_notifier.telegram_notifier import TelegramNotifier


@patch("user_notifier.telegram_notifier.time.sleep")
def test_telegram_notifier(mock_time):
    fake_telegram_user_list = ["user1", "user2", "user3", "user4"]
    fake_message_list = ["message1", "message2", "message3", "message4"]
    result_value = [True] * 16
    result_value[0] = False #Erster send schlägt fehl für ("user1, "message1")
    #Verifizieren, dass für restliche user/messages der Prozess weiter läuft...

    notifier = TelegramNotifier(fake_telegram_user_list)
    notifier.bot_send_api = MagicMock()
    notifier.bot_send_api.side_effect = result_value
    notifier.notifier_user(fake_message_list)

    assert notifier.bot_send_api.call_count == 13

    expected_calls = [call("user1", "message1"),
                      call("user2", "message4"),
                      call("user3", "message4"),
                      call("user4", "message4")]

    notifier.bot_send_api.assert_has_calls(expected_calls, any_order=True)