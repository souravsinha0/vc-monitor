from datetime import datetime
import pytz

def get_time_for_today(now, time_str):
    hour, minute = map(int, time_str.split(":"))
    local_tz = pytz.timezone("Asia/Kolkata")
    local_today = now.astimezone(local_tz).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return local_today.astimezone(pytz.utc)

def time_window_due(scheduled, now, window_min=5):
    min_diff = abs((scheduled - now).total_seconds()) / 60
    return min_diff < window_min

def local_to_utc_zulu(local_time_str, local_timezone_str="Asia/Kolkata"):
    naive_dt = datetime.strptime(local_time_str.replace("Z", ""), "%Y-%m-%dT%H:%M:%S")
    local_tz = pytz.timezone(local_timezone_str)
    local_dt = local_tz.localize(naive_dt)
    utc_dt = local_dt.astimezone(pytz.utc)
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
