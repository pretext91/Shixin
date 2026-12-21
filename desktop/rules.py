import re

fmt = "%Y-%m-%d %H:%M"


def classify(s):
    if re.search(
        "取消|改为|推迟到|撤回|改到|调整为|改成|提前到|改期|延期|暂停|调课|停课|变更", s
    ):
        return "变更提醒"
    if re.search(
        "务必|提交|截止|作业|上交|填报|交表|完成|报名|问卷|上传|签到", s, re.I
    ):
        return "待办"
    if re.search("考试|开会|会议|答辩|集合|上课|面试|聚餐|讲座|开题|复习课", s):
        return "日程"
    if re.search("回复|收到请|确认|帮忙|回我|[?？]", s):
        return "待回复"
    return "消息"


def additions(old, new):
    if not old or not new or old == new:
        return []
    for n in range(min(len(old), len(new)), 0, -1):
        if old[-n:] == new[:n]:
            if n == 1 and (old.count(old[-1]) > 1 or new.count(old[-1]) > 1):
                return []
            return new[n:]
    return []
