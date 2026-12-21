"""Explicit source rules. Only matching records reach the local inbox."""

import base64
import json
import re
import subprocess
import threading
import time
import uuid
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from planner import allowed, connect, deadline
from qq_digest import CAP, DAYS, publish, restore, sensitive, store
from rules import additions, classify


def scan(names=None):
    # None is a user-requested directory lookup. Empty approval never scans.
    if names is not None and not names:
        return {}, None
    args = [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(Path(__file__).with_name("qq_preview.ps1")),
    ]
    if names is None:
        args.append("-NamesOnly")
    payload = base64.b64encode("\n".join(names or []).encode()) + b"\n"
    result = subprocess.run(
        args,
        input=payload,
        capture_output=True,
        timeout=18,
        check=True,
        creationflags=0x08000000,
    )
    return decode(result.stdout, names)


class Preview(str):
    mentioned = False


class Bubble(str):
    """Text plus the avatar from the same incoming QQ message container."""

    def __new__(cls, body, sender):
        value = super().__new__(cls, body)
        value.sender = sender.strip()
        return value


def decode(raw, names):
    lines = raw.decode("ascii").splitlines()
    if any(x in ("list|", "window|", "error|") for x in lines):
        raise RuntimeError("请展开 QQ 的最近会话列表")
    if not lines or lines[-1] != "done":
        raise RuntimeError("请展开 QQ 的最近会话列表")

    def text(b):
        return base64.b64decode(b, validate=True).decode("utf8")

    directory = Counter()
    rows = {}
    chat = None
    for line in lines[:-1]:
        tag, n, *rest = line.split("|")
        name = text(n)
        if tag == "name" and names is None:
            directory[name] += 1
            continue
        if not names or name not in names:
            continue
        if tag == "row":
            raw, stamp, mute, prefix, *flags = rest
            value = Preview(text(raw))
            value.mentioned = flags == ["1"]
            rows[name] = (
                None
                if name in rows
                else (value, text(stamp), mute == "1", text(prefix))
            )
        if tag == "bubble":
            bubbles = []
            for encoded in rest:
                author, body = encoded.split(":", 1)
                bubbles.append(Bubble(text(body), text(author)))
            chat = (name, bubbles)
        if tag == "chat":
            chat = (name, list(map(text, rest)))
    return directory if names is None else (rows, chat)


class Reader:
    """One persistent layout reader. One request in flight, no queued snapshots."""

    def __init__(self):
        self.child = None
        self.lock = threading.Lock()

    def close(self, expected=None):
        with self.lock:
            p = self.child
            if p and (expected is None or p is expected):
                self.child = None
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=3)
                for pipe in (p.stdin, p.stdout):
                    if pipe:
                        pipe.close()

    def read(self, names):
        if not names:
            return {}, None
        with self.lock:
            if self.child is None or self.child.poll() is not None:
                self.child = subprocess.Popen(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-NonInteractive",
                        "-ExecutionPolicy",
                        "Bypass",
                        "-File",
                        str(Path(__file__).with_name("qq_preview.ps1")),
                        "-Stream",
                    ],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    creationflags=0x08000000,
                )
            p = self.child
        timer = threading.Timer(12, self.close, args=(p,))
        timer.daemon = True
        timer.start()
        try:
            p.stdin.write(base64.b64encode("\n".join(names).encode()) + b"\n")
            p.stdin.flush()
            packet = []
            while True:
                b = p.stdout.readline()
                if not b:
                    raise EOFError()
                packet.append(b)
                if b.strip() == b"done":
                    break
            return decode(b"".join(packet), names)
        except (EOFError, OSError, ValueError):
            self.close(p)
            raise
        finally:
            timer.cancel()


def split_message(rule, raw, prefix=""):
    if rule["kind"] == "好友":
        return "", raw, ""
    if prefix and raw.startswith(prefix):
        who = prefix.strip().rstrip(":：").strip()
        if who and not who.startswith("[") and raw[len(prefix) :].strip():
            return who, raw[len(prefix) :].lstrip(), "预览分段"
    return "", raw, ""


