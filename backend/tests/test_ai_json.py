"""
模型输出 JSON 解析 · 回归测试（2026-10-15）

这个模块要替掉全仓 10 个各写各的实现，所以每一条"脏输出"都必须有对应用例 ——
少一条，那个旧实现处理过的场景就会在新实现上退化，而且是在线上才发现。

五类脏输出（每一类都来自真实的模型行为）：
  [A] markdown 围栏
  [B] 前后有废话
  [C] ★ 字符串里的括号 —— 朴素括号计数器在这里必翻车，所以单独一组
  [D] 尾逗号
  [E] 被 max_tokens 截断

外加：
  [F] 拆包（要 array 给了 {"questions": [...]}）
  [G] 该抛的时候抛（不返回 None / {} 那种会让失败看起来像成功的值）

跑：python tests/test_ai_json.py
"""
import io
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logging.disable(logging.CRITICAL)

from utils.ai_json import JSONExtractError, extract_array, extract_json, extract_object

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print("\n[A] markdown 围栏")
    for label, text in [
        ("```json 围栏", '```json\n{"a": 1}\n```'),
        ("无语言标记的围栏", '```\n{"a": 1}\n```'),
        ("围栏前后有解释", '好的：\n```json\n{"a": 1}\n```\n希望有帮助'),
        ("大写 JSON", '```JSON\n{"a": 1}\n```'),
    ]:
        try:
            check(label, extract_object(text) == {"a": 1}, f"实际={extract_object(text)!r}")
        except Exception as e:
            check(label, False, f"{type(e).__name__}: {e}")

    print("\n[B] 前后有废话（无围栏）")
    for label, text, expect in [
        ("前缀", '这是结果：{"a": 1}', {"a": 1}),
        ("后缀", '{"a": 1} 希望对你有帮助', {"a": 1}),
        ("前后都有", '好的，结果是 {"a": 1}，请查收', {"a": 1}),
    ]:
        try:
            check(label, extract_object(text) == expect, f"实际={extract_object(text)!r}")
        except Exception as e:
            check(label, False, f"{type(e).__name__}: {e}")

    print("\n[C] ★ 字符串里的括号（朴素计数器在这里翻车）")
    tricky = '{"sql": "SELECT * FROM t WHERE x = \'}\'", "ok": true}'
    try:
        got = extract_object(tricky)
        check("字符串里的 } 不影响截断", got.get("ok") is True and "}" in got.get("sql", ""),
              f"实际={got!r}")
    except Exception as e:
        check("字符串里的 } 不影响截断", False, f"{type(e).__name__}: {e}")

    # 转义引号里的括号
    tricky2 = r'{"note": "他说 \"}\" 然后走了", "n": 2}'
    try:
        got = extract_object(tricky2)
        check("转义引号里的 } 不影响", got.get("n") == 2, f"实际={got!r}")
    except Exception as e:
        check("转义引号里的 } 不影响", False, f"{type(e).__name__}: {e}")

    # 数组里的对象，且对象里带方括号字符串
    tricky3 = '{"list": ["a]b", "c[d"], "n": 3}'
    try:
        got = extract_object(tricky3)
        check("字符串里的 ] 和 [ 不影响", got.get("n") == 3, f"实际={got!r}")
    except Exception as e:
        check("字符串里的 ] 和 [ 不影响", False, f"{type(e).__name__}: {e}")

    print("\n[D] 尾逗号")
    for label, text in [
        ("对象尾逗号", '{"a": 1, "b": 2,}'),
        ("数组尾逗号", '{"a": [1, 2, 3,]}'),
        ("带空白", '{\n  "a": 1,\n}'),
    ]:
        try:
            extract_object(text)
            check(label, True)
        except Exception as e:
            check(label, False, f"{type(e).__name__}: {e}")

    print("\n[E] 被 max_tokens 截断")
    try:
        got = extract_object('{"title": "二分查找", "options": {"A": "甲", "B": "乙"')
        check("补上缺失的 }", got.get("title") == "二分查找", f"实际={got!r}")
    except Exception as e:
        check("补上缺失的 }", False, f"{type(e).__name__}: {e}")

    try:
        got = extract_object('{"a": 1, "b": [1, 2, 3')
        check("补上缺失的 ] 和 }", got.get("a") == 1, f"实际={got!r}")
    except Exception as e:
        check("补上缺失的 ] 和 }", False, f"{type(e).__name__}: {e}")

    # 停在半截的键值对上 —— 那个键要丢掉，不能硬塞一个 null 进去
    try:
        got = extract_object('{"a": 1, "b": "半截')
        check("截在字符串中间也能修", got.get("a") == 1, f"实际={got!r}")
    except Exception as e:
        check("截在字符串中间也能修", False, f"{type(e).__name__}: {e}")

    print("\n[F] 拆包：要 array 但模型包了一层")
    for label, text in [
        ("裸数组", '[{"id": 1}]'),
        ("包在 questions 里", '{"questions": [{"id": 1}]}'),
        ("包在 items 里", '{"items": [{"id": 1}], "total": 1}'),
        ("围栏 + 包装", '```json\n{"data": [{"id": 1}]}\n```'),
    ]:
        try:
            got = extract_array(text)
            check(label, got == [{"id": 1}], f"实际={got!r}")
        except Exception as e:
            check(label, False, f"{type(e).__name__}: {e}")

    print("\n[G] 该抛的时候必须抛（不能返回 None / {}）")
    for label, text in [
        ("空串", ""),
        ("纯空白", "   \n  "),
        ("纯文本无 JSON", "我不知道该怎么回答这个问题。"),
        ("残缺到无法修复", "{{{"),
    ]:
        raised = None
        try:
            extract_object(text)
        except JSONExtractError:
            raised = "JSONExtractError"
        except Exception as e:
            raised = type(e).__name__
        check(f"{label} → 抛 JSONExtractError", raised == "JSONExtractError", f"实际={raised}")

    # 类型不对也要抛，而不是悄悄返回 {}
    raised = None
    try:
        extract_object('[1, 2, 3]')
    except JSONExtractError:
        raised = "JSONExtractError"
    check("要 object 却给 array → 抛", raised == "JSONExtractError", f"实际={raised}")

    print("\n[H] 嵌套优先取最外层（不能抠出内层短片段）")
    nested = '{"outer": {"inner": 1}, "n": 2}'
    try:
        got = extract_object(nested)
        check("取到最外层对象", got.get("n") == 2 and "outer" in got, f"实际={got!r}")
    except Exception as e:
        check("取到最外层对象", False, f"{type(e).__name__}: {e}")

    # 数组里套对象：要 array 时不能只抠出里面那个对象
    arr = '[{"a": 1}, {"b": 2}]'
    try:
        got = extract_array(arr)
        check("数组里的对象不被单独抠出来", len(got) == 2, f"实际={got!r}")
    except Exception as e:
        check("数组里的对象不被单独抠出来", False, f"{type(e).__name__}: {e}")

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    main()
