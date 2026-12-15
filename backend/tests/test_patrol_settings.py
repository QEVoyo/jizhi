"""巡检 × 通知设置联动 · 回归测试（2026-12-03）

锁住：
  · 通知设置缺失 / 字段缺失 / None 都按「开启」处理，不误伤老用户；
  · 明确 False 时才按大类拦截对应规则；
  · 安全类 exam_countdown 也受「计划提醒」开关约束（安全只免日额度，
    不代表可以无视用户主动关闭）。

跑：python tests/test_patrol_settings.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from services.patrol import disabled_rules

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    check('无设置不拦截', disabled_rules(None) == set(), str(disabled_rules(None)))
    check('空设置不拦截', disabled_rules({}) == set(), str(disabled_rules({})))
    check('字段为 None 按开启',
          disabled_rules({'learning_enabled': None}) == set(),
          str(disabled_rules({'learning_enabled': None})))

    learning = disabled_rules({'learning_enabled': False})
    check('关闭学习 → 错题/好久没学/掌握度卡住',
          learning == {'review_gap', 'inactive', 'mastery_stuck'}, str(learning))

    plan = disabled_rules({'plan_reminder_enabled': False})
    check('关闭计划提醒 → 计划落后/考试倒计时',
          plan == {'plan_behind', 'exam_countdown'}, str(plan))

    check('关闭待办 → 上传题待做',
          disabled_rules({'todo_enabled': False}) == {'upload_pending'},
          str(disabled_rules({'todo_enabled': False})))
    check('关闭学程 → 连击风险',
          disabled_rules({'career_enabled': False}) == {'streak_risk'},
          str(disabled_rules({'career_enabled': False})))
    check('关闭系统消息 → 质检提醒',
          disabled_rules({'system_enabled': False}) == {'verification_warning'},
          str(disabled_rules({'system_enabled': False})))

    both = disabled_rules({
        'learning_enabled': False,
        'plan_reminder_enabled': False,
        'todo_enabled': True,
    })
    check('多类同时关闭取并集',
          both == {'review_gap', 'inactive', 'mastery_stuck',
                   'plan_behind', 'exam_countdown'},
          str(both))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
