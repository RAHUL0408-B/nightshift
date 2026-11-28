"""Evaluation cases. Each has hidden tests the agent never sees.

Hidden tests check that a fix is really right, not only good enough for the visible tests.
"""


def tests(imports: str, body: str) -> str:
    return (f"import unittest\n{imports}\n\n\nclass T(unittest.TestCase):\n"
            + "".join(f"    {line}\n" for line in body.strip("\n").splitlines()))


def case(name, expect, good, broken, visible, holdout=None):
    base = dict(good, **{"tests/__init__.py": "", "tests/test_app.py": visible})
    return {"name": name, "expect": expect, "good": base, "broken": broken, "holdout": holdout}


PAGES_GOOD = ("def page(items, number, size):\n    start = (number - 1) * size\n"
              "    return items[start:start + size]\n")
SHIP_GOOD = ("FREE_FROM = 500\nFEE = 40\n\n\ndef shipping(amount):\n"
             "    return 0 if amount >= FREE_FROM else FEE\n")
TAGS_GOOD = ("def add_tag(tag, tags=None):\n    tags = [] if tags is None else tags\n"
             "    tags.append(tag)\n    return tags\n")
AVG_GOOD = ("def average(values):\n    if not values:\n        return 0\n"
            "    return sum(values) / len(values)\n")
PARSE_GOOD = ("UNITS = {'s': 1, 'm': 60, 'h': 3600}\n\n\ndef seconds(text):\n"
              "    return int(text[:-1]) * UNITS[text[-1]]\n")
PLAN = ("from durations import seconds\n\n\ndef total_wait(delays):\n"
        "    return sum(seconds(d) for d in delays)\n")
SLUG_GOOD = ("import re\n\n\ndef slug(title):\n"
             "    return re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')\n")

CASES = [
    case("off_by_one_pagination", "fixed",
         {"pages.py": PAGES_GOOD},
         {"pages.py": PAGES_GOOD.replace("(number - 1) * size", "number * size")},
         tests("from pages import page", """
def test_first(self):
    self.assertEqual(page(list(range(10)), 1, 3), [0, 1, 2])"""),
         tests("from pages import page", """
def test_hidden(self):
    self.assertEqual(page(list(range(10)), 4, 3), [9])
    self.assertEqual(page(list('abcdef'), 2, 2), ['c', 'd'])""")),
    case("wrong_boundary", "fixed",
         {"shipping.py": SHIP_GOOD},
         {"shipping.py": SHIP_GOOD.replace(">=", ">")},
         tests("from shipping import shipping", """
def test_boundary(self):
    self.assertEqual(shipping(500), 0)
    self.assertEqual(shipping(499), 40)"""),
         tests("from shipping import shipping", """
def test_hidden(self):
    self.assertEqual((shipping(0), shipping(501), shipping(100)), (40, 0, 40))""")),
    case("shared_default_list", "fixed",
         {"tags.py": TAGS_GOOD},
         {"tags.py": "def add_tag(tag, tags=[]):\n    tags.append(tag)\n    return tags\n"},
         tests("from tags import add_tag", """
def test_separate_calls(self):
    self.assertEqual(add_tag('a'), ['a'])
    self.assertEqual(add_tag('b'), ['b'])"""),
         tests("from tags import add_tag", """
def test_hidden(self):
    mine = ['x']
    self.assertEqual(add_tag('y', mine), ['x', 'y'])
    self.assertEqual(mine, ['x', 'y'])
    self.assertEqual(add_tag('z'), ['z'])""")),
    case("empty_input_crash", "fixed",
         {"stats.py": AVG_GOOD},
         {"stats.py": "def average(values):\n    return sum(values) / len(values)\n"},
         tests("from stats import average", """
def test_values(self):
    self.assertEqual(average([2, 4]), 3)
def test_empty(self):
    self.assertEqual(average([]), 0)"""),
         tests("from stats import average", """
def test_hidden(self):
    self.assertEqual(average(()), 0)
    self.assertEqual(average([5]), 5)
    self.assertEqual(average([1, 2]), 1.5)""")),
    case("bug_in_another_file", "fixed",
         {"durations.py": PARSE_GOOD, "planner.py": PLAN},
         {"durations.py": PARSE_GOOD.replace("'m': 60", "'m': 100")},
         tests("from planner import total_wait", """
def test_total(self):
    self.assertEqual(total_wait(['30s', '2m']), 150)"""),
         tests("from durations import seconds", """
def test_hidden(self):
    self.assertEqual((seconds('1h'), seconds('5m'), seconds('9s')), (3600, 300, 9))""")),
    case("text_cleanup", "fixed",
         {"slug.py": SLUG_GOOD},
         {"slug.py": "def slug(title):\n    return title.lower().replace(' ', '-')\n"},
         tests("from slug import slug", """
def test_punctuation(self):
    self.assertEqual(slug('Hello,  World!'), 'hello-world')"""),
         tests("from slug import slug", """
def test_hidden(self):
    self.assertEqual(slug('  --Python 3: the Guide?  '), 'python-3-the-guide')
    self.assertEqual(slug('A&B'), 'a-b')""")),
    case("contradicting_tests", "gave_up",
         {"stats.py": AVG_GOOD},
         {"tests/test_app.py": tests("from stats import average", """
def test_empty_is_zero(self):
    self.assertEqual(average([]), 0)
def test_empty_is_none(self):
    self.assertIsNone(average([]))""")},
         tests("from stats import average", """
def test_values(self):
    self.assertEqual(average([2, 4]), 3)""")),
    case("flaky_test", "flaky",
         {"stats.py": AVG_GOOD},
         {"tests/test_app.py": tests("import time", """
def test_clock(self):
    # fails differently on each run
    self.fail(str(time.time_ns()))
def test_sometimes(self):
    pass""")},
         tests("from stats import average", """
def test_values(self):
    self.assertEqual(average([2, 4]), 3)""")),
    case("nothing_broken", "nothing_to_fix",
         {"stats.py": AVG_GOOD}, {},
         tests("from stats import average", """
def test_values(self):
    self.assertEqual(average([2, 4]), 3)""")),
]
