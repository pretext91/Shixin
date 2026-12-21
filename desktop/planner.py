"""Pure, local rules. Source messages remain immutable."""

import re
from datetime import datetime, timedelta

from qq_digest import eligible, sensitive

MODES = ("重要提醒", "每条提醒", "关键词", "仅提及", "晚报", "静默")


def allowed(x, rules):
    r = rules.get(x["name"])
    return bool(
        r
        and x["chat_type"] == r["kind"]
        and x.get("source") in ("qq_text", "qq_preview")
        and (
            not r.get("members")
            or x["basis"] == "预览分段"
            and x["sender"] in r["members"]
        )
    )


def wanted(x, rules):
    if not allowed(x, rules) or x["done"] or sensitive(x["text"]):
        return False
    r = rules[x["name"]]
    mode = r.get("mode", MODES[0])
    if mode == "每条提醒":
        return True
    if mode == "关键词":
        return any(
            word and word.casefold() in x["text"].casefold()
            for word in r.get("words", [])
        )
    if mode == "仅提及":
        return bool(
            x.get("mentioned")
            or "@全体成员" in x["text"]
            or any("@" + n in x["text"] for n in r.get("words", []) if n)
        )
    return mode == MODES[0] and eligible(x)


def number(s):
    if s.isdigit():
        return int(s)
    d = "零一二三四五六七八九"
    s = s.replace("两", "二")
    if "十" in s:
        a, b = s.split("十")
        return 10 * (d.index(a) if a else 1) + (d.index(b) if b else 0)
    return d.index(s)


def deadline(text, now=None, base=""):
    now = now or datetime.now()
    s = re.sub(r"https?://\S+", "", text)
    s = re.split(r"改为|改到|推迟到|延期至|改成|提前到|调整为", s)[-1]
    try:
        matches = list(
            re.finditer(
                r"(?<!\d)(\d{1,2}|[零一二两三四五六七八九十]{1,3})(?:[:：]([0-5]\d)(?!\d)|[点时](?!名|间|候|长|限|效)(半|[0-5]?\d|[零一二两三四五六七八九十]{1,3}分)?)",
                s,
            )
        )
        if not matches:
            return ""
        t = next(
            (m for m in matches if re.match(r"\s*(前|之前|截止)", s[m.end() :])),
            matches[-1],
        )
        pre = s[: t.start()]
        d = datetime.fromisoformat(base) if base else now
        day = re.search(r"(?:(\d{4})[年/-])?(?<!\d)(\d{1,2})[月/-](\d{1,2})(?!\d)", pre)
        week = re.search(r"(本|下|这)?(?:周|星期)([一二三四五六日天])", pre)
        if day:
            d = now.replace(
                year=int(day[1] or now.year), month=int(day[2]), day=int(day[3])
            )
            if not day[1] and now.month == 12 and d.month == 1:
                d = d.replace(year=now.year + 1)
        elif week:
            offset = "一二三四五六日".index(week[2].replace("天", "日")) - now.weekday()
            d = now + timedelta(
                days=offset
                + (7 if week[1] == "下" or not week[1] and offset < 0 else 0)
            )
        elif re.search("今天|今晚|明天|明晚|后天|今日|明日", pre):
            d = now + timedelta(
                days=2 if "后天" in pre else int(bool(re.search("明天|明晚|明日", pre)))
            )
        h = number(t[1])
        m = t[2] or t[3] or "0"
        m = 30 if m == "半" else number(m.rstrip("分"))
        periods = re.findall(
            "凌晨|上午|早上|中午|下午|傍晚|晚上|今晚|明晚|晚", pre[-8:]
        )
        if h < 12 and (
            (periods and periods[-1] in ("下午", "傍晚", "晚上", "今晚", "明晚", "晚"))
            or (not periods and base and d.hour >= 12)
            or (periods and periods[-1] == "中午" and h <= 4)
        ):
            h += 12
        if h == 12 and periods and periods[-1] == "凌晨":
            h = 0
        if h == 24 and m == 0:
            d += timedelta(days=1)
            h = 0
        return d.replace(hour=h, minute=m).strftime("%Y-%m-%d %H:%M")
    except (ValueError, OverflowError):
        return ""


def connect(x, rows):
    if not x["sender"]:
        return
    related = [
        v
        for v in rows
        if v["name"] == x["name"]
        and v["sender"] == x["sender"]
        and v["chat_type"] == x["chat_type"]
        and 0 <= x["created"] - v["created"] <= 7 * 86400
        and not v["done"]
    ]
    if not related:
        return
    prior = related[0]
    if x["created"] - prior["created"] < 25:
        x["thread"] = prior.get("thread", prior["eventId"])
    if x["kind"] != "变更提醒":
        return
    candidates = [v for v in related if v["at"] or v["alarm"]]
    if len(candidates) != 1:
        return
    old = candidates[0]
    x["review"] = old["eventId"]
    x["at"] = deadline(
        x["text"], datetime.fromtimestamp(x["created"]), old["at"] or old["alarm"]
    )
