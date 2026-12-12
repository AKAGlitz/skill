#!/usr/bin/env python3
"""共享启用 content 汉字计数；静态去重与显式模板过滤，不证明语义质量。"""
import re
from collections import Counter

HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufa6d\ufa70-\ufad9\U00020000-\U0002fa1f\U00030000-\U000323af]")
NON_PROSE = re.compile(
    r"`{3}[\s\S]*?(?:`{3}|$)|~{3}[\s\S]*?(?:~{3}|$)|"
    r"<(script|style|pre|template|html)\b[^>]*>[\s\S]*?(?:</\1\s*>|$)|"
    r"<!--[\s\S]*?(?:-->|$)|\{\{random::[\s\S]*?\}\}", re.I)
TITLE = re.compile(r"^[ \t]*(?:#{1,6}[ \t]+[^\r\n]+|【[^】\r\n]+】)[ \t]*", re.M)
# 只识别明确的协议/制作小节，普通设定中的“规则”不是排除依据。
PROTOCOL_TITLE = re.compile(
    r"^(?:纯协议|扮演协议|输出协议|输出规范|演出规范|写作(?:规则|要求|提示|建议)|"
    r"作者说明|使用说明|免责声明|触发(?:条件|规则|样例)|核对清单|检查清单|"
    r"模板(?:填充)?|变量说明|思维链)(?:$|[：:（(·])")
TEMPLATE_LINE = re.compile(r"^[ \t]*(?:\*\*)?(?:options|eroticism\w*|basic|random|vibe|scene|tone|intensity)[：:].*$", re.I | re.M)


def han_count(text):
    return len(HAN.findall(text or ""))


def _paragraphs(text):
    """返回过滤后段落及过滤归因；段落仅归一化空白，不做模糊语义去重。"""
    exclusions = Counter()
    def remove_template(match):
        exclusions["code_template_han"] += han_count(match.group(0))
        return "\n\n"
    cleaned = NON_PROSE.sub(remove_template, text or "")
    cleaned = TEMPLATE_LINE.sub(remove_template, cleaned)
    sections, start, include = [], 0, True
    for match in TITLE.finditer(cleaned):
        chunk = cleaned[start:match.start()]
        if include:
            sections.append(chunk)
        else:
            exclusions["protocol_han"] += han_count(chunk)
        title = match.group(0).strip().lstrip("#【 ").rstrip("】 ")
        include = not bool(PROTOCOL_TITLE.search(title))
        exclusions["heading_han"] += han_count(match.group(0))
        start = match.end()
    tail = cleaned[start:]
    if include:
        sections.append(tail)
    else:
        exclusions["protocol_han"] += han_count(tail)
    paras = []
    for sec in sections:
        sec = re.sub(r"</?[a-z][^>]*>", "", sec, flags=re.I)
        sec = re.sub(r"^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$", "", sec, flags=re.M)
        for paragraph in re.split(r"\r?\n[ \t]*\r?\n", sec):
            paragraph = re.sub(r"\s+", "", paragraph)
            if paragraph:
                paras.append(paragraph)
    return paras, exclusions


def prose_paragraphs(text):
    yield from _paragraphs(text)[0]


def effective_han(text):
    return sum(han_count(p) for p in set(prose_paragraphs(text)))


def summarize_entries(entries):
    """raw 分母为全部启用条目的原始 content；有效量跨条精确段落去重。"""
    if isinstance(entries, dict):
        entries = entries.values()
    seen, rows, exclusions = set(), [], Counter()
    raw = effective = constant = 0
    for index, entry in enumerate(entries):
        if entry.get("enabled") is False or entry.get("disable") is True or entry.get("disabled") is True:
            continue
        text = entry.get("content") or ""
        entry_raw = han_count(text)
        paragraphs, removed = _paragraphs(text)
        unique_han = duplicate_han = 0
        local_seen = set()
        for paragraph in paragraphs:
            n = han_count(paragraph)
            if paragraph in seen:
                duplicate_han += n
            else:
                unique_han += n
                seen.add(paragraph)
            local_seen.add(paragraph)
        removed["duplicate_han"] += duplicate_han
        exclusions.update(removed)
        raw += entry_raw
        effective += unique_han
        if entry.get("constant"):
            constant += entry_raw
        rows.append({
            "index": index, "comment": entry.get("comment") or entry.get("name") or "",
            "raw_han": entry_raw, "effective_han": unique_han,
            "standalone_effective_han": sum(han_count(p) for p in local_seen),
            "constant": bool(entry.get("constant")), "exclusions": dict(removed),
        })
    return {"total_raw_han": raw, "total_effective_han": effective,
            "effective_ratio": effective / raw if raw else 1.0,
            "constant_han": constant, "rows": rows, "exclusions": dict(exclusions)}