def display_sender(x):
    if x["chat_type"] == "好友":
        return "私聊对象    " + x["name"]
    if x["sender"]:
        return "发言人    " + x["sender"] + "（" + x["basis"] + "）"
    return "发言人    此条群消息未提供可核实的昵称"


def equivalent(a, b):
    def clean(v):
        plain = re.sub(r"\s+", "", v)
        return plain.replace("[表情]", "") or plain

    return clean(a) == clean(b)


def aligns(preview, text):
    def norm(v):
        return re.sub(r"\s+", "", v).strip("…").rstrip(".")

    last = norm(text.replace("[表情]", "")) or norm(text)
    line = norm(preview)
    if not last or not line:
        return False
    if line == last or line.endswith(("：" + last, ":" + last)):
        return True
    if preview.rstrip().endswith(("…", "...")):
        tail = re.split("[:：]", line, maxsplit=1)[-1]
        return len(tail) >= 6 and last.startswith(tail)
    return False


class Inbox:
    def __init__(self, folder):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "Dot上下文.json"
        self.rules_file = folder / "approved.json"
        self.rules = (
            json.loads(self.rules_file.read_text("utf8"))
            if self.rules_file.exists()
            else {}
        )
        self.standby = folder / ".paused-context.json"
        self.rows = restore(self.standby if self.standby.exists() else self.path)
        # Migrate only events already included in the old Dot summary.
        # Never start logging to the legacy inbox or import private history wholesale.
        legacy = folder / "inbox.json"
        summary = folder / "QQ重要消息.json"
        if (
            not self.path.exists()
            and not self.standby.exists()
            and legacy.exists()
            and summary.exists()
        ):
            previous = json.loads(summary.read_text("utf8"))
            shared = {v["id"]: v["text"] for v in previous["items"]}
            if shared:
                for row in json.loads(legacy.read_text("utf8")):
                    if row["eventId"] in shared and not row["done"]:
                        row["text"] = row["raw"] = shared[row["eventId"]]
                        self.rows.append(row)
        self.prune()
        self.reset()

    def reset(self):
        self.previous = {}
        self.chat = None
        self.anchors = {}
        self.first = {}
        self.collected = {}
        self.stamps = {}
        self.ready = False
        self.status = {n: "等待检查" for n in self.rules}

    def approve(self, rules):
        for n, r in rules.items():
            if (
                not n.strip()
                or "\n" in n
                or "\r" in n
                or r["kind"] not in ("群聊", "好友")
                or n in {"*", "全部会话"}
            ):
                raise ValueError("请核对完整会话名")
        store(self.rules_file, rules)
        self.rules = rules
        self.reset()

    def save(self):
        self.prune()
        return publish(self.path, self.rows)

    def prune(self):
        floor = time.time() - DAYS * 86400
        self.rows = [
            x
            for x in self.rows
            if x["created"] >= floor
            and allowed(x, self.rules)
            and not sensitive(x["text"])
        ][:CAP]

    def add(self, name, raw, channel, prefix="", stamp="", muted=False):
        if sensitive(raw):
            return False
        rule = self.rules.get(name)
        if channel not in ("会话预览", "聊天气泡") or not rule or not raw.strip():
            return False
        who, body, basis = (
            ("", raw, "") if channel == "聊天气泡" else split_message(rule, raw, prefix)
        )
        if channel == "聊天气泡":
            who = getattr(raw, "sender", "")
            if who:
                basis = "QQ 头像"
            elif rule["kind"] == "好友":
                who, basis = name, "私聊来信"
            raw = body = str(raw)
        members = rule.get("members", [])
        if members and (basis != "预览分段" or not who or who not in members):
            return False
        now = datetime.now()
        for old in self.rows[:60]:
            if old["name"] != name or old["chat_type"] != rule["kind"]:
                continue
            if old["sender"] and who and old["sender"] != who:
                continue
            if not equivalent(old["text"], body):
                continue
            age = abs(now.timestamp() - old["created"])
            # Same clock plus a format change is not a new preview. A minute
            # alone is never a message identifier. Keep distinct incoming bubbles.
            same_stamp = bool(stamp and old["stamp"] == stamp and age < 3600)
            if old["channel"] != channel and (
                same_stamp or (age < 25 and not (stamp and old["stamp"]))
            ):
                return False
            if channel == "会话预览" and same_stamp and old["raw"] != raw:
                return False
        record = dict(
            app="QQ",
            name=name,
            chat_type=rule["kind"],
            sender=who,
            basis=basis,
            text=body,
            raw=raw,
            stamp=stamp,
            channel=channel,
            muted=muted,
            source={
                "会话预览": "qq_preview",
                "聊天气泡": "qq_text",
            }[channel],
            kind=classify(body),
            at=deadline(body, now),
            seen=now.strftime("%Y-%m-%d %H:%M:%S"),
            created=now.timestamp(),
            eventId=uuid.uuid4().hex,
            alarm="",
            done=False,
        )
        connect(record, self.rows)
        self.rows.insert(0, record)
        return True

    def update(self, rows, chat):
        count = 0
        if not chat or chat[0] not in self.rules or not rows.get(chat[0]):
            chat = None
        self.chat = chat
        now = datetime.now()
        fresh = {
            (now - timedelta(minutes=d)).strftime("%H:%M").lstrip("0") for d in (0, 1)
        }
        for name, rule in self.rules.items():
            if not rows.get(name):
                self.status[name] = "同名，已跳过" if name in rows else "不在最近列表"
                continue
            raw, stamp, muted, prefix = rows[name]
            self.status[name] = "免打扰 · 已匹配" if muted else "已匹配"
            if not raw:
                self.status[name] = "没有文字预览"
                continue
            old = self.previous.get(name)
            current_minute = stamp.strip().lstrip("0") in fresh
            previous_stamp = self.stamps.get(name, "")
            changed = old is not None and (
                old != raw
                or (
                    current_minute
                    and previous_stamp
                    and stamp != previous_stamp
                    and ":" in previous_stamp
                )
            )
            appeared = self.ready and old is None and current_minute
            messages = [(raw, "会话预览", prefix)] if changed or appeared else []
            if (
                messages
                and old is not None
                and stamp == previous_stamp
                and equivalent(raw, old)
            ):
                messages = []
            self.stamps[name] = stamp
            if not rule.get("members"):
                # Keep only a short suffix of previously observed previews in memory.
                # Reconcile a reopened chat only when both edges match.
                history = self.collected.setdefault(name, [])
                if chat and chat[0] == name and chat[1] and aligns(raw, chat[1][-1]):
                    current = chat[1]
                    prior = self.anchors.get(name, [])
                    burst = additions(prior, current)
                    if not prior and old:
                        hits = [
                            i
                            for i, t in enumerate(current)
                            if aligns(self.first.get(name, old), t)
                        ]
                        if len(hits) == 1:
                            burst = current[hits[0] + 1 :]
                    if burst:
                        pending = list(burst)
                        # Match existing previews from newest to oldest so repeated
                        # identical messages do not all disappear.
                        upper = len(pending)
                        for preview in reversed(history):
                            idx = next(
                                (
                                    i
                                    for i in range(upper - 1, -1, -1)
                                    if aligns(preview, pending[i])
                                ),
                                None,
                            )
                            if idx is not None:
                                pending.pop(idx)
                                upper = idx
                        messages = [(v, "聊天气泡", "") for v in pending]
                    # On the first update after a cold start, only the tail is
                    # independently verifiable. Never guess earlier senders.
                    if messages and not burst and getattr(current[-1], "sender", ""):
                        sender = current[-1].sender
                        if not prefix or prefix.strip().rstrip(":：").strip() == sender:
                            messages = [(current[-1], "聊天气泡", "")]
                    self.anchors[name] = current[-40:]
                    history.clear()
                elif messages:
                    history.append(raw)
                    del history[:-40]
                self.first.setdefault(name, raw)
            for content, channel, lead in messages:
                if self.add(name, content, channel, lead, stamp, muted):
                    if getattr(raw, "mentioned", False) and (
                        channel == "会话预览" or aligns(raw, content)
                    ):
                        self.rows[0]["mentioned"] = True
                    count += 1
                elif rule.get("members"):
                    self.status[name] = "已筛去未确认的发言人"
            self.previous[name] = raw
        if self.previous:
            self.ready = True
        return count
