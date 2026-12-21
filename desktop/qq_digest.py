"""Read-only Dot inputs. Never post messages or invoke a model."""

import json
import re
import time
from datetime import datetime

DAYS = 7
CAP = 5000


def sensitive(text):
    return bool(
        re.search(
            r"验证码|动态密码|一次性密码|登录码|校验码|短信码|口令|密码|verification code|one.time code|\bOTP\b",
            text,
            re.I,
        )
    )


def eligible(x):
    if (
        x.get("app") != "QQ"
        or x.get("source") not in ("qq_preview", "qq_text")
        or x.get("done")
        or sensitive(x.get("raw") or x.get("text", ""))
    ):
        return False
    return (
        x["kind"] in ("待办", "日程", "变更提醒", "待回复")
        or x.get("mentioned")
        or bool(
            re.search(
                r"请.{0,6}(回复|确认|查收|转告|参加|登记)|回我|收到.{0,3}回复|截止|补考|调课|停课|交齐|放假安排|班会|DDL\b|提交|务必|公示|缴费|点名|选课|成绩复核|补交|通知[:：]|@全体成员",
                x["text"],
                re.I,
            )
        )
    )


def store(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf8")
    tmp.replace(path)


def iso(t):
    return datetime.fromtimestamp(t).astimezone().isoformat(timespec="microseconds")


def item(x):
    return dict(
        id=x["eventId"],
        conversation=x["name"],
        chat_type=x["chat_type"],
        channel=x["channel"],
        sender=x["sender"],
        sender_basis=x["basis"],
        received=iso(x["created"]),
        category=x["kind"],
        thread=x.get("thread", x["eventId"]),
        review=x.get("review"),
        at=x["at"],
        text=x["text"],
        mentioned=x.get("mentioned", False),
    )


def restore(path, now=None):
    if not path.exists():
        return []
    now = time.time() if now is None else now
    data = json.loads(path.read_text("utf8"))
    rows = []
    for v in reversed(data["items"][-CAP:]):
        created = datetime.fromisoformat(v["received"]).timestamp()
        if created < now - DAYS * 86400 or sensitive(v["text"]):
            continue
        rows.append(
            dict(
                app="QQ",
                name=v["conversation"],
                chat_type=v["chat_type"],
                channel=v["channel"],
                source={"聊天气泡": "qq_text", "会话预览": "qq_preview"}[v["channel"]],
                sender=v["sender"],
                basis=v["sender_basis"],
                created=created,
                eventId=v["id"],
                thread=v["thread"],
                review=v.get("review"),
                kind=v["category"],
                at=v["at"],
                text=v["text"],
                raw=v["text"],
                stamp="",
                done=False,
                alarm="",
                mentioned=v.get("mentioned", False),
            )
        )
    return rows


def publish(path, rows, now=None, capture="ok", context_only=False):
    now = time.time() if now is None else now
    updated = iso(now)
    active = capture not in ("paused", "empty")
    important = []
    recent = []
    seen = set()
    if active:
        for x in rows:
            if (
                x["created"] < now - DAYS * 86400
                or x["eventId"] in seen
                or sensitive(x["text"])
            ):
                continue
            seen.add(x["eventId"])
            v = item(x)
            recent.append(v)
            if x["created"] >= now - 86400 and eligible(x):
                important.append(v)
            if len(recent) >= CAP:
                break
    store(path, dict(updated=updated, capture=capture, items=recent[::-1]))
    if not context_only:
        store(
            path.with_name("QQ重要消息.json"),
            dict(updated=updated, capture=capture, items=important[::-1]),
        )
    return len(recent)
